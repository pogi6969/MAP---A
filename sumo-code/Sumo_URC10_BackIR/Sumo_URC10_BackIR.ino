#include <Adafruit_NeoPixel.h>
#include <CytronMotorDriver.h>

// ==================== Pin Definitions ====================
#define BUTTON          3   // Wire to GND = connected, released = run
#define LED0            0
#define LED1            1
#define LeftDistance      A1
#define LeftMidDistance   A2
#define CenterDistance    A3
#define RightMidDistance  A4
#define RightDistance     10
#define BackDistance      2    // NEW: back IR sensor (digital, 1 = sensed like the right sensor). Change pin if needed.
#define LeftEdge          A0
#define RightEdge         A5

// ==================== Back turn settings ====================
#define TURN180_MS   260   // time for a full-speed 180 deg spin (tune on your robot)
#define BACK_ACTIVE  1     // value of BackDistance when it senses (set 0 if your sensor is active-low)

// ==================== Motor Driver Setup ====================
CytronMD motorL(PWM_DIR, 5, 4);  // Left motor: PWM = 5, DIR = 4
CytronMD motorR(PWM_DIR, 6, 7);  // Right motor: PWM = 6, DIR = 7

int lastSide = 1;   // last side the opponent was seen: -1 = left, 1 = right (decides the fastest spin direction)

// ============================================================
void setup() {
  Serial.begin(9600);

  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(LED0, OUTPUT);
  pinMode(LED1, OUTPUT);
  pinMode(LeftDistance, INPUT);
  pinMode(LeftMidDistance, INPUT);
  pinMode(CenterDistance, INPUT);
  pinMode(RightMidDistance, INPUT);
  pinMode(RightDistance, INPUT);
  pinMode(BackDistance, INPUT);
  pinMode(LeftEdge, INPUT);
  pinMode(RightEdge, INPUT);

  digitalWrite(LED0, LOW);
  digitalWrite(LED1, LOW);
  motorL.setSpeed(0);
  motorR.setSpeed(0);

  // ==================== WAIT FOR WIRE RELEASE ====================
  Serial.println("Waiting for wires to be pulled...");
  while (digitalRead(BUTTON) == LOW) {
  }

  Serial.println("Wires pulled!");
  delay(500);
  Serial.println("Starting loop...");

  //======================Facing Out============================
  motorL.setSpeed(-200);
  motorR.setSpeed(-200);
  delay(225);
  motorL.setSpeed(170);
  motorR.setSpeed(-170);
  delay(500);
}

// ==================== 180 TURN (fastest direction) ====================
// Spins full speed toward the side the opponent was last seen (shortest way round),
// stops early as soon as the front sensor sees it, and aborts if an edge is hit.
void turn180() {
  int dir = lastSide;   // 1 = spin right (clockwise), -1 = spin left
  if (analogRead(LeftDistance) > 90 || analogRead(LeftMidDistance) > 150) dir = -1;      // side sensor hint wins
  else if (digitalRead(RightDistance) == 1 || analogRead(RightMidDistance) > 150) dir = 1;

  Serial.println(dir > 0 ? "Back Detected -> 180 RIGHT" : "Back Detected -> 180 LEFT");
  motorL.setSpeed(255 * dir);
  motorR.setSpeed(-255 * dir);

  unsigned long t0 = millis();
  while (millis() - t0 < TURN180_MS) {
    if (analogRead(LeftEdge) > 250 || analogRead(RightEdge) > 250) break;   // edge: stop turning, edge code takes over
    if (millis() - t0 > TURN180_MS / 2 && analogRead(CenterDistance) > 120) break;  // opponent in front: attack now
  }
  motorL.setSpeed(255);   // face it and push
  motorR.setSpeed(255);
}

// ============================================================
void loop() {
  int leftEdgeValue  = analogRead(LeftEdge);
  int rightEdgeValue = analogRead(RightEdge);
  int leftDist       = analogRead(LeftDistance);
  int leftMidDist    = analogRead(LeftMidDistance);
  int centerDist     = analogRead(CenterDistance);
  int rightMidDist   = analogRead(RightMidDistance);
  int rightDist      = digitalRead(RightDistance);
  int backDist       = digitalRead(BackDistance);

  //=================DISTANCE SENSOR CALIBRATOR=================
  /*
  Serial.print("L: "); Serial.print(leftDist);
  Serial.print(" | LM: "); Serial.print(leftMidDist);
  Serial.print(" | C: "); Serial.print(centerDist);
  Serial.print(" | RM: "); Serial.print(rightMidDist);
  Serial.print(" | R: "); Serial.print(rightDist);
  Serial.print(" | B: "); Serial.println(backDist);
  delay(10);
  */

  // ==================== EDGE DETECTION (always first: don't fall off) ====================
  if (leftEdgeValue > 250) {
    Serial.println("Left Edge Detected");
    motorL.setSpeed(-150);
    motorR.setSpeed(-150);
    delay(250);
    motorL.setSpeed(180);
    motorR.setSpeed(-180);
    delay(150);
    return;
  }
  else if (rightEdgeValue > 250) {
    Serial.println("Right Edge Detected");
    motorL.setSpeed(-150);
    motorR.setSpeed(-150);
    delay(250);
    motorL.setSpeed(-180);
    motorR.setSpeed(180);
    delay(150);
    return;
  }

  // ==================== BACK DETECTION (priority over all distance sensors) ====================
  else if (backDist == BACK_ACTIVE && centerDist <= 120) {
    turn180();
    return;
  }

  // ==================== DISTANCE DETECTION ====================
  else if (centerDist > 120) {
    Serial.println("Front Detected");
    motorL.setSpeed(255);
    motorR.setSpeed(255);
    return;
  }
  else if (leftDist > 90) {
    Serial.println("Left Detected");
    lastSide = -1;
    motorL.setSpeed(0);
    motorR.setSpeed(200);
    delay(20);
    return;
  }
  else if (leftMidDist > 150) {
    Serial.println("Left MID Detected");
    lastSide = -1;
    motorL.setSpeed(0);
    motorR.setSpeed(170);
    delay(20);
    return;
  }
  else if (rightMidDist > 150) {
    Serial.println("Right MID Detected");
    lastSide = 1;
    motorL.setSpeed(170);
    motorR.setSpeed(0);
    delay(20);
    return;
  }
  else if (rightDist == 1) {
    Serial.println("Right Detected");
    lastSide = 1;
    motorL.setSpeed(200);
    motorR.setSpeed(0);
    delay(20);
    return;
  }

  // ==================== DEFAULT BEHAVIOR ====================
  else {
    motorL.setSpeed(50);
    motorR.setSpeed(55);
    Serial.println("Normal Run");
  }
}
