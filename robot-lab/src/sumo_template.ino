// ================================================================
//  SUMO FIGHTER - Arduino for the Cytron URC10 sumo robot controller      made with MR.D SIMULATOR LEGSCI
//  Chassis: {{MODEL}} ({{CLASS}}, {{MASS}} kg, {{RPM}} rpm motors, {{WHEEL}} mm wheels). Opponent sensors: {{OPPTXT}}. Edge sensors: {{EDGETXT}}.
//  Arduino IDE: board "Arduino Uno" (the URC10 is an ATmega328P). Check the sensor pins against your board labels.
//  Press the start button (START_BTN, or reset/power on if -1), the robot waits START_MS (5 s rule), then fights.
//  TEST_MODE 1 prints every sensor so you can set EDGE_WHITE and check the IR sensors.
// ================================================================
#include <Arduino.h>

// ---------------- PINS ----------------
const int M1_PWM = {{M1P}}, M1_DIR = {{M1D}};     // left motor (URC10 motor 1: PWM 5, DIR 4)
const int M2_PWM = {{M2P}}, M2_DIR = {{M2D}};     // right motor (URC10 motor 2: PWM 6, DIR 7)
const bool FLIP_L = {{FLIPL}}, FLIP_R = {{FLIPR}};  // true if that wheel turns the wrong way
const int START_BTN = {{BTNP}};                   // start button / remote start pin, -1 = start on power-up
// opponent sensors (digital IR, e.g. JS40F / Sharp digital). -1 = not fitted
const int IR_F = {{IRF}}, IR_FL = {{IRFL}}, IR_FR = {{IRFR}}, IR_L = {{IRL}}, IR_R = {{IRR}}, IR_B = {{IRB}};
const bool IR_ACTIVE_LOW = {{IRLOW}};              // true = the sensor pulls its output LOW when it sees the opponent
// edge (line) sensors, analog: white ring border reads LOW. -1 = not fitted
const int EDGE_FL = {{EFL}}, EDGE_FR = {{EFR}};

// ---------------- SETTINGS ----------------
const int TEST_MODE = 0;                // 1 = print sensors only
const unsigned long START_MS = {{STARTMS}};   // wait after the button (rules: 5000)
const int START_MOVE = {{STARTMOVE}};   // 0 = charge straight, 1 = side step left, 2 = side step right, 3 = spin search
const int ATTACK = {{ATK}};             // PWM when the opponent is straight ahead
const int SEARCH = {{SRCH}};            // PWM while searching
const int TURN = {{TRN}};               // PWM when turning toward the opponent
const int SEARCH_STYLE = {{SSTYLE}};    // 0 = spin in place, 1 = wide arc, 2 = zig-zag
const int EDGE_WHITE = {{EDGEW}};       // analogRead below this = white border
const unsigned long ESC_BACK = {{ESCB}};  // ms backing off the border
const unsigned long ESC_TURN = {{ESCT}};  // ms turning away from the border

bool seen(int pin) { if (pin < 0) return false; int v = digitalRead(pin); return IR_ACTIVE_LOW ? v == LOW : v == HIGH; }
bool white(int pin) { return pin >= 0 && analogRead(pin) < EDGE_WHITE; }
void motor(int pwm, int dir, int v, bool flip) {     // URC10: PWM pin = speed, DIR pin = direction
  v = constrain(v, -255, 255); if (flip) v = -v;
  digitalWrite(dir, v < 0 ? HIGH : LOW); analogWrite(pwm, abs(v));
}
void drive(int l, int r) { motor(M1_PWM, M1_DIR, l, FLIP_L); motor(M2_PWM, M2_DIR, r, FLIP_R); }

unsigned long t0, actUntil = 0;
int actL = 0, actR = 0, lastSide = 1;
void act(int l, int r, unsigned long ms) { actL = l; actR = r; actUntil = millis() + ms; drive(l, r); }

void setup() {
  Serial.begin(115200);
  int outs[] = {M1_PWM, M1_DIR, M2_PWM, M2_DIR};
  for (int p : outs) pinMode(p, OUTPUT);
  int irs[] = {IR_F, IR_FL, IR_FR, IR_L, IR_R, IR_B};
  for (int p : irs) if (p >= 0) pinMode(p, IR_ACTIVE_LOW ? INPUT_PULLUP : INPUT);
  drive(0, 0);
  if (START_BTN >= 0) { pinMode(START_BTN, INPUT_PULLUP); while (digitalRead(START_BTN) == HIGH) delay(5); }
  if (TEST_MODE) return;
  delay(START_MS);                                 // 5 s rule
  t0 = millis();
  if (START_MOVE == 0) act(ATTACK, ATTACK, 250);
  else if (START_MOVE == 1) act(-TURN, TURN, 180);
  else if (START_MOVE == 2) act(TURN, -TURN, 180);
  else act(-SEARCH, SEARCH, 100);
}

void loop() {
  if (TEST_MODE) {
    Serial.print("IR F "); Serial.print(seen(IR_F)); Serial.print(" FL "); Serial.print(seen(IR_FL)); Serial.print(" FR "); Serial.print(seen(IR_FR));
    Serial.print(" L "); Serial.print(seen(IR_L)); Serial.print(" R "); Serial.print(seen(IR_R)); Serial.print(" B "); Serial.print(seen(IR_B));
    Serial.print(" | edge FL "); Serial.print(EDGE_FL >= 0 ? analogRead(EDGE_FL) : -1); Serial.print(" FR "); Serial.println(EDGE_FR >= 0 ? analogRead(EDGE_FR) : -1);
    delay(150); return;
  }
  unsigned long now = millis();
  bool fl = white(EDGE_FL), fr = white(EDGE_FR);
  if (fl || fr) {                                   // front at the border: back off, turn away
    if (now >= actUntil || actL >= 0 || actR >= 0) {
      drive(-ATTACK, -ATTACK); delay(ESC_BACK);
      if (fl && !fr) act(TURN, -TURN, ESC_TURN); else act(-TURN, TURN, ESC_TURN);
    }
    return;
  }
  if (now < actUntil) return;                         // finish the current move
  bool F = seen(IR_F), FL = seen(IR_FL), FR = seen(IR_FR), L = seen(IR_L), R = seen(IR_R), B = seen(IR_B);
  if (F && FL && !FR) drive(ATTACK * 85 / 100, ATTACK);
  else if (F && FR && !FL) drive(ATTACK, ATTACK * 85 / 100);
  else if (F) drive(ATTACK, ATTACK);                // straight at it: full power
  else if (FL) { drive(SEARCH / 4, TURN); lastSide = -1; }
  else if (FR) { drive(TURN, SEARCH / 4); lastSide = 1; }
  else if (L) { drive(-TURN, TURN); lastSide = -1; }
  else if (R) { drive(TURN, -TURN); lastSide = 1; }
  else if (B) drive(TURN * lastSide, -TURN * lastSide);       // behind: spin round
  else if (SEARCH_STYLE == 0) drive(SEARCH * lastSide, -SEARCH * lastSide);
  else if (SEARCH_STYLE == 1) drive(SEARCH, SEARCH / 2);
  else { bool z = ((now - t0) / 600) % 2; drive(z ? SEARCH : SEARCH / 3, z ? SEARCH / 3 : SEARCH); }
}
