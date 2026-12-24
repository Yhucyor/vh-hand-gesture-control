"""VH-Smart Car • Demo giao diện độc lập, chỉ dùng thư viện chuẩn Python.

Chạy: python demo_gui.py         Kiểm tra: python demo_gui.py --test
M/A: chọn chế độ, N: bắt đầu, Space: dừng, R: đặt lại, Q/Esc: thoát.
Dữ liệu đều do người dùng chọn. Không có camera, Bluetooth hay cổng COM.
"""

import sys
import tkinter as tk
from time import monotonic

# Vị trí theo một khung hình giả rộng 640 pixel.
WIDTH, MIDDLE, BAND = 640, 320, 32
STOP, MARGIN, CONFIRM = 30, 3, 3
FRAME_MS = 100
GESTURES = [
    ("Nắm tay", "00000", "S"), ("1 ngón", "01000", "L"),
    ("2 ngón", "01100", "R"), ("3 ngón", "01110", "B"),
    ("4 ngón", "01111", "F"), ("5 ngón", "11111", "S"),
]
LABEL = {"S": "Dừng", "L": "Rẽ trái", "R": "Rẽ phải", "B": "Lùi", "F": "Tiến"}
# Các ô trắng của mã minh họa DICT_4X4_50, ID 7, kể cả viền đen.
MARKER = ("000000", "011000", "001000", "011110", "000100", "000000")


class Simulation:
    """Mỗi lần step() tương ứng với một khung hình giả lập."""

    def __init__(self):
        self.reset("MANUAL")

    def reset(self, mode):
        self.mode = mode
        self.fingers, self.two, self.visible = 4, False, True
        self.x, self.z = MIDDLE, 52
        self.approach = False
        self.arm(False)

    def arm(self, enabled):
        self.enabled = enabled
        self.near = self.arrived = False
        self.count = self.arrival = 0
        self.previous = None
        self.command = "S"
        self.reason = "Đang chờ tín hiệu" if enabled else "Nhấn N để bắt đầu"

    def stop_now(self, reason):
        self.count = self.arrival = 0
        self.previous = None
        return "S", reason

    def decide(self, late):
        if not self.enabled:
            return "S", "Nhấn N để bắt đầu"
        if self.arrived:
            return "S", "ARRIVED  ·  Đã đến đích"
        if late:
            return self.stop_now("Khung hình trễ")
        if not self.visible:
            return self.stop_now("Không thấy tay" if self.mode == "MANUAL" else "Mất mã ID 7")

        if self.mode == "MANUAL":
            if self.two:
                return self.stop_now("Phát hiện hai tay")
            cmd = GESTURES[self.fingers][2]
            if cmd == "S":
                return self.stop_now("Nắm tay" if self.fingers == 0 else "Cử chỉ ngoài bảng")
            if cmd != self.previous:
                self.previous, self.count = cmd, 0
            reason = "Cử chỉ hợp lệ"
        else:
            offset = self.x - MIDDLE
            centered = abs(offset) <= BAND
            if self.z <= STOP:
                self.near = True
                self.count = 0
                if not centered:
                    return self.stop_now("Đã gần nhưng còn lệch tâm")
                self.arrival += 1
                if self.arrival >= CONFIRM:
                    self.arrived = True
                    return "S", "ARRIVED  ·  Đã đến đích"
                return "S", f"Xác nhận đích {self.arrival}/{CONFIRM}"
            self.arrival = 0
            if self.near and self.z <= STOP + MARGIN:
                return self.stop_now("Giữ dừng trong vùng đệm")
            cmd = "F" if centered else ("L" if offset < 0 else "R")
            reason = "Mã ở giữa" if centered else ("Mã lệch trái" if offset < 0 else "Mã lệch phải")

        self.count = min(CONFIRM, self.count + 1)
        if self.count < CONFIRM:
            return "S", f"Đang xác nhận {self.count}/{CONFIRM}"
        self.near = False
        return cmd, reason

    def step(self, late=False):
        # Giả lập xe tiến 1 cm theo lệnh F của lượt trước khi mã vẫn ở giữa.
        if (self.mode == "AUTO" and self.approach and self.command == "F"
                and not late and self.visible and abs(self.x - MIDDLE) <= BAND and self.z > STOP):
            self.z -= 1
        self.command, self.reason = self.decide(late)
        return self.command


