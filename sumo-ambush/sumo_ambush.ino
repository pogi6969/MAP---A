#define DEBUG   0   // 1 = Serial prints ON, LEDs OFF (pins 0/1 shared with Serial); 0 = Serial OFF, LEDs work
#define USE_IMU 0   // 1 = use MPU-6050 for contact detection (see imuHit); 0 = fallback without IMU

#include <CytronMotorDriver.h>
#if USE_IMU
#include <Wire.h>
#endif

// ==================== Pin Definitions ====================
#define BUTTON        3     // start wire 1: wired to GND = connected, pulled = run (no extra delay)
#define BUTTON2       2     // start wire 2 (D2): wired to GND = connected, pulled = run after D2_DELAY_MS
#define LED0          0
#define LED1          1
#define LeftDistance  A4
#define FrontDistance A3
#define BackDistance  A0
#define RightDistance A2
#define LeftEdge      A5
#define RightEdge     A1

CytronMD motorL(PWM_DIR, 5, 4);   // Left motor:  PWM 5, DIR 4
CytronMD motorR(PWM_DIR, 6, 7);   // Right motor: PWM 6, DIR 7

// ==================== SETTINGS ====================
const int  MOTOR_L_DIR = -1;         // -1 = left motor reversed (robot drove backward). One wheel wrong? set that one to 1
const int  MOTOR_R_DIR = -1;         // -1 = right motor reversed
const int  TEST_MODE = 0;            // 1 = print sensors only, motors off (needs DEBUG 1)
const unsigned long START_MS = 0;    // wait after pin 3 wire pull (rules: 5000)
const unsigned long D2_DELAY_MS = 3000; // wait after D2 wire pull
const int  START_MOVE = 4;           // 0 = charge, 1 = side step left, 2 = side step right, 3 = spin, 4 = none (straight into AMBUSH)

const unsigned long TICK_MS = 5;     // main loop period
const byte CONFIRM = 3;              // consecutive readings needed to trust an enemy (2-3)

// --- Priority 1: edge ---
const int  EDGE_THRESHOLD = 250;     // analogRead ABOVE this = border
const int  ESC_SPEED = 150;
const unsigned long ESC_BACK = 250;  // ms reversing
const unsigned long ESC_TURN = 250;  // ms turning
const int  ESC_TURN_SPEED = 180;

// --- Priority 2: lunge ---
const int  ATTACK = 255;
const int  TURN   = 200;             // side-step speed (START_MOVE 1/2)
const int  LUNGE_START = 120;        // lunge starts here and ramps up to ATTACK
const unsigned long RAMP_MS = 150;
const unsigned long LUNGE_MAX = 400; // no contact within this -> abort and return to rim
const int  FLANK_PCT = 85;           // inner wheel % when only the front sensor sees (slight offset = side hit)
const int  STEER_PCT = 20;           // inner wheel % when only a side sensor sees (hard turn toward it)
const unsigned long LOST_MS = 120;   // target gone this long = lunge over
const unsigned long CONTACT_MS = 120;// no-IMU fallback: front sensor held this long = "in contact"
const int  RETURN_SPEED = 200;       // reverse speed when returning to rim
const int  RETURN_PCT = 70;          // reverse for this % of the lunge time (stay inside the rim)

// --- Priority 3: ambush / hunt ---
const unsigned long AMBUSH_LIMIT = 8000; // ms in AMBUSH before switching to HUNT
const unsigned long VANISH_MS = 300;     // two enemies seen, then not for this long = one vanished -> HUNT
const unsigned long PANIC_MS = 300;      // enemy held in front this long in AMBUSH = it's on us, fight (0 = off)
const int  CREEP = 50;                   // ambush creep speed (and SEARCH_STYLE 3)
const int  CREEP_BIAS = 8;               // wheel speed difference to keep the nose slightly inward
const bool RIM_ON_LEFT = true;           // true = rim is on the bot's left, so it veers right (inward)

const int  SEARCH = 120;
const int  SEARCH_STYLE = 3;             // HUNT search: 0 = spin toward lastSide, 1 = wide arc, 2 = zig-zag, 3 = creep forward

