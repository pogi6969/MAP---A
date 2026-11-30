// ================================================================
//  MAZE RUNNER - Arduino for the Cytron MOTION 2350 Pro      made with Dracobots Robot Lab
//  Maze {{H}} rows x {{W}} columns, start row {{SR}} column {{SC}} facing {{SHN}}, goal: {{GOALTXT}}
//  RUN_MODE 0 = drive the shortest path from your maze picture (walls checked on the way)
//  RUN_MODE 1 = search with flood fill (maps the maze with the sensors), back to start, then speed run
//  Arduino IDE: Boards Manager -> "Raspberry Pi Pico/RP2040/RP2350" by Earle Philhower,
//               board "Cytron MOTION 2350 Pro" (or "Generic RP2350").
//  Press button GP20 to start. The buzzer (GP22) beeps at start and at the goal.
//  Sensors: {{NSONAR}} ultrasonic (HC-SR04 type, 3.3 V version, or a voltage divider on ECHO): {{SONARTXT}}.
//  A missing side sensor is replaced by turning and looking with the front sensor.
//  First tune MS_PER_CELL and MS_PER_90 with TEST_MODE 1 and 2.
// ================================================================
#include <Arduino.h>
#include <EEPROM.h>

// ---------------- PINS (check the labels on your board) ----------------
const int M1A = {{M1A}}, M1B = {{M1B}};          // left motor (M1)
const int M2A = {{M2A}}, M2B = {{M2B}};          // right motor (M2)
const int TRIG_F = {{TF}}, ECHO_F = {{EF}};      // front ultrasonic
const int TRIG_L = {{TL}}, ECHO_L = {{EL}};      // left ultrasonic
const int TRIG_R = {{TR}}, ECHO_R = {{ER}};      // right ultrasonic
const bool HAS_L = {{HASL}}, HAS_R = {{HASR}};   // false = that sensor is not fitted
const int TRIG_FL22 = {{TFL22}}, ECHO_FL22 = {{EFL22}};  // front-left ultrasonic, 22.5 degrees left of straight ahead
const int TRIG_FR22 = {{TFR22}}, ECHO_FR22 = {{EFR22}};  // front-right ultrasonic, 22.5 degrees right
const int TRIG_FL45 = {{TFL45}}, ECHO_FL45 = {{EFL45}};  // front-left ultrasonic, 45 degrees left
const int TRIG_FR45 = {{TFR45}}, ECHO_FR45 = {{EFR45}};  // front-right ultrasonic, 45 degrees right
const bool HAS_FL22 = {{HASFL22}}, HAS_FR22 = {{HASFR22}}, HAS_FL45 = {{HASFL45}}, HAS_FR45 = {{HASFR45}};
const int BTN = 20, BUZZER = 22;                 // MOTION 2350 Pro: user button GP20, piezo buzzer GP22

// ---------------- MAZE (from the app) ----------------
const int ROWS = {{H}}, COLS = {{W}};
const int START_R = {{SR}}, START_C = {{SC}}, START_H = {{SH}};   // heading 0 up, 1 right, 2 down, 3 left (as in the picture)
const int NGOALS = {{NG}};
const int GOAL_RC[NGOALS][2] = { {{GOALS}} };
const char APP_PATH[] = "{{PATH}}";              // N E S W = up right down left in the picture
const char* const APP_MAP[ROWS] = {              // walls per cell, rows from the top: hex digit = N1 + E2 + S4 + W8
{{MAPROWS}}
};

// ---------------- SETTINGS ----------------
const int RUN_MODE = {{MODE}};          // 0 = drive the app path, 1 = flood-fill search
const int TEST_MODE = 0;                // 1 = drive 1 cell (tune MS_PER_CELL), 2 = turn 90 right (tune MS_PER_90), 3 = print sensors
const int SPEED = {{SPD}};              // PWM 0-255 driving straight
const int TURN_SPEED = {{TSPD}};        // PWM while turning
const int MS_PER_CELL = {{MSC}};        // ms to drive one cell at SPEED
const int MS_PER_90 = {{MS90}};         // ms to turn 90 degrees at TURN_SPEED
const float WALL_CM = {{WALL}};         // side or front reading below this = wall next to this cell
const float FRONT_STOP_CM = {{FSTOP}};  // distance to a wall ahead when the robot is in the cell centre
const float SIDE_CM = {{SIDE}};         // side reading when centred between walls
const float DIAG22_CM = {{DIAG22}};     // 22.5 degree sensors: reading when centred between walls
const float DIAG45_CM = {{DIAG45}};     // 45 degree sensors: reading when centred between walls
const float S22 = 0.3827, S45 = 0.7071; // sin(22.5), sin(45)
const float KP = {{KP}};                // steering per cm off centre
const float KD = {{KD}};                // steering per cm/s the robot drifts (keeps it straight)
const int TRIM = {{TRIM}};              // + if the robot drifts left, - if it drifts right

