"""HC-05 qua cong serial (tu dong tim cong Outgoing), du phong RFCOMM tren Windows."""

import re
import select
import socket
import sys
import threading
import time
from contextlib import suppress

try:
    import serial
    from serial.tools.list_ports import comports
except ImportError:
    serial = None
    comports = None

try:
    import winreg
except ImportError:
    winreg = None

_HC05_PREFIXES = ("HC-05", "HC-06", "HC05", "HC06")


def _can_use_rfcomm():
    return sys.platform == "win32" and hasattr(socket, "AF_BLUETOOTH")


def _is_hc05_name(name):
    return bool(name) and name.strip().upper().startswith(_HC05_PREFIXES)


def _normalize_bt_address(address):
    cleaned = re.sub(r"[^0-9A-Fa-f]", "", address or "")
    if len(cleaned) != 12 or int(cleaned, 16) == 0:
        raise ValueError(f"Dia chi Bluetooth MAC khong hop le: {address!r}")
    return bytes.fromhex(cleaned).hex(":")


def _bluetooth_device_name(mac_hex):
    if winreg is None:
        return None
    key_path = rf"SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Devices\{mac_hex.lower()}"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            raw, _ = winreg.QueryValueEx(key, "Name")
    except OSError:
        return None
    if isinstance(raw, bytes):
        return raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip() or None
    if isinstance(raw, str):
        return raw.strip() or None
    return None


def _paired_bt_addresses():
    """Chi lay thiet bi Bluetooth dang ghep doi trong Enum\\BTHENUM\\Dev_*."""
    if winreg is None:
        return []
    found = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Enum\BTHENUM") as root:
            idx = 0
            while True:
                try:
                    subkey = winreg.EnumKey(root, idx)
                except OSError:
                    break
                idx += 1
                match = re.fullmatch(r"Dev_([0-9A-Fa-f]{12})", subkey, re.IGNORECASE)
                if not match:
                    continue
                mac_hex = match[1].lower()
                if int(mac_hex, 16) == 0:
                    continue
                found.append((bytes.fromhex(mac_hex).hex(":"), _bluetooth_device_name(mac_hex)))
    except OSError:
        return []
    return found


def describe_ports():
    """Tra ve danh sach cong COM hien co kem ten thiet bi Bluetooth (neu co)."""
    if comports is None:
        return []
    result = []
    for device in comports():
        hwid = (device.hwid or "").upper()
        kind = "serial"
        address = None
        bt_name = None
        if hwid.startswith(r"BTHENUM\{00001101-"):
            match = re.search(r"&([0-9A-F]{12})_(?:C|[0-9A-F])", hwid)
            if match and int(match[1], 16):
                kind = "bt_outgoing"
                address = bytes.fromhex(match[1]).hex(":")
                bt_name = _bluetooth_device_name(match[1])
            else:
                kind = "bt_incoming"
        result.append({
            "port": device.device,
            "description": device.description or "",
            "hwid": device.hwid or "",
            "kind": kind,
            "address": address,
            "bt_name": bt_name,
        })
    return result


def format_port_summary(ports):
    items = []
    for p in ports:
        if p["kind"] == "bt_outgoing":
            label = p["bt_name"] or "Bluetooth"
            items.append(f"{p['port']} ({label}, {p['address']}, Outgoing)")
        elif p["kind"] == "bt_incoming":
            items.append(f"{p['port']} (Bluetooth Incoming)")
        else:
            desc = p["description"] or "Serial"
            items.append(f"{p['port']} ({desc})")
    return ", ".join(items)


def print_available_ports():
    ports = describe_ports()
    if ports:
        print("[Bluetooth] Cac cong COM hien co:")
        for p in ports:
            if p["kind"] == "bt_outgoing":
                label = p["bt_name"] or "Unknown Bluetooth"
                tag = " [HC-05/06]" if _is_hc05_name(p["bt_name"]) else ""
                print(f"  - {p['port']}: {label} ({p['address']}, Outgoing){tag}")
            elif p["kind"] == "bt_incoming":
                print(f"  - {p['port']}: Bluetooth Incoming (khong dung de gui lenh)")
            else:
                print(f"  - {p['port']}: {p['description'] or 'Serial'}")
    else:
        print("[Bluetooth] Khong co cong COM nao dang hoat dong.")

    paired_hc = [item for item in _paired_bt_addresses() if _is_hc05_name(item[1])]
    if paired_hc:
        print("[Bluetooth] Thiet bi HC-05/06 dang ghep doi:")
        for addr, name in paired_hc:
            print(f"  - {name}: {addr}")
    elif not ports:
        print("  -> Hay bat Bluetooth tren Windows, ghep doi (Pair) HC-05 (PIN 1234/0000) va bat nguon xe.")


