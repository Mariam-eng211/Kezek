// Kezek ground board: ESP32 DevKit (ESP32-WROOM-32), plugged into the laptop by USB.
//
// What it does
//   * Listens for heartbeats from the drone board over ESP-NOW (2.4 GHz, no Wi-Fi router needed)
//     and prints each one to USB serial as one JSON line for the Kezek app.
//   * BOOT button (GPIO 0) toggles the "ground link": the app sees {"t":"link","up":0}
//     and switches the simulation to ground-link-lost at that moment.
//   * Forwards LED commands from the app to the drone board ({"t":"cmd","id":2,"op":"verify"}),
//     including v3's "proven" (three blinks: Drone 2's proof flight showed a fix worked).
//   * Built-in LED (GPIO 2): on = ground link up, off = link cut.
//
// Arduino IDE: Boards Manager -> "esp32 by Espressif" (2.x or 3.x both work).
// Board: "ESP32 Dev Module". Serial Monitor: 115200 baud. Close the Serial Monitor
// before starting the app, or the app cannot open the port.

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

const int BOOT_PIN = 0;
const int LED_PIN = 2;
const uint8_t CHANNEL = 1;                      // both boards must use the same channel
const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// Packet shared with the drone board (same struct in kezek_drone.ino)
struct __attribute__((packed)) Packet {
  uint8_t magic;   // 'K'
  uint8_t type;    // 1 = heartbeat (drone -> ground), 2 = command (ground -> drone)
  uint8_t id;      // drone id (2 in the demo)
  uint8_t op;      // command: 1 = verify (LED on), 0 = fly (LED off), 2 = fix proven (3 blinks)
  uint32_t seq;    // heartbeat counter
};

// Heartbeats arrive in the radio task; keep a small queue and print them from loop()
struct Rx { uint8_t id; uint32_t seq; int rssi; };
volatile Rx rxq[16];
volatile uint8_t rxHead = 0, rxTail = 0;

bool linkUp = true;
bool lastButton = HIGH;
unsigned long lastPress = 0;
String line;

void queueHeartbeat(const uint8_t *data, int len, int rssi) {
  if (len != sizeof(Packet)) return;
  Packet p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != 'K' || p.type != 1) return;
  uint8_t next = (rxHead + 1) % 16;
  if (next == rxTail) return;                   // queue full: drop
  rxq[rxHead].id = p.id;
  rxq[rxHead].seq = p.seq;
  rxq[rxHead].rssi = rssi;
  rxHead = next;
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  int rssi = (info && info->rx_ctrl) ? info->rx_ctrl->rssi : 0;
  queueHeartbeat(data, len, rssi);
}
#else
void onRecv(const uint8_t *mac, const uint8_t *data, int len) {
  queueHeartbeat(data, len, 0);
}
#endif

void sendCommand(uint8_t id, uint8_t op) {
  Packet p = {'K', 2, id, op, 0};
  esp_now_send(BCAST, (uint8_t *)&p, sizeof(p));
}

void handleLine(const String &s) {
  // Tiny parser for {"t":"cmd","id":2,"op":"verify"} / "fly" / "proven". No JSON library needed.
  if (s.indexOf("\"t\":\"cmd\"") < 0) return;
  int i = s.indexOf("\"id\":");
  uint8_t id = (i >= 0) ? (uint8_t)s.substring(i + 5).toInt() : 2;
  if (s.indexOf("\"op\":\"verify\"") >= 0) sendCommand(id, 1);
  else if (s.indexOf("\"op\":\"fly\"") >= 0) sendCommand(id, 0);
  else if (s.indexOf("\"op\":\"proven\"") >= 0) sendCommand(id, 2);
}

void setup() {
  Serial.begin(115200);
  pinMode(BOOT_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, HIGH);

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) {
    Serial.println("{\"t\":\"error\",\"msg\":\"esp_now_init failed\"}");
    return;
  }
  esp_now_register_recv_cb(onRecv);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BCAST, 6);
  peer.channel = CHANNEL;
  peer.encrypt = false;
  peer.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&peer);

  Serial.println("{\"t\":\"hello\",\"role\":\"ground\",\"fw\":\"1.0\"}");
}

void loop() {
  // 1. Print queued heartbeats as JSON lines
  while (rxTail != rxHead) {
    Rx r;
    r.id = rxq[rxTail].id; r.seq = rxq[rxTail].seq; r.rssi = rxq[rxTail].rssi;
    rxTail = (rxTail + 1) % 16;
    Serial.printf("{\"t\":\"hb\",\"id\":%u,\"seq\":%lu,\"rssi\":%d}\n",
                  r.id, (unsigned long)r.seq, r.rssi);
  }

  // 2. BOOT button: toggle the ground link (debounced)
  bool b = digitalRead(BOOT_PIN);
  if (b == LOW && lastButton == HIGH && millis() - lastPress > 300) {
    lastPress = millis();
    linkUp = !linkUp;
    digitalWrite(LED_PIN, linkUp ? HIGH : LOW);
    Serial.printf("{\"t\":\"link\",\"up\":%d}\n", linkUp ? 1 : 0);
  }
  lastButton = b;

  // 3. Commands from the app
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') { handleLine(line); line = ""; }
    else if (line.length() < 200) line += c;
  }
}