uint8_t walls[ROWS][COLS];              // bit 0 N, 1 E, 2 S, 3 W
bool seen[ROWS][COLS];
int dist[ROWS][COLS];
const int DR[4] = {-1, 0, 1, 0}, DC[4] = {0, 1, 0, -1};
int r = START_R, c = START_C, h = START_H;

bool inside(int rr, int cc) { return rr >= 0 && cc >= 0 && rr < ROWS && cc < COLS; }
void addWall(int rr, int cc, int d) {
  walls[rr][cc] |= 1 << d;
  int nr = rr + DR[d], nc = cc + DC[d];
  if (inside(nr, nc)) walls[nr][nc] |= 1 << ((d + 2) % 4);
}
void removeWall(int rr, int cc, int d) {
  int nr = rr + DR[d], nc = cc + DC[d];
  if (!inside(nr, nc)) return;                   // outer walls always stay
  walls[rr][cc] &= ~(1 << d);
  walls[nr][nc] &= ~(1 << ((d + 2) % 4));
}
bool isGoal(int rr, int cc) {
  for (int i = 0; i < NGOALS; i++) if (GOAL_RC[i][0] == rr && GOAL_RC[i][1] == cc) return true;
  return false;
}

// ---------------- motors, sensors, sound ----------------
void motor(int a, int b, int v) {
  v = constrain(v, -255, 255);
  if (v >= 0) { analogWrite(a, v); analogWrite(b, 0); } else { analogWrite(a, 0); analogWrite(b, -v); }
}
void drive(int left, int right) { motor(M1A, M1B, left); motor(M2A, M2B, right); }
void stopMotors() { drive(0, 0); }
float readCm(int trig, int echo) {
  digitalWrite(trig, LOW); delayMicroseconds(2);
  digitalWrite(trig, HIGH); delayMicroseconds(10); digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, 25000UL);
  return us ? us / 58.0 : 400.0;                 // 400 = nothing in range
}
float median3(int trig, int echo) {
  float a = readCm(trig, echo), b = readCm(trig, echo), d = readCm(trig, echo);
  return max(min(a, b), min(max(a, b), d));
}
void beep(int ms) { tone(BUZZER, 2200, ms); delay(ms + 30); }

// ---------------- moves ----------------
bool forwardCell() {                             // one cell: centre between the walls, stop at a wall ahead
  if (median3(TRIG_F, ECHO_F) < FRONT_STOP_CM + 2) return false;   // blocked: did not move
  unsigned long t0 = millis(), lt = t0;
  float le = 0; bool first = true;
  while (millis() - t0 < (unsigned long)MS_PER_CELL) {
    float f = readCm(TRIG_F, ECHO_F);
    if (f < FRONT_STOP_CM) break;
    float l = HAS_L ? readCm(TRIG_L, ECHO_L) : 400, rr = HAS_R ? readCm(TRIG_R, ECHO_R) : 400, e = 0;
    float a45 = HAS_FL45 ? readCm(TRIG_FL45, ECHO_FL45) : 400, b45 = HAS_FR45 ? readCm(TRIG_FR45, ECHO_FR45) : 400;
    bool use22 = !(HAS_FL45 && HAS_FR45);                              // 22.5 degree pair only steers when there is no 45 degree pair
    float a22 = use22 && HAS_FL22 ? readCm(TRIG_FL22, ECHO_FL22) : 400, b22 = use22 && HAS_FR22 ? readCm(TRIG_FR22, ECHO_FR22) : 400;
    if (a45 < DIAG45_CM * 1.5 && b45 < DIAG45_CM * 1.5) e = (b45 - a45) * S45 / 2;        // 45 degree pair sees both walls: centre on it
    else if (a22 < DIAG22_CM * 1.5 && b22 < DIAG22_CM * 1.5) e = (b22 - a22) * S22 / 2;   // else the 22.5 degree pair
    else if (l < WALL_CM && rr < WALL_CM) e = (rr - l) / 2;          // + = closer to the left wall
    else if (l < WALL_CM) e = SIDE_CM - l;
    else if (rr < WALL_CM) e = rr - SIDE_CM;
    unsigned long now = millis();
    float de = (first || now == lt) ? 0 : constrain((e - le) * 1000.0 / (now - lt), -5, 5);
    le = e; lt = now; first = false;
    int s = (int)(KP * e + KD * de);
    drive(SPEED + TRIM + s, SPEED - TRIM - s);
  }
  stopMotors(); delay(60);
  float f = median3(TRIG_F, ECHO_F);
  if (f < WALL_CM) {                             // wall ahead: move to the right distance from it
    unsigned long t1 = millis();
    while (millis() - t1 < 900) {
      f = readCm(TRIG_F, ECHO_F);
      if (fabs(f - FRONT_STOP_CM) < 0.8) break;
      int v = f > FRONT_STOP_CM ? 80 : -80;
      drive(v, v);
    }
    stopMotors(); delay(40);
  }
  return true;
}
void turnRight(int quarters) { drive(TURN_SPEED, -TURN_SPEED); delay(MS_PER_90 * quarters); stopMotors(); delay(80); }
void turnLeft() { drive(-TURN_SPEED, TURN_SPEED); delay(MS_PER_90); stopMotors(); delay(80); }
void turnTo(int d) {
  int diff = (d - h + 4) % 4;
  if (diff == 1) turnRight(1); else if (diff == 2) turnRight(2); else if (diff == 3) turnLeft();
  h = d;
}

