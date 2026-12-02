// Linea Viper X16 - timed moves, no sensors.
// Needs the LINEAVIPER_X16 library (install the ZIP via Sketch > Include Library > Add .ZIP Library).
// Press OK to start. Edit SPEED and the times (ms) in Program() below.
#include <LINEAVIPER_X16.h>

int SPEED = 150;      // 0 - 255
int TURN  = 120;      // spin speed for left / right

void forward(int ms)  { Motor( SPEED,  SPEED); delay(ms); Stop(); delay(150); }
void backward(int ms) { Motor(-SPEED, -SPEED); delay(ms); Stop(); delay(150); }
void left(int ms)     { Motor(-TURN,   TURN);  delay(ms); Stop(); delay(150); }   // spin left in place
void right(int ms)    { Motor( TURN,  -TURN);  delay(ms); Stop(); delay(150); }   // spin right in place

void Program() {
  forward(1000);      // forward 1 s
  backward(1000);     // backward 1 s
  left(400);          // turn left  (about 90 deg - adjust the time)
  right(400);         // turn right (about 90 deg - adjust the time)
}

void setup() {
  robotSetup();       // board init (motors, buzzer, LED, OK button)
  waitForOK();        // wait for the OK button
  delay(500);
  Program();
  Stop();
}

void loop() {
  Stop();             // press RESET then OK to run again
}
