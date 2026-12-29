#include <Arduino.h>
#include <SoftwareSerial.h>

SoftwareSerial BTSerial(2, 3);

const int ENA = 5;
const int IN1 = 8;
const int IN2 = 9;

const int ENB = 6;
const int IN3 = 10;
const int IN4 = 11;

int motorSpeed = 200;

void xuLyLenh(char cmd);
void goForward();
void goBackward();
void turnLeft();
void turnRight();
void stopRobot();

void setup() {
  Serial.begin(9600);
  BTSerial.begin(9600);

  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(ENB, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);

  stopRobot();
  Serial.println("VH-Smart Robot (PWM Mode) da san sang!");
  Serial.println("Lenh: 1/F (Tien), 2/B (Lui), 3/L (Trai), 4/R (Phai), 5/S (Dung)");
}

void loop() {
  char cmd = 0;

  if (BTSerial.available()) {
    cmd = BTSerial.read();
    if (cmd == '\r' || cmd == '\n' || cmd == ' ') return;
    Serial.print("[Bluetooth] Nhan lenh: ");
    Serial.println(cmd);
  } else if (Serial.available()) {
    cmd = Serial.read();
    if (cmd == '\r' || cmd == '\n' || cmd == ' ') return;
    Serial.print("[USB Serial] Nhan lenh: ");
    Serial.println(cmd);
  }

  if (cmd != 0) {
    xuLyLenh(cmd);
  }
}

void xuLyLenh(char cmd) {
  switch (cmd) {
    case 'F': case 'f': case '1': goForward(); break;
    case 'B': case 'b': case '2': goBackward(); break;
    case 'L': case 'l': case '3': turnLeft(); break;
    case 'R': case 'r': case '4': turnRight(); break;
    case 'S': case 's': case '5': case '0': stopRobot(); break;
    default: break;
  }
}

void goForward() {
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  Serial.println("-> TIEN");
}

void goBackward() {
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);
  digitalWrite(IN1, LOW);  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, LOW);  digitalWrite(IN4, HIGH);
  Serial.println("-> LUI");
}

void turnLeft() {
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);
  digitalWrite(IN1, LOW);  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  Serial.println("-> RE TRAI");
}

void turnRight() {
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);  digitalWrite(IN4, HIGH);
  Serial.println("-> RE PHAI");
}

void stopRobot() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
  digitalWrite(IN1, LOW);  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);  digitalWrite(IN4, LOW);
  Serial.println("-> DUNG");
}