// ---------------- map ----------------
void outerWalls() {
  memset(walls, 0, sizeof(walls)); memset(seen, 0, sizeof(seen));
  for (int i = 0; i < COLS; i++) { addWall(0, i, 0); addWall(ROWS - 1, i, 2); }
  for (int i = 0; i < ROWS; i++) { addWall(i, 0, 3); addWall(i, COLS - 1, 1); }
}
void loadAppMap() {
  for (int rr = 0; rr < ROWS; rr++)
    for (int cc = 0; cc < COLS; cc++) {
      char ch = APP_MAP[rr][cc];
      walls[rr][cc] = (ch >= 'a') ? ch - 'a' + 10 : ch - '0';
      seen[rr][cc] = true;
    }
}
void flood(bool toStart, bool knownOnly) {
  static int q[ROWS * COLS];
  int head = 0, tail = 0;
  for (int rr = 0; rr < ROWS; rr++) for (int cc = 0; cc < COLS; cc++) dist[rr][cc] = 9999;
  if (toStart) { dist[START_R][START_C] = 0; q[tail++] = START_R * COLS + START_C; }
  else for (int i = 0; i < NGOALS; i++) { dist[GOAL_RC[i][0]][GOAL_RC[i][1]] = 0; q[tail++] = GOAL_RC[i][0] * COLS + GOAL_RC[i][1]; }
  while (head < tail) {
    int k = q[head++], rr = k / COLS, cc = k % COLS;
    for (int d = 0; d < 4; d++) {
      if (walls[rr][cc] & (1 << d)) continue;
      int nr = rr + DR[d], nc = cc + DC[d];
      if (!inside(nr, nc) || (knownOnly && !seen[nr][nc])) continue;
      if (dist[nr][nc] > dist[rr][cc] + 1) { dist[nr][nc] = dist[rr][cc] + 1; q[tail++] = nr * COLS + nc; }
    }
  }
}
int bestDir() {                                  // straight, right, left, back: first one going downhill
  const int order[4] = {0, 1, 3, 2};
  int best = -1, bd = 9999;
  for (int k = 0; k < 4; k++) {
    int d = (h + order[k]) % 4;
    if (walls[r][c] & (1 << d)) continue;
    int nr = r + DR[d], nc = c + DC[d];
    if (inside(nr, nc) && dist[nr][nc] < bd) { bd = dist[nr][nc]; best = d; }
  }
  return best;
}
float look(int quarters) {                       // no side sensor: turn, read the front sensor, turn back
  if (quarters == 1) turnRight(1); else turnLeft();
  float d = median3(TRIG_F, ECHO_F);
  if (quarters == 1) turnLeft(); else turnRight(1);
  return d;
}
void sense() {                                   // read front, left and right in the cell centre
  float F = median3(TRIG_F, ECHO_F);
  float L = HAS_L ? median3(TRIG_L, ECHO_L) : look(3);
  float R = HAS_R ? median3(TRIG_R, ECHO_R) : look(1);
  int dl = (h + 3) % 4, dr = (h + 1) % 4;
  if (L < WALL_CM) addWall(r, c, dl); else if (L > WALL_CM + 4) removeWall(r, c, dl);
  if (F < WALL_CM) addWall(r, c, h);  else if (F > WALL_CM + 4) removeWall(r, c, h);
  if (R < WALL_CM) addWall(r, c, dr); else if (R > WALL_CM + 4) removeWall(r, c, dr);
  seen[r][c] = true;
}
void explore(bool toStart) {                     // map while driving; never gives up
  int steps = 0;
  while (true) {
    sense();
    if (toStart ? (r == START_R && c == START_C) : isGoal(r, c)) return;
    flood(toStart, false);
    int d = dist[r][c] < 9999 ? bestDir() : -1;
    if (d < 0) { outerWalls(); sense(); flood(toStart, false); d = bestDir(); if (d < 0) d = (h + 2) % 4; }
    turnTo(d);
    if (forwardCell()) { r += DR[h]; c += DC[h]; } else addWall(r, c, h);
    if (++steps > ROWS * COLS * 6) { outerWalls(); steps = 0; }
  }
}
void speedRun() {
  flood(false, true);
  if (dist[r][c] >= 9999) flood(false, false);
  int guard = 0;
  while (!isGoal(r, c) && guard++ < ROWS * COLS * 2) {
    int d = bestDir();
    if (d < 0) break;
    turnTo(d);
    if (forwardCell()) { r += DR[h]; c += DC[h]; } else { addWall(r, c, h); flood(false, false); }
  }
}
void saveMap() {
  EEPROM.write(0, 'M'); EEPROM.write(1, 'R'); EEPROM.write(2, ROWS); EEPROM.write(3, COLS);
  for (int rr = 0; rr < ROWS; rr++) for (int cc = 0; cc < COLS; cc++) EEPROM.write(4 + rr * COLS + cc, walls[rr][cc] | (seen[rr][cc] ? 16 : 0));
  EEPROM.commit();
}
bool loadMap() {
  if (EEPROM.read(0) != 'M' || EEPROM.read(1) != 'R' || EEPROM.read(2) != ROWS || EEPROM.read(3) != COLS) return false;
  for (int rr = 0; rr < ROWS; rr++) for (int cc = 0; cc < COLS; cc++) {
    uint8_t v = EEPROM.read(4 + rr * COLS + cc); walls[rr][cc] = v & 15; seen[rr][cc] = v & 16;
  }
  return true;
}

