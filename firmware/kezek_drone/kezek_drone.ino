// Kezek drone board: ESP32-E (e.g. ESP32-WROOM-32E DevKitC or FireBeetle 2 ESP32-E),
// powered by a USB power bank. It stands in for the radio on simulated Drone 2.
//
// What it does
//   * Sends a heartbeat 5 times a second over ESP-NOW broadcast.
//     Unplug the power bank -> heartbeats stop -> the app declares Drone 2 lost.
//   * Listens for commands from the ground board:
//     op 1 = Drone 2 is verifying a cell (LED on), op 0 = flying (LED off),
//     op 2 = Drone 2's proof flight showed a fix worked (v3): three quick blinks, then back.
//
// This is NOT flight hardware. A real Kezek drone would carry a flight controller
// (e.g. Pixhawk running ArduPilot) plus a companion computer; see docs/HARDWARE.md.
//
// Arduino IDE board: "ESP32 Dev Module" works for most ESP32-E boards
// (for the DFRobot FireBeetle 2 you can also pick "FireBeetle 2 ESP32-E").

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

const uint8_t DRONE_ID = 2;
const int LED_PIN = 2;                          // built-in LED on most ESP32-E boards
const uint8_t CHANNEL = 1;                      // must match the ground board
const unsigned long HEARTBEAT_MS = 200;         // config.yaml: hardware.heartbeat_ms
const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

struct __attribute__((packed)) Packet {
  uint8_t magic;   // 'K'
  uint8_t type;    // 1 = heartbeat, 2 = command
  uint8_t id;
  uint8_t op;      // 1 = verify, 0 = fly, 2 = fix proven
  uint32_t seq;
};

volatile int ledState = LOW;
volatile unsigned long blinkStart = 0;          // when the "fix proven" blinks started
volatile bool blinking = false;
const unsigned long BLINK_MS = 150;             // 3 blinks = 6 x 150 ms
uint32_t seq = 0;
unsigned long lastBeat = 0;

void handlePacket(const uint8_t *data, int len) {
  if (len != sizeof(Packet)) return;
  Packet p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != 'K' || p.type != 2 || p.id != DRONE_ID) return;
  if (p.op == 2) {                 // fix proven: blink, then return to the last state
    blinkStart = millis();
    blinking = true;
    return;
  }
  ledState = p.op ? HIGH : LOW;
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) { handlePacket(data, len); }
#else
void onRecv(const uint8_t *mac, const uint8_t *data, int len) { handlePacket(data, len); }
#endif

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) {
    Serial.println("esp_now_init failed");
    return;
  }
  esp_now_register_recv_cb(onRecv);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BCAST, 6);
  peer.channel = CHANNEL;
  peer.encrypt = false;
  peer.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&peer);
  Serial.printf("Kezek drone board %u ready\n", DRONE_ID);
}

void loop() {
  if (millis() - lastBeat >= HEARTBEAT_MS) {
    lastBeat = millis();
    Packet p = {'K', 1, DRONE_ID, 0, seq++};
    esp_now_send(BCAST, (uint8_t *)&p, sizeof(p));
  }
  if (blinking) {
    unsigned long dt = millis() - blinkStart;
    if (dt >= 6 * BLINK_MS) {
      blinking = false;
    } else {
      digitalWrite(LED_PIN, ((dt / BLINK_MS) % 2 == 0) ? HIGH : LOW);
      return;
    }
  }
  digitalWrite(LED_PIN, ledState);
}