# Màu sắc và các thành phần hiển thị.
INK, MUTED, BLUE, RED = "#162844", "#53677F", "#205DE2", "#D53944"
BG, WHITE, PALE, LINE = "#F2F5FA", "#FFFFFF", "#EAF1FF", "#DFE7F1"
GREEN = "#087C60"
FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"


def font(px, bold=False):
    return FONT, -px, "bold" if bold else "normal"


def text(parent, caption, px=14, bold=False, color=INK, **opts):
    return tk.Label(parent, text=caption, font=font(px, bold), fg=color,
                    bg=parent["bg"], anchor="w", bd=0, padx=0, pady=0, **opts)


def button(parent, caption, action, bg=PALE, fg=BLUE, size=14):
    return tk.Button(parent, text=caption, command=action, bg=bg, fg=fg, bd=0,
                     activebackground="#B72736" if bg == RED else "#D1E1FF",
                     activeforeground=WHITE if bg == RED else INK, cursor="hand2",
                     relief="flat", font=font(size, True), padx=9, pady=8, takefocus=0,
                     highlightthickness=0)


def draw_hand(c, cx, cy, height, fingers):
    """Mỗi ngón là một đoạn thẳng bo hai đầu. Ngón gập có màu đậm hơn."""
    scale = height / 285
    def stroke(ax, ay, bx, by, size, color):
        c.create_line(cx + ax*scale, cy + ay*scale, cx + bx*scale, cy + by*scale,
                      capstyle="round", fill=color, width=size*scale)

    # Cổ tay, lòng bàn tay và bốn ngón theo thứ tự trỏ, giữa, áp út, út.
    stroke(0, 61, 0, 106, 69, "#97B3E2")
    stroke(-31, 28, 31, 28, 99, "#759BE5")
    for i, (x, y) in enumerate([(-57, -103), (-19, -128), (19, -114), (57, -79)]):
        if i < fingers:
            stroke(x, 15, x, y, 32, BLUE)
            stroke(x, y, x, y+1, 9, WHITE)
        else:
            stroke(x, -21, x, 12, 32, "#426AAA")
            stroke(x, -15, x, -14, 9, "#ACC6F5")
    if fingers == 5:
        stroke(-55, 46, -109, -22, 36, BLUE)
    else:
        stroke(-60, 39, -3, 10, 34, "#B6CEFA")


def draw_marker(c, x, y, z, h):
    cell = round(h * min(0.48, max(0.18, 17/z)) / 6)
    r = 3*cell
    c.create_rectangle(x-r-9, y-r-9, x+r+9, y+r+9, fill=WHITE, outline=GREEN, width=2)
    c.create_rectangle(x-r, y-r, x+r, y+r, fill="#112138", outline="")
    for i, row in enumerate(MARKER):
        for j, bit in enumerate(row):
            if bit == "1":
                a, b = x-r+j*cell, y-r+i*cell
                c.create_rectangle(a, b, a+cell, b+cell, fill=WHITE, outline="")
    c.create_rectangle(x-28, y-r-33, x+28, y-r-9, fill=GREEN, outline="")
    c.create_text(x, y-r-21, text="ID 7", font=font(13, True), fill=WHITE)


