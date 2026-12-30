// SPDX-License-Identifier: CERN-OHL-S-2.0
// Gear clock: turns a 28BYJ-48 (5 V) through its ULN2003 board from an ESP32 dev board.
// Not yet run on a real board.
//
// WIRES   ULN2003 IN1 -> GPIO 25   IN2 -> GPIO 26   IN3 -> GPIO 27   IN4 -> GPIO 33
//         ULN2003 +   -> 5V (VIN)  ULN2003 - -> GND (shared with the ESP32)
//         Forward button: the BOOT button on the board (GPIO 0). Do not hold it while power comes on.
//         Back button, optional: GPIO 32 to GND.
//
// SET THE TIME   Hold forward (or back) until the cuckoos point at the right time. An hour takes about
//         20 seconds. Finish going forward, to take up the slack in the gears. Timing restarts on release.
// POWER CUT      The wheels stop. When power returns they carry on from there, so the clock is slow by the
//         length of the cut. Hold forward to catch up. Nothing is saved, and there is no Wi-Fi.
//
// CALIBRATE      First find the gear ratio. Most of these motors are 25792/405 = 63.68395 to 1. Some are
//         really 64 to 1: use 64 and 1. The wrong one shows as about 7 minutes a day.
//         Then trim the board's crystal: after some days, TRIM_PPM = seconds slow / days * 11.574
//         (use a minus number if it runs fast), added to any trim already set.

const uint64_t GEAR_NUM = 25792, GEAR_DEN = 405;   // motor gear ratio, as a fraction
const int64_t  TRIM_PPM = 0;                       // plus runs faster, minus slower
const bool     REVERSE  = false;                   // true if the minute wheel turns anticlockwise
const int      COIL[4]  = {25, 26, 27, 33};        // IN1..IN4
const int      FORWARD_BTN = 0, BACK_BTN = 32;
const uint32_t FAST_US = 1667;                     // gap between half steps while setting
const uint32_t HOLD_US = 40000;                    // then coils go off, so the motor stays cool

// Half steps an hour = 64 a rotor turn x gear ratio x 3 motor turns an hour (20 teeth driving 60).
// To keep whole numbers, each microsecond adds RATE to a sum, and a half step costs COST.
// What is left over stays in the sum, so rounding never builds up.
const uint64_t RATE = 64ULL * 3 * GEAR_NUM * (uint64_t)(1000000 + TRIM_PPM);
const uint64_t COST = 3600000000ULL * GEAR_DEN * 1000000ULL;

const uint8_t PHASE[8] = {1, 3, 2, 6, 4, 12, 8, 9};  // half-step pattern, bit 0 = IN1
uint8_t  phase = 0;
uint64_t sum = 0;
uint32_t last, stepped;

void coils(uint8_t bits) { for (int i = 0; i < 4; i++) digitalWrite(COIL[i], (bits >> i) & 1); }

void halfStep(bool forward) {
  phase = (phase + (forward != REVERSE ? 1 : 7)) & 7;
  coils(PHASE[phase]);
  stepped = micros();
}

void setup() {
  for (int p : COIL) pinMode(p, OUTPUT);
  pinMode(FORWARD_BTN, INPUT_PULLUP);
  pinMode(BACK_BTN, INPUT_PULLUP);
  coils(PHASE[phase]);
  last = stepped = micros();
}

void loop() {
  bool f = !digitalRead(FORWARD_BTN), b = !digitalRead(BACK_BTN);
  if (f != b) {                        // setting: run fast, and start timing afresh
    if (micros() - stepped >= FAST_US) halfStep(f);
    sum = 0;
    last = micros();
    return;
  }
  uint32_t now = micros();             // the 32-bit count wraps every 71 minutes; the subtraction allows for it
  sum += (uint64_t)(now - last) * RATE;
  last = now;
  if (sum >= COST && now - stepped >= FAST_US) { sum -= COST; halfStep(true); }
  else if (now - stepped >= HOLD_US) coils(0);
}