void setup() {
  Serial.begin(115200);
  int outs[] = {M1A, M1B, M2A, M2B, TRIG_F, BUZZER};
  for (int p : outs) pinMode(p, OUTPUT);
  pinMode(ECHO_F, INPUT);
  if (HAS_L) { pinMode(TRIG_L, OUTPUT); pinMode(ECHO_L, INPUT); }
  if (HAS_R) { pinMode(TRIG_R, OUTPUT); pinMode(ECHO_R, INPUT); }
  if (HAS_FL22) { pinMode(TRIG_FL22, OUTPUT); pinMode(ECHO_FL22, INPUT); }
  if (HAS_FR22) { pinMode(TRIG_FR22, OUTPUT); pinMode(ECHO_FR22, INPUT); }
  if (HAS_FL45) { pinMode(TRIG_FL45, OUTPUT); pinMode(ECHO_FL45, INPUT); }
  if (HAS_FR45) { pinMode(TRIG_FR45, OUTPUT); pinMode(ECHO_FR45, INPUT); }
  pinMode(BTN, INPUT_PULLUP);
#ifdef ARDUINO_ARCH_RP2040
  analogWriteFreq(20000);                        // quiet motors
#endif
  EEPROM.begin(512);
  stopMotors(); beep(80);
  while (digitalRead(BTN) == HIGH) delay(5);     // press GP20 to start
  delay(600);
  if (TEST_MODE == 1) { drive(SPEED + TRIM, SPEED - TRIM); delay(MS_PER_CELL); stopMotors(); return; }
  if (TEST_MODE == 2) { turnRight(1); return; }
  if (TEST_MODE == 3) return;
  outerWalls();
  if (RUN_MODE == 0) {                           // drive the path from the picture
    loadAppMap();
    for (int i = 0; APP_PATH[i]; i++) {
      const char* dirs = "NESW";
      int d = (int)(strchr(dirs, APP_PATH[i]) - dirs);
      turnTo(d);
      if (!forwardCell()) { beep(300); explore(false); break; }   // unexpected wall: search from here
      r += DR[h]; c += DC[h];
    }
  } else {                                       // search, return, speed run (map kept for the next run)
    if (!loadMap()) {
      explore(false); saveMap(); beep(150);
      explore(true); turnTo(START_H); saveMap(); delay(1500);
    }
    speedRun();
  }
  stopMotors(); beep(120); beep(120); beep(400);
}

void loop() {
  if (TEST_MODE == 3) {
    Serial.print("F "); Serial.print(median3(TRIG_F, ECHO_F));
    if (HAS_L) { Serial.print("  L "); Serial.print(median3(TRIG_L, ECHO_L)); }
    if (HAS_R) { Serial.print("  R "); Serial.print(median3(TRIG_R, ECHO_R)); }
    if (HAS_FL22) { Serial.print("  FL22 "); Serial.print(median3(TRIG_FL22, ECHO_FL22)); }
    if (HAS_FR22) { Serial.print("  FR22 "); Serial.print(median3(TRIG_FR22, ECHO_FR22)); }
    if (HAS_FL45) { Serial.print("  FL45 "); Serial.print(median3(TRIG_FL45, ECHO_FL45)); }
    if (HAS_FR45) { Serial.print("  FR45 "); Serial.print(median3(TRIG_FR45, ECHO_FR45)); }
    Serial.println(); delay(200);
  }
}