def _bluetooth_address(port):
    # Chi dung dia chi cua cong SPP outgoing duoc chon, khong do cac xe khac.
    for info in describe_ports():
        if info["port"].upper() == port.upper() and info["kind"] == "bt_outgoing":
            return info["address"]
    return None


def _rfcomm_error_hint(exc, label, address):
    winerr = getattr(exc, "winerror", None)
    if winerr in (10050, 10051, 10047):
        return (
            f"RFCOMM {label} ({address}) that bai ({exc}) -> "
            "Bluetooth tren Windows dang TAT. Hay bat Bluetooth roi thu lai"
        )
    if winerr in (10060, 10064, 10065):
        return (
            f"RFCOMM {label} ({address}) khong phan hoi ({exc}) -> "
            "kiem tra nguon xe / HC-05 da bat chua"
        )
    return f"RFCOMM {label} ({address}): {exc}"


def _missing_port_message(requested_port, ports):
    if not ports:
        prefix = f"Khong tim thay cong {requested_port}." if requested_port else "Khong tim thay cong HC-05."
        return (
            f"{prefix} Khong co cong COM nao dang hoat dong. "
            "Hay bat Bluetooth tren Windows, ghep doi (Pair) HC-05 (PIN 1234/0000) va bat nguon xe "
            "(hoac chay --sim de mo phong)"
        )
    hc_ports = [p for p in ports if p["kind"] == "bt_outgoing" and _is_hc05_name(p["bt_name"])]
    summary = format_port_summary(ports)
    if requested_port:
        hint = f" -> dung --port {hc_ports[0]['port']} hoac --port auto" if len(hc_ports) == 1 else ""
        return f"Khong tim thay cong {requested_port}. Cong hien co: {summary}{hint}"
    return (
        f"Khong thay cong Outgoing cua HC-05. Cong hien co: {summary}. "
        "Hay ghep doi HC-05 hoac chi dinh ro --port COMx"
    )


def _connect(port, baudrate, prefer_rfcomm=False, bt_address=None):
    can_rfcomm = _can_use_rfcomm()

    if bt_address:
        if not can_rfcomm:
            raise OSError("He dieu hanh hoac Python khong ho tro RFCOMM truc tiep")
        address = _normalize_bt_address(bt_address)
        try:
            return _rfcomm(address)
        except OSError as exc:
            raise OSError(_rfcomm_error_hint(exc, address, address)) from exc

    ports = describe_ports()
    auto_mode = not port or port.lower() == "auto"
    target_port = port
    address = None

    if auto_mode:
        hc_ports = [p for p in ports if p["kind"] == "bt_outgoing" and _is_hc05_name(p["bt_name"])]
        if len(hc_ports) == 1:
            target_port = hc_ports[0]["port"]
            address = hc_ports[0]["address"]
        elif len(hc_ports) > 1:
            found = ", ".join(f"{p['port']} ({p['bt_name']} {p['address']})" for p in hc_ports)
            raise ValueError(f"Tim thay nhieu HC-05: {found}. Hay chon ro bang --port COMx")
        else:
            paired_hc = [item for item in _paired_bt_addresses() if _is_hc05_name(item[1])]
            if can_rfcomm and len(paired_hc) == 1:
                addr, name = paired_hc[0]
                try:
                    return _rfcomm(addr)
                except OSError as exc:
                    raise OSError(_rfcomm_error_hint(exc, name, addr)) from exc
            if len(paired_hc) > 1:
                found = ", ".join(f"{name} ({addr})" for addr, name in paired_hc)
                raise ValueError(f"Tim thay nhieu HC-05 da ghep doi: {found}. Dung --bt-addr <MAC>")
            raise FileNotFoundError(_missing_port_message(None, ports))
    else:
        matched = next((p for p in ports if p["port"].upper() == target_port.upper()), None)
        if matched is not None:
            if matched["kind"] == "bt_incoming":
                print(
                    f"[Bluetooth] Canh bao: {target_port} la cong Incoming (khong phai Outgoing).",
                    flush=True,
                )
            address = matched["address"]

    if prefer_rfcomm and can_rfcomm and address:
        try:
            return _rfcomm(address)
        except OSError as exc:
            print(f"[Bluetooth] RFCOMM ({address}): {exc} -> thu {target_port}", flush=True)
            return serial.Serial(target_port, baudrate, timeout=0.05, write_timeout=0.3), target_port

    try:
        return serial.Serial(target_port, baudrate, timeout=0.05, write_timeout=0.3), target_port
    except serial.SerialException as exc:
        msg = str(exc)
        if re.search(r"FileNotFoundError|\(2,", msg):
            raise FileNotFoundError(_missing_port_message(target_port, ports)) from exc
        # Khong vuot qua loi cong bi chiem (Access denied / loi 5).
        if not can_rfcomm or not address or not re.search(r"\b(31|121|433|1167)\b", msg):
            raise
        print(f"[Bluetooth] {exc} -> thu RFCOMM ({address})", flush=True)
        try:
            return _rfcomm(address)
        except OSError as rf_exc:
            raise OSError(_rfcomm_error_hint(rf_exc, target_port, address)) from rf_exc


