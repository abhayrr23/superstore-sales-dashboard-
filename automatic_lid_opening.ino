/*
  Automatic Lid Opening
  ---------------------
  An HC-SR04 ultrasonic sensor detects a hand or object near the lid.
  An SG90 servo opens the lid, keeps it open while something is detected,
  then closes it after a short delay.

  Wiring (Arduino Uno / Nano):
    HC-SR04  VCC -> 5V   GND -> GND   TRIG -> D9   ECHO -> D10
    SG90     Red -> 5V   Brown -> GND   Orange (signal) -> D6
  Tip: if the servo jitters, power it from a separate 5V supply
  and connect its GND to the Arduino GND.

  Serial Monitor (9600 baud) prints:  millis,distance_cm,state
  so you can log and analyse usage later.
*/

#include <Servo.h>

const uint8_t TRIG_PIN  = 9;
const uint8_t ECHO_PIN  = 10;
const uint8_t SERVO_PIN = 6;

const int OPEN_ANGLE  = 90;               // lid open position
const int CLOSED_ANGLE = 0;               // lid closed position
const int DETECT_DISTANCE_CM = 20;        // open if object is closer than this
const unsigned long CLOSE_DELAY_MS = 3000; // keep open this long after last detection
const unsigned long MAX_ECHO_US = 25000;   // ~4 m timeout for pulseIn

Servo lidServo;
bool lidOpen = false;
unsigned long lastDetectedAt = 0;

// Single distance reading in cm (returns 999 if no echo)
int readDistanceOnce() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long duration = pulseIn(ECHO_PIN, HIGH, MAX_ECHO_US);
  if (duration == 0) return 999;
  return (int)(duration * 0.034 / 2);
}

// Median of 3 readings removes random spikes
int readDistance() {
  int a = readDistanceOnce();
  delay(10);
  int b = readDistanceOnce();
  delay(10);
  int c = readDistanceOnce();
  if ((a >= b && a <= c) || (a <= b && a >= c)) return a;
  if ((b >= a && b <= c) || (b <= a && b >= c)) return b;
  return c;
}

// Move servo slowly so the lid does not slam
void moveLid(int target) {
  int current = lidServo.read();
  int stepDir = (target > current) ? 1 : -1;
  for (int pos = current; pos != target; pos += stepDir) {
    lidServo.write(pos);
    delay(8);
  }
  lidServo.write(target);
}

void setup() {
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  lidServo.attach(SERVO_PIN);
  lidServo.write(CLOSED_ANGLE);
  Serial.begin(9600);
  Serial.println("millis,distance_cm,state");
}

void loop() {
  int distance = readDistance();
  unsigned long now = millis();

  if (distance < DETECT_DISTANCE_CM) {
    lastDetectedAt = now;
    if (!lidOpen) {
      moveLid(OPEN_ANGLE);
      lidOpen = true;
    }
  } else if (lidOpen && (now - lastDetectedAt > CLOSE_DELAY_MS)) {
    moveLid(CLOSED_ANGLE);
    lidOpen = false;
  }

  Serial.print(now);
  Serial.print(",");
  Serial.print(distance);
  Serial.print(",");
  Serial.println(lidOpen ? "OPEN" : "CLOSED");

  delay(100);
}
