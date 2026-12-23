/*
  Bottle Input Controller (ESP32)
  IR sensor + HX711 load cell -> verify bottle -> compute points -> POST to Raspberry Pi.

  Libraries (Library Manager): "HX711" by bogde, "ESP32Servo" by Kevin Harrington.
*/
#include <WiFi.h>
#include <HTTPClient.h>
#include <HX711.h>
#include <ESP32Servo.h>

// ---------- CONFIG ----------
const char* WIFI_SSID   = "YOUR_WIFI";
const char* WIFI_PASS   = "YOUR_PASSWORD";
const char* SERVER      = "http://192.168.1.50:8000";   // Raspberry Pi IP + Django port
const char* DEVICE_TOKEN = "change-me-esp32-token";     // same as DEVICE_TOKEN on the Pi

// Pins
const int IR_PIN      = 34;  // IR obstacle sensor OUT (LOW = bottle detected on most modules)
const int HX_DT       = 16;
const int HX_SCK      = 17;
const int GATE_SERVO  = 18;  // tips the weighing tray into the bin
const int BUZZER      = 19;
const int LED_OK      = 21;
const int LED_BAD     = 22;

// Load cell calibration: place a known weight, adjust until the serial monitor matches.
const float CAL_FACTOR = 420.0;
// Bottle rules (grams)
const float MIN_G = 8.0, MAX_G = 60.0;
const float STABLE_TOL_G = 2.0;
// Points by weight: 1 for small, 2 for medium, 3 for large bottles
int pointsFor(float g) { return g < 25 ? 1 : (g < 45 ? 2 : 3); }

HX711 scale;
Servo gate;

// ---------- helpers ----------
void beep(int ms) { digitalWrite(BUZZER, HIGH); delay(ms); digitalWrite(BUZZER, LOW); }

void connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
}

bool postJson(const char* path, const String& body) {
  connectWifi();
  if (WiFi.status() != WL_CONNECTED) return false;
  HTTPClient http;
  http.begin(String(SERVER) + path);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  int code = http.POST(body);
  http.end();
  return code == 200;
}

bool report(bool accepted, float g, int pts, const char* reason) {
  String b = String("{\"accepted\":") + (accepted ? "true" : "false") +
             ",\"weight_g\":" + String(g, 1) + ",\"points\":" + pts +
             ",\"reason\":\"" + reason + "\"}";
  for (int i = 0; i < 3; i++) { if (postJson("/api/deposit/", b)) return true; delay(500); }
  return false;
}

void dumpIntoBin() { gate.write(120); delay(700); gate.write(40); delay(500); }  // tune angles to your tray

void waitUntilClear() {
  // tray must be empty (IR clear and weight ~0) before the next bottle
  while (digitalRead(IR_PIN) == LOW || scale.get_units(3) > 3.0) delay(200);
  scale.tare();
}

// ---------- main ----------
void setup() {
  Serial.begin(115200);
  pinMode(IR_PIN, INPUT);
  pinMode(BUZZER, OUTPUT); pinMode(LED_OK, OUTPUT); pinMode(LED_BAD, OUTPUT);
  analogReadResolution(12);
  gate.attach(GATE_SERVO); gate.write(40);
  scale.begin(HX_DT, HX_SCK); scale.set_scale(CAL_FACTOR); scale.tare();
  connectWifi();
}

void loop() {
  if (digitalRead(IR_PIN) != LOW) { delay(50); return; }   // nothing on the tray

  delay(600);                                              // let the bottle settle
  if (digitalRead(IR_PIN) != LOW) return;                  // hand wave, not a bottle

  float w1 = scale.get_units(8);
  delay(300);
  float w2 = scale.get_units(8);
  float w = (w1 + w2) / 2.0;
  Serial.printf("weight %.1f g\n", w);

  const char* reason = nullptr;
  if (fabs(w1 - w2) > STABLE_TOL_G) reason = "unstable_weight";
  else if (w < MIN_G)               reason = "too_light";
  else if (w > MAX_G)               reason = "too_heavy";

  if (reason) {
    digitalWrite(LED_BAD, HIGH); beep(600);
    report(false, w, 0, reason);
    digitalWrite(LED_BAD, LOW);
    waitUntilClear();                                       // user takes the item back
    return;
  }

  int pts = pointsFor(w);
  if (report(true, w, pts, "")) {                           // only tip if the Pi recorded it
    digitalWrite(LED_OK, HIGH); beep(120);
    dumpIntoBin();
    digitalWrite(LED_OK, LOW);
  } else {
    digitalWrite(LED_BAD, HIGH); beep(1200);                // Pi unreachable: don't take the bottle
    digitalWrite(LED_BAD, LOW);
  }
  waitUntilClear();
}