class Demo:
    def __init__(self, root):
        self.root, self.sim = root, Simulation()
        root.title("VH-Smart Car  |  Mô phỏng điều khiển")
        root.configure(bg=BG)
        root.geometry("1024x654")
        root.minsize(880, 565)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.details = False
        self.last_time = monotonic()
        self.last_view = None

        top = tk.Frame(root, bg=WHITE, padx=22, pady=14)
        top.grid(row=0, columnspan=2, sticky="ew")
        text(top, "VH", 22, True, BLUE).pack(side="left")
        text(top, " Smart Car", 22, True).pack(side="left")
        text(top, "MÔ PHỎNG    /    Không dùng webcam", 13, True, MUTED).pack(side="right")
        self.left = tk.Frame(root, bg=WHITE, padx=16, pady=15)
        self.left.grid(row=1, column=0, sticky="nsew", padx=(18, 14), pady=(16, 0))
        self.side = tk.Frame(root, bg=WHITE, padx=18, pady=16)
        self.side.grid(row=1, column=1, sticky="nsew", padx=(0, 18), pady=(16, 0))
        self.build_scene()
        self.build_side()

        keys = ("M   Thủ công      A   Tự động      N   Bắt đầu      Space   Dừng      "
                "H   Ẩn / hiện      I   Chi tiết      R   Đặt lại      Q   Thoát")
        self.help = text(root, keys, 13, False, MUTED)
        self.help.grid(row=2, columnspan=2, sticky="ew", padx=24, pady=13)
        root.bind("<KeyPress>", self.key)
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        self.set_mode("MANUAL")
        self.tick()

    def build_scene(self):
        bar = tk.Frame(self.left, bg=WHITE)
        bar.pack(fill="x", pady=(0, 12))
        self.title = text(bar, "", 17, True)
        self.title.pack(side="left")
        self.hide = button(bar, "", self.toggle_visible, size=13)
        self.hide.pack(side="right", padx=(6, 0))
        self.alt = button(bar, "", self.alternative, size=13)
        self.alt.pack(side="right")

        self.canvas = tk.Canvas(self.left, bg="#EDF3FC", width=1, height=1,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<Button-1>", self.drag)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.instructions = text(self.left, "", 13, False, MUTED)
        self.instructions.pack(fill="x", pady=(12, 8))

        self.manual_bar = tk.Frame(self.left, bg=WHITE, height=44)
        self.gesture_buttons = []
        for i, (caption, _, _) in enumerate(GESTURES):
            b = button(self.manual_bar, caption, lambda n=i: self.pose(n), size=13)
            b.grid(row=0, column=i, sticky="ew", padx=2, ipady=3)
            self.manual_bar.columnconfigure(i, weight=1, uniform="gesture")
            self.gesture_buttons.append(b)

        self.auto_bar = tk.Frame(self.left, bg=WHITE)
        self.distance = tk.IntVar(value=52)
        self.distance_text = text(self.auto_bar, "", 14, True, BLUE, width=7)
        self.distance_text.pack(side="left")
        self.slide = tk.Scale(self.auto_bar, from_=15, to=100, orient="horizontal",
                              showvalue=False, variable=self.distance, bd=0, width=13,
                              bg=BLUE, troughcolor="#C8D9F4", activebackground="#144ABC",
                              highlightthickness=0, sliderrelief="flat", sliderlength=20,
                              takefocus=0, command=self.change_distance)
        self.slide.pack(side="left", expand=True, fill="x", padx=(0, 14))
        self.approach = button(self.auto_bar, "", self.toggle_approach, size=13)
        self.approach.pack(side="right", ipady=3)

    def build_side(self):
        p = self.side
        p.columnconfigure(0, weight=1, uniform="modes")
        p.columnconfigure(1, weight=1, uniform="modes")
        p.rowconfigure(7, weight=1)
        text(p, "Chế độ điều khiển", 17, True).grid(row=0, columnspan=2, sticky="w")
        self.modes = {}
        for i, mode in enumerate(("MANUAL", "AUTO")):
            b = button(p, mode, lambda m=mode: self.set_mode(m))
            b.grid(row=1, column=i, sticky="ew", padx=(0, 3) if i == 0 else (3, 0),
                   ipady=3, pady=(12, 16))
            self.modes[mode] = b
        box = tk.Frame(p, bg=PALE, padx=14, pady=12)
        box.grid(row=2, columnspan=2, sticky="ew")
        text(box, "LỆNH HIỆN TẠI", 12, True, MUTED).pack(anchor="w")
        self.command = text(box, "", 26, True, BLUE)
        self.command.pack(anchor="w", pady=(6, 3))
        self.reason = text(box, "", 14, False, MUTED, width=30)
        self.reason.pack(anchor="w")
        self.labels = []
        for row in range(3, 7):
            label = text(p, "", 14, False, MUTED)
            value = text(p, "", 14, True)
            label.grid(row=row, column=0, sticky="w", pady=(13, 3))
            value.grid(row=row, column=1, sticky="e", pady=(13, 3))
            self.labels.append((label, value))
        self.start = button(p, "Bắt đầu   (N)", lambda: self.arm(True), BLUE, WHITE, 16)
        self.stop = button(p, "Dừng   (Space)", lambda: self.arm(False), RED, WHITE, 16)
        self.start.grid(row=8, columnspan=2, sticky="ew", ipady=5, pady=(10, 8))
        self.stop.grid(row=9, columnspan=2, sticky="ew", ipady=5)

    def set_mode(self, mode):
        self.sim.reset(mode)
        self.distance.set(self.sim.z)
        self.manual_bar.pack_forget()
        self.auto_bar.pack_forget()
        manual = mode == "MANUAL"
        (self.manual_bar if manual else self.auto_bar).pack(fill="x")
        self.canvas.config(cursor="arrow" if manual else "hand2")
        self.title.config(text="Cử chỉ mô phỏng" if manual else "Mục tiêu mô phỏng")
        self.instructions.config(text="Chọn một tư thế tay hoặc nhấn phím số từ 0 đến 5."
                                 if manual else "Kéo mã sang trái, phải. Kéo thanh bên dưới để đổi độ sâu Z.")
        for name, b in self.modes.items():
            b.config(bg=BLUE if name == mode else BG, fg=WHITE if name == mode else MUTED)
        self.refresh()

    def arm(self, enabled):
        self.sim.arm(enabled)
        self.refresh()

    def pose(self, n):
        s = self.sim
        s.visible, s.two, s.fingers = True, False, n
        self.draw()

    def toggle_visible(self):
        self.sim.visible = not self.sim.visible
        self.sim.two = False
        self.draw()

    def alternative(self):
        s = self.sim
        s.visible = True
        if s.mode == "MANUAL":
            s.two = not s.two
        else:
            s.x = MIDDLE
        self.draw()

    def toggle_approach(self):
        self.sim.approach = not self.sim.approach
        self.refresh()

    def change_distance(self, value):
        self.sim.z = int(float(value))
        self.sim.approach = False
        self.draw()

    def drag(self, event):
        if self.sim.mode == "AUTO" and self.sim.visible:
            self.sim.x = max(105, min(535, round(WIDTH*event.x/self.canvas.winfo_width())))
            self.draw()

    def key(self, event):
        key, s = event.keysym.lower(), self.sim
        if key in ("q", "escape"):
            self.root.destroy()
        elif key in ("m", "a", "r"):
            self.set_mode({"m": "MANUAL", "a": "AUTO", "r": s.mode}[key])
        elif key in ("n", "space"):
            self.arm(key == "n")
        elif key == "i":
            self.details = not self.details
            self.draw()
        elif key == "h":
            self.toggle_visible()
        elif s.mode == "MANUAL" and key in list("012345"):
            self.pose(int(key))
        elif s.mode == "AUTO" and key in ("left", "right"):
            s.x = max(105, min(535, s.x + (10 if key == "right" else -10)))
        elif s.mode == "AUTO" and key in ("up", "down"):
            s.approach = False
            s.z = min(100, max(15, s.z + (1 if key == "down" else -1)))
            self.distance.set(s.z)
        return "break"

    def draw(self):
        s, c = self.sim, self.canvas
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return
        c.delete("all")
        if s.mode == "AUTO":
            y = int(h * 0.68)
            c.create_rectangle(0, y, w, h, fill="#E0EAF7", outline="")
            for i in range(-8, 9):
                c.create_line(w/2+i*w/11, h, w/2+i*w/19, y, fill="#C7D6EB")
            for ratio in (0.68, 0.74, 0.83, 0.96):
                c.create_line(0, ratio*h, w, ratio*h, fill="#C7D6EB")
            for side in (-1, 1):
                x = w * (0.5 + side*BAND/WIDTH)
                c.create_line(x, 0, x, h, fill="#5488E9", width=2, dash=(6, 6))
            if s.visible:
                draw_marker(c, w*s.x/WIDTH, h*0.54, s.z, min(h, w*0.52))
            detail = f"x = {s.x} px    |    Vùng giữa 288–352 px"
        else:
            if s.visible:
                if s.two:
                    for ratio in (0.3, 0.7):
                        draw_hand(c, w*ratio, h/2, min(h*0.65, w*0.38), s.fingers)
                else:
                    draw_hand(c, w/2, h/2, h*0.79, s.fingers)
            detail = "Thứ tự mẫu    Cái  ·  Trỏ  ·  Giữa  ·  Áp út  ·  Út"

        if not s.visible:
            name = "tay" if s.mode == "MANUAL" else "mã"
            c.create_rectangle(0, 0, w, h, fill="#EDF3FC", outline="")
            c.create_text(w/2, h/2-12, text="Không thấy " + name, fill=INK, font=font(21, True))
            c.create_text(w/2, h/2+19, text="Nhấn H để hiện lại", fill=MUTED, font=font(14))
        elif self.details:
            c.create_text(13, 12, anchor="nw", text=detail, fill=MUTED, font=font(12, True))

    def refresh(self):
        s = self.sim
        self.command.config(text=f"{s.command}   {LABEL[s.command]}",
                            fg=GREEN if s.arrived else (RED if s.command == "S" else BLUE))
        self.reason.config(text=s.reason)
        self.start.config(text="Lượt mới   (N)" if s.enabled else "Bắt đầu   (N)")
        name = "tay" if s.mode == "MANUAL" else "mã"
        self.hide.config(text=("Ẩn " if s.visible else "Hiện ") + name)
        status = "Đến đích" if s.arrived else ("Đã bật" if s.enabled else "Tạm dừng")
        if s.mode == "MANUAL":
            self.alt.config(text="Một tay" if s.two else "Hai tay")
            for i, b in enumerate(self.gesture_buttons):
                active = s.visible and s.fingers == i
                b.config(bg=BLUE if active else PALE, fg=WHITE if active else BLUE)
            count = 0 if not s.visible else (2 if s.two else 1)
            gesture, bits, _ = GESTURES[s.fingers]
            rows = [("Số bàn tay", count), ("Cử chỉ", gesture if count == 1 else "—"),
                    ("Mẫu ngón", bits if count == 1 else "—")]
        else:
            self.alt.config(text="Về giữa")
            self.approach.config(text="Tự tiến: Bật" if s.approach else "Tự tiến: Tắt",
                                 bg=GREEN if s.approach else PALE,
                                 fg=WHITE if s.approach else BLUE)
            self.distance_text.config(text=f"{s.z} cm")
            rows = [("Độ lệch X", f"{s.x-MIDDLE:+d} px" if s.visible else "—"),
                    ("Độ sâu Z", f"{s.z} cm" if s.visible else "—"), ("Ngưỡng dừng", f"{STOP} cm")]
        for widgets, values in zip(self.labels, [("Trạng thái", status)] + rows):
            for widget, value in zip(widgets, values):
                widget.config(text=value)
        self.draw()

    def tick(self):
        s = self.sim
        now = monotonic()
        s.step(late=now - self.last_time > 0.5)
        self.last_time = now
        if s.mode == "AUTO" and self.distance.get() != s.z:
            self.distance.set(s.z)
        view = (s.mode, s.fingers, s.visible, s.two, s.x, s.z, s.approach, s.command, s.reason)
        if view != self.last_view:
            self.refresh()
            self.last_view = view
        self.root.after(FRAME_MS, self.tick)


def run_tests():
    """Chạy riêng phần logic, không khởi tạo cửa sổ."""
    s = Simulation()
    checks = 0

    def check(expected, late=False):
        nonlocal checks
        actual = s.step(late)
        if actual != expected:
            raise AssertionError(f"Ca {checks+1}: can {expected}, nhan {actual}")
        checks += 1

    def confirm(cmd):
        check("S")
        check("S")
        check(cmd)

    check("S")
    s.arm(True)
    for s.fingers, cmd in enumerate("SLRBFS"):
        confirm(cmd)
    s.fingers = 4
    confirm("F")
    s.two = True
    check("S")
    s.two, s.visible = False, False
    check("S")
    s.visible = True
    confirm("F")
    check("S", late=True)
    s.reset("AUTO")
    check("S")
    s.arm(True)
    confirm("F")
    for s.x, cmd in ((287, "L"), (288, "F"), (352, "F"), (353, "R")):
        check(cmd)
    s.z = 30
    check("S")
    s.x, s.z = 320, 33
    check("S")
    s.z = 34
    confirm("F")
    s.visible = False
    check("S")
    s.visible, s.z = True, 30
    for n in range(3):
        check("S")
        if s.arrived != (n == 2):
            raise AssertionError("Sai thoi diem ARRIVED")
    s.z = 60
    check("S")
    s.arm(True)
    confirm("F")
    s.arm(False)
    check("S")
    s.reset("AUTO")
    s.z, s.approach = 32, True
    s.arm(True)
    confirm("F")
    check("F")
    check("S")
    check("S")
    check("S")
    if not s.arrived or s.z != STOP:
        raise AssertionError("Sai nguong tu tien")
    print(f"OK - {checks}/{checks} (GUI simulator)")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        window = tk.Tk()
        Demo(window)
        window.mainloop()