def _rfcomm(address):
    sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    try:
        sock.settimeout(10)
        sock.connect((address, 1))  # HC-05 SPP
        sock.settimeout(0.3)
        return sock, "RFCOMM"
    except OSError:
        sock.close()
        raise


class BluetoothSender:
    def __init__(self, port="auto", baudrate=9600, prefer_rfcomm=False, bt_address=None):
        self.port = port
        self.baudrate = baudrate
        self.prefer_rfcomm = prefer_rfcomm
        self.bt_address = bt_address
        self._last_write = 0
        self.link = None
        self.transport = None
        self.last_cmd = None
        self._lock = threading.Lock()
        self._closed = False
        self._pending = None
        self._connecting = False
        self._retry_at = 0
        self._last_error = None
        self._needs_serial = not (bt_address and _can_use_rfcomm())
        if self._needs_serial and serial is None:
            print(f"[Bluetooth] Thieu pyserial. Cai bang: \"{sys.executable}\" -m pip install pyserial")

    @property
    def _target_label(self):
        if self.bt_address:
            return self.bt_address
        if not self.port or self.port.lower() == "auto":
            return "HC-05"
        return self.port

    @property
    def status(self):
        if self.link is not None:
            return f"ONLINE ({self.transport})"
        if self._needs_serial and serial is None:
            return "OFFLINE (NO PYSERIAL)"
        return f"{'CONNECTING' if self._connecting else 'RETRY'} {self._target_label}"

    def _open(self):
        # Windows co the cho rat lau khi mo COM. Khong chan vong lap camera.
        try:
            link, name = _connect(self.port, self.baudrate, self.prefer_rfcomm, self.bt_address)
        except (OSError, ValueError) as exc:
            err_text = str(exc)
            with self._lock:
                should_log = err_text != self._last_error
                self._last_error = err_text
                self._retry_at = time.monotonic() + 3
                self._connecting = False
            if should_log:
                print(f"[Bluetooth] {self._target_label}: {err_text}. Thu lai sau 3s.", flush=True)
            return
        with self._lock:
            self._last_error = None
            if self._closed:
                link.close()
            else:
                self._pending = link, name

    def poll(self):
        """Chi vong lap dashboard moi kich hoat ket noi va gui lenh."""
        if (self._needs_serial and serial is None) or self.link is not None:
            return False
        with self._lock:
            if self._closed:
                return False
            if self._pending is None:
                if not self._connecting and time.monotonic() >= self._retry_at:
                    self._connecting = True
                    threading.Thread(target=self._open, daemon=True).start()
                return False
            self.link, self.transport = self._pending
            self._pending = None
            self._connecting = False
        self.send("S")
        if self.link is None:
            return False
        self.prefer_rfcomm = self.transport == "RFCOMM"
        print(f"[Bluetooth] {self.status} | PAUSED - nhan N de bat dau", flush=True)
        return True

    def send(self, cmd):
        if self.link is None:
            return
        now = time.monotonic()
        # Khi dung, kiem tra kenh ghi moi giay. Khong phat lai lenh chay.
        write = cmd != self.last_cmd or (cmd == "S" and now - self._last_write >= 1)
        try:
            if self.transport == "RFCOMM":
                if select.select([self.link], [], [], 0)[0] and not self.link.recv(256):
                    raise ConnectionError("HC-05 da ngat ket noi")
                if write:
                    self.link.sendall(cmd.encode("ascii"))
            else:
                # Kiem tra loi duong truyen ke ca khi lenh khong doi.
                if self.link.in_waiting:
                    self.link.reset_input_buffer()
                if write and self.link.write(cmd.encode("ascii")) != 1:
                    raise OSError("Gui lenh khong thanh cong")
            if write:
                self.last_cmd = cmd
                self._last_write = now
        except (OSError, ValueError) as exc:
            print(f"[Bluetooth] Mat ket noi: {exc}. Thu lai sau 3s.", flush=True)
            self._disconnect()
            with self._lock:
                self._last_error = None
                self._retry_at = time.monotonic() + 3

    def _disconnect(self):
        if self.link is not None:
            with suppress(OSError):
                self.link.close()
        self.link = self.transport = self.last_cmd = None

    def close(self):
        with self._lock:
            self._closed = True
            if self._pending:
                self._pending[0].close()
                self._pending = None
        self.last_cmd = None
        self.send("S")
        self._disconnect()
