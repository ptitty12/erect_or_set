// SPDX-License-Identifier: CERN-OHL-S-2.0
// Watch winder: two 28BYJ-48 (5 V) motors through ULN2003 boards from an ESP32 dev board.
// Not yet run on a real board.
//
// WIRES   Left board  IN1..IN4 -> GPIO 25, 26, 27, 33
//         Right board IN1..IN4 -> GPIO 16, 17, 18, 19
//         Both boards + -> 5V (VIN), - -> GND, shared with the ESP32
//
// Turns a day = 2 x TURNS x 48 when ONE_WAY is 0.   7 -> 672   8 -> 768   9 -> 864
// With ONE_WAY at 1 or -1 all turns go one way, same total.

const int TURNS = 8;                       // each way, every half hour
const int ONE_WAY[2] = {0, 0};             // left, right head: 0 both ways, 1 or -1 one way only
const uint32_t CYCLE_MS = 30UL * 60UL * 1000UL;
const uint32_t STEP_US = 1800;             // about 8 turns a minute. Raise it if a motor stalls
const long HALF_STEPS = 4076;              // one turn: 64 x 63.684

const int COIL[2][4] = {{25, 26, 27, 33}, {16, 17, 18, 19}};
const uint8_t PHASE[8] = {1, 3, 2, 6, 4, 12, 8, 9};
uint8_t phase[2] = {0, 0};

void coils(int m, uint8_t bits) { for (int i = 0; i < 4; i++) digitalWrite(COIL[m][i], (bits >> i) & 1); }

void turn(int m, int dir, int turns) {
  for (long n = 0; n < HALF_STEPS * turns; n++) {
    phase[m] = (phase[m] + (dir > 0 ? 1 : 7)) & 7;
    coils(m, PHASE[phase[m]]);
    // start gently: the first 200 half steps run slower
    delayMicroseconds(STEP_US + (n < 200 ? (200 - n) * 10 : 0));
    if ((n & 255) == 0) yield();
  }
  coils(m, 0);                             // rest with the motor off and cool
}

void setup() {
  for (int m = 0; m < 2; m++) for (int i = 0; i < 4; i++) { pinMode(COIL[m][i], OUTPUT); digitalWrite(COIL[m][i], LOW); }
}

void loop() {
  uint32_t start = millis();
  for (int m = 0; m < 2; m++) {
    int d = ONE_WAY[m];
    turn(m, d ? d : 1, TURNS);
    delay(2000);
    turn(m, d ? d : -1, TURNS);
    delay(2000);
  }
  while (millis() - start < CYCLE_MS) delay(100);
}
