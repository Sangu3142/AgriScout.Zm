// AgriScout.Zm soil + pump (v3, capacitive v2.0 sensor)
// The Uno decides on its own; the Pi only displays the SOIL lines.
// Capacitive sensor: a HIGHER number means DRIER. Air reads the highest of all.
// The thresholds below were calibrated for a capacitive soil sensor v2.0 (HW-390).
// Any other sensor must be re-calibrated with arduino/soil_calibrate/soil_calibrate.ino first.

const uint8_t SOIL_PIN   = A0;
const uint8_t RELAY_PIN  = 7;
const uint8_t SENSOR_PWR = 8;                // D8 set HIGH (harmless if nothing is connected)
const bool RELAY_ACTIVE_HIGH = false;        // this relay switches ON with LOW

// ---------- STEP 1: CALIBRATE FIRST ----------
// true  = only print readings, the pump can NEVER run.
// false = normal watering. Change to false only after filling in Step 2.
const bool CALIBRATE = false;

// ---------- STEP 2: fill these in from your calibration readings ----------
const int FAULT_BELOW    = 100;  // below this = wiring fault (A0 loose / shorted)
const int WET_BELOW      = 370;  // at/below this = wet enough: stop a burst early
const int DRY_ABOVE      = 390;  // above this = dry: time to water
const int NO_PROBE_ABOVE = 490;  // at/above this = probe in air: never pump
// Between WET_BELOW and DRY_ABOVE is the "moist" band: do nothing.

// ---------- Timing ----------
const unsigned long START_MS       = 5000;   // wait after power-up before the first burst
const unsigned long DRY_CONFIRM_MS = 10000;  // soil must read dry, unbroken, this long before a burst
const unsigned long PUMP_MS        = 8000;   // longest a single burst may run (8 s)
const unsigned long SOAK_MS        = 30000;  // wait after a burst so water soaks down to the probe
const int MAX_BURSTS               = 4;      // safety: lock out after 4 bursts that didn't wet the soil
const unsigned long REPORT_MS      = 1000;   // check the soil every 1 s
const uint8_t SAMPLES              = 10;     // readings averaged per check

bool pumpOn = false, lockedOut = false, pumpedYet = false, dryTiming = false;
int burstsInRow = 0;
unsigned long pumpStart = 0, lastPumpEnd = 0, lastReport = 0, dryStart = 0;

void relay(bool on) { digitalWrite(RELAY_PIN, (on == RELAY_ACTIVE_HIGH) ? HIGH : LOW); }

void pumpStop(const __FlashStringHelper *why) {
  relay(false);
  pumpOn = false;
  lastPumpEnd = millis();
  dryTiming = false;                         // need a fresh dry confirmation before the next burst
  Serial.println(F("PUMP OFF"));
  Serial.print(F("REASON ")); Serial.println(why);
}

int readSoil() {                             // average SAMPLES readings to smooth the wobble
  int sum = 0;
  for (uint8_t i = 0; i < SAMPLES; i++) { sum += analogRead(SOIL_PIN); delay(2); }
  return sum / SAMPLES;
}

void setup() {
  relay(false); pinMode(RELAY_PIN, OUTPUT); relay(false);   // relay OFF before anything else
  pinMode(SENSOR_PWR, OUTPUT); digitalWrite(SENSOR_PWR, HIGH);
  Serial.begin(9600);
  Serial.println(F("READY"));                // if you see READY again later, the Uno has RESET
  if (CALIBRATE) Serial.println(F("CALIBRATE MODE: pump disabled"));
}

void loop() {
  unsigned long now = millis();

  // 1. Time limit on every burst (always enforced)
  if (pumpOn && now - pumpStart >= PUMP_MS) pumpStop(F("TIME"));

  // 2. Once a second: read, report, decide
  if (now - lastReport < REPORT_MS) return;
  lastReport = now;
  int soil = readSoil();
  Serial.print(F("SOIL ")); Serial.println(soil);
  if (CALIBRATE) return;                     // calibration: report only, never pump

  // 3. While pumping: only decide whether to stop early
  if (pumpOn) {
    if (soil < FAULT_BELOW)            pumpStop(F("FAULT"));
    else if (soil <= WET_BELOW)        pumpStop(F("WET"));
    else if (soil >= NO_PROBE_ABOVE)   pumpStop(F("NO PROBE"));
    return;
  }

  // 4. Not pumping: classify the reading
  if (soil < FAULT_BELOW) { Serial.println(F("SENSOR FAULT")); dryTiming = false; return; }
  if (soil >= NO_PROBE_ABOVE) { dryTiming = false; return; }                 // probe in air
  if (soil <= DRY_ABOVE) { burstsInRow = 0; lockedOut = false; dryTiming = false; return; }  // moist or wet

  // 5. Soil is dry
  if (!dryTiming) { dryTiming = true; dryStart = now; }
  bool waitedEnough = pumpedYet ? (now - lastPumpEnd >= SOAK_MS) : (now >= START_MS);
  if (lockedOut || !waitedEnough || now - dryStart < DRY_CONFIRM_MS) return;

  if (burstsInRow >= MAX_BURSTS) { lockedOut = true; Serial.println(F("PUMP LOCKOUT")); return; }
  relay(true); pumpOn = true; pumpStart = now;
  burstsInRow++; pumpedYet = true;
  Serial.println(F("PUMP ON"));
}