#if USE_IMU
const uint8_t IMU_ADDR = 0x68;           // MPU-6050
const long IMU_HIT_DELTA = 6000;         // change in |ax|+|ay|+|az| (raw, 16384 = 1 g) that counts as a hit
#endif

// ==================== State ====================
enum Esc   { E_NONE, E_BACKING, E_TURNING };
enum Strat { AMBUSH, HUNT };
enum Phase { IDLE, LUNGING, RETURNING };

Esc   esc   = E_NONE;
Strat strat = AMBUSH;
Phase phase = IDLE;

unsigned long lastTick = 0, t0 = 0, actUntil = 0;
unsigned long escUntil = 0, retUntil = 0;
unsigned long ambushStart = 0, lastTwo = 0, lungeStart = 0, lastSeen = 0, fSince = 0;
int  escL = 0, escR = 0;
int  lastSide = 1;                 // -1 = opponent last seen left, 1 = right
bool sawTwo = false, contact = false, fWas = false;
bool rL = false, rF = false, rR = false;   // raw enemy readings this tick
byte cntL = 0, cntF = 0, cntR = 0;         // consecutive-reading counters

// ==================== Helpers ====================
bool before(unsigned long now, unsigned long t) { return (long)(now - t) < 0; }   // millis() rollover safe

void drive(int l, int r) {
  l = constrain(l, -255, 255) * MOTOR_L_DIR;
  r = constrain(r, -255, 255) * MOTOR_R_DIR;
  motorL.setSpeed(l);
  motorR.setSpeed(r);
}
void act(int l, int r, unsigned long ms) { drive(l, r); actUntil = millis() + ms; }

bool seen(int pin)   { return digitalRead(pin) == LOW; }     // LOW = opponent detected
bool onEdge(int pin) { return analogRead(pin) > EDGE_THRESHOLD; }

void leds(bool on) {
#if !DEBUG
  digitalWrite(LED0, on); digitalWrite(LED1, on);
#endif
}

void dbg(const char *s) {
#if DEBUG
  Serial.println(s);
#endif
}

void setStrat(Strat s, const char *why) {
  strat = s;
  if (s == AMBUSH) ambushStart = millis();
#if DEBUG
  Serial.print(s == AMBUSH ? "AMBUSH: " : "HUNT: "); Serial.println(why);
#endif
}

void tally(bool raw, byte &c) {
  if (raw) { if (c < CONFIRM) c++; } else c = 0;
}

void readEnemy(unsigned long now) {
  rL = seen(LeftDistance); rF = seen(FrontDistance); rR = seen(RightDistance);
  tally(rL, cntL); tally(rF, cntF); tally(rR, cntR);
  if (rF && !fWas) fSince = now;
  fWas = rF;
}

// ---- IMU contact detection (optional) ----
#if USE_IMU
long lastMag = 0;
void imuBegin() {
  Wire.begin();
  Wire.beginTransmission(IMU_ADDR); Wire.write(0x6B); Wire.write(0); Wire.endTransmission();  // wake up
}
int16_t imuWord() {
  uint8_t hi = Wire.read();          // read high byte first, then low (fixed read order)
  uint8_t lo = Wire.read();
  return (int16_t)((hi << 8) | lo);
}
bool imuHit() {
  Wire.beginTransmission(IMU_ADDR); Wire.write(0x3B); Wire.endTransmission(false);
  Wire.requestFrom(IMU_ADDR, (uint8_t)6);
  if (Wire.available() < 6) return false;
  long ax = imuWord(), ay = imuWord(), az = imuWord();
  long mag = labs(ax) + labs(ay) + labs(az);
  bool hit = lastMag != 0 && labs(mag - lastMag) > IMU_HIT_DELTA;
  lastMag = mag;
  return hit;
}
#endif

bool contactNow(unsigned long now) {
#if USE_IMU
  return imuHit();
#else
  return rF && (now - fSince >= CONTACT_MS);
#endif
}

