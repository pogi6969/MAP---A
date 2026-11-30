// Fastest Linea Viper X16 sketch for the hairpin track (hairpin_track.jpg)
// Tuned in MR.D SIMULATOR LEGSCI: lap 16.3 s in the sim (track about 13.6 m with a 20 mm line).
// SAFER: if it flies off in the hairpins on the real mat, use SPEED 230, KD 1.0, setTurnSpeedRight(200, -120, 50) (18.3 s, more margin).
#include <LINEAVIPER_X16.h>

const int SPEED = 245;      // PWM on straights
const float KP = 0.10;      // steering
const float KD = 0.60;      // damping

void setup() {
    robotSetup();
    waitForOK();

    // Put YOUR robot's numbers here: run printSensorValues(), or use the Calibrate tab in the sim
    setCalibrationValues(
        123, 55, 54, 54, 55, 51, 52, 55, 54, 51, 52, 54, 76, 56, 63, 66,  // Min
        894, 863, 865, 849, 843, 827, 835, 841, 822, 802, 814, 809, 1006, 814, 841, 832 // Max
    );

    // Line lost in a hairpin: spin hard back toward it (inner wheel reverses)
    setTurnSpeedLeft(-120, 255, 50);
    setTurnSpeedRight(255, -120, 50);

    trackLineColor(0);      // black line on white
}

void loop() {
    pidControl(SPEED, KP, KD);
}