// ---- start wires: wait until a connected wire is pulled; returns the pin that was pulled ----
int waitForStart() {
  byte armed3 = 0, armed2 = 0, pulled3 = 0, pulled2 = 0;
  for (;;) {
    bool in3 = digitalRead(BUTTON) == LOW, in2 = digitalRead(BUTTON2) == LOW;   // LOW = wire still in
    if (in3) armed3 = 1;                               // only a wire that was plugged in can start it
    if (in2) armed2 = 1;
    pulled3 = (armed3 && !in3) ? pulled3 + 1 : 0;      // debounce: 5 readings in a row (50 ms)
    pulled2 = (armed2 && !in2) ? pulled2 + 1 : 0;
    if (pulled3 >= 5) return BUTTON;
    if (pulled2 >= 5) return BUTTON2;
    delay(10);
  }
}

// ---- Priority 1: escape ----
void startEscape(unsigned long now, bool turnRight) {
  escL = turnRight ?  ESC_TURN_SPEED : -ESC_TURN_SPEED;
  escR = turnRight ? -ESC_TURN_SPEED :  ESC_TURN_SPEED;
  drive(-ESC_SPEED, -ESC_SPEED);
  esc = E_BACKING;
  escUntil = now + ESC_BACK;
  phase = IDLE;                      // abort any lunge / return
  actUntil = now;                    // cancel any opening move
  cntL = cntF = cntR = 0;
}

// ---- Priority 2: lunge ----
void steer(int sp, int dir, int pct) {          // dir -1 = curve left, 1 = curve right
  if (dir < 0) drive((long)sp * pct / 100, sp);
  else         drive(sp, (long)sp * pct / 100);
}

void startLunge(unsigned long now) {
  phase = LUNGING; lungeStart = now; lastSeen = now; contact = false;
  dbg("LUNGE");
}

void abortLunge(unsigned long now, unsigned long el) {
  dbg("ABORT -> rim");
  if (seen(BackDistance)) { phase = IDLE; return; }     // enemy behind us: don't reverse into it
  drive(-RETURN_SPEED, -RETURN_SPEED);
  retUntil = now + el * RETURN_PCT / 100;
  phase = RETURNING;
}

// true = lunge handled this tick (motors set); false = lunge finished, continue normal logic
bool lunge(unsigned long now) {
  unsigned long el = now - lungeStart;
  if (rL || rF || rR) lastSeen = now;
  if (!contact && contactNow(now)) { contact = true; dbg("CONTACT"); }

  bool lost = (now - lastSeen) > LOST_MS;
  if (!contact && (el > LUNGE_MAX || lost)) { abortLunge(now, el); return true; }
  if (contact && lost) { phase = IDLE; contact = false; return false; }

  int sp = (el >= RAMP_MS) ? ATTACK : LUNGE_START + (long)(ATTACK - LUNGE_START) * el / RAMP_MS;
  int side = (rL && !rR) ? -1 : (rR && !rL) ? 1 : lastSide;

  if (contact)       drive(sp, sp);                // locked on: push straight
  else if (rF)       steer(sp, side, FLANK_PCT);   // slight offset so we hit the side, not the nose
  else if (rL || rR) steer(sp, side, STEER_PCT);   // target only at the side: turn hard into it
  else               drive(sp, sp);                // one-tick blip: hold heading
  return true;
}

// =================== Setup ===================
void setup() {
#if DEBUG
  Serial.begin(9600);
#else
  pinMode(LED0, OUTPUT);
  pinMode(LED1, OUTPUT);
#endif
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(BUTTON2, INPUT_PULLUP);
  pinMode(LeftDistance, INPUT);
  pinMode(FrontDistance, INPUT);
  pinMode(BackDistance, INPUT);
  pinMode(RightDistance, INPUT);
  pinMode(LeftEdge, INPUT);
  pinMode(RightEdge, INPUT);
#if USE_IMU
  imuBegin();
#endif

  drive(0, 0);
  leds(false);

  if (TEST_MODE) return;

  dbg("Waiting for a wire to be pulled (pin 3 = go, D2 = 3 s delay)...");
  int pin = waitForStart();
  if (pin == BUTTON2) { dbg("D2 pulled: 3 s delay"); delay(D2_DELAY_MS); }
  else                { dbg("Pin 3 pulled");         delay(START_MS); }

  t0 = millis();
  ambushStart = t0;
  lastTick = t0;
  leds(true);
  dbg("Starting loop...");

  if      (START_MOVE == 0) act(ATTACK, ATTACK, 250);
  else if (START_MOVE == 1) act(-TURN, TURN, 180);
  else if (START_MOVE == 2) act(TURN, -TURN, 180);
  else if (START_MOVE == 3) act(-SEARCH, SEARCH, 100);
  else                      actUntil = t0;
}

// ============================================================
void loop() {
  if (TEST_MODE) {
#if DEBUG
    Serial.print("Dist L "); Serial.print(seen(LeftDistance));
    Serial.print(" F ");     Serial.print(seen(FrontDistance));
    Serial.print(" R ");     Serial.print(seen(RightDistance));
    Serial.print(" B ");     Serial.print(seen(BackDistance));
    Serial.print(" | Edge L "); Serial.print(analogRead(LeftEdge));
    Serial.print(" R ");        Serial.print(analogRead(RightEdge));
    Serial.print(" | Wire3 ");  Serial.print(digitalRead(BUTTON) == LOW ? "in" : "out");
    Serial.print(" D2 ");       Serial.println(digitalRead(BUTTON2) == LOW ? "in" : "out");
    delay(150);
#endif
    return;
  }

  unsigned long now = millis();
  if (now - lastTick < TICK_MS) return;       // run every 5 ms
  lastTick = now;

  // ========== PRIORITY 1: never fall (always wins) ==========
  if (esc == E_BACKING) {                     // reversing off the edge: let it finish
    if (before(now, escUntil)) return;
    esc = E_TURNING;
    drive(escL, escR);
    escUntil = now + ESC_TURN;
    return;
  }

  int le = analogRead(LeftEdge), re = analogRead(RightEdge);
  bool l = le > EDGE_THRESHOLD, r = re > EDGE_THRESHOLD;
  if (l || r) {                               // also interrupts a turn, a lunge or a return
#if DEBUG
    Serial.print(l ? "Left Edge " : "Right Edge ");
    Serial.println(l ? le : re);
#endif
    startEscape(now, l);                      // left edge -> turn right, right edge -> turn left, both -> right
    return;
  }

  if (esc == E_TURNING) {
    if (before(now, escUntil)) return;
    esc = E_NONE;
  }

  if (before(now, actUntil)) return;          // opening move
  if (phase == RETURNING) {                   // reversing back toward the rim after an aborted lunge
    if (before(now, retUntil)) return;
    phase = IDLE;
  }

  // ========== Sense ==========
  readEnemy(now);
  bool cl = cntL >= CONFIRM, cf = cntF >= CONFIRM, cr = cntR >= CONFIRM;
  byte n = cl + cf + cr;                      // sensors that confirm an enemy
  if (n >= 2) { sawTwo = true; lastTwo = now; }   // two enemies close together
  if (cl && !cr)      lastSide = -1;
  else if (cr && !cl) lastSide = 1;

  // ========== AMBUSH -> HUNT ==========
  if (strat == AMBUSH) {
    if (now - ambushStart > AMBUSH_LIMIT)                    setStrat(HUNT, "timer");
    else if (sawTwo && n < 2 && now - lastTwo > VANISH_MS)   setStrat(HUNT, "one enemy vanished");
  }

  // ========== PRIORITY 2: hit when you can see a target ==========
  if (phase == LUNGING) {
    if (lunge(now)) return;
  } else if (n > 0) {
    bool panic = PANIC_MS > 0 && cf && (now - fSince >= PANIC_MS);
    if (strat == HUNT || n >= 2 || panic) {   // AMBUSH: single enemy -> keep waiting
      startLunge(now);
      lunge(now);
      return;
    }
  }

  // ========== PRIORITY 3: otherwise wait or creep ==========
  if (strat == AMBUSH) {
    int bias = RIM_ON_LEFT ? CREEP_BIAS : -CREEP_BIAS;       // nose slightly inward
    drive(CREEP + bias, CREEP - bias);
  }
  else if (SEARCH_STYLE == 0) drive(SEARCH * lastSide, -SEARCH * lastSide);
  else if (SEARCH_STYLE == 1) drive(SEARCH, SEARCH / 2);
  else if (SEARCH_STYLE == 2) {
    bool z = ((now - t0) / 600) % 2;
    drive(z ? SEARCH : SEARCH / 3, z ? SEARCH / 3 : SEARCH);
  }
  else drive(CREEP, CREEP);
}
