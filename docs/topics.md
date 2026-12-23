# MQTT Topics & Payload Specification

- Student ID: `D1546631`
- Broker: `mqtt.clearsky.idv.tw:1883`

## Topics

| Direction | Topic | QoS | Retain | Payload Format | Description |
| :--- | :--- | :---: | :---: | :--- | :--- |
| ESP32 -> Broker / Node-RED / CLI | `D1546631/aita/esp32/door` | 0 | No | JSON | 每秒回報距離、門禁警報與靜音狀態 |
| Node-RED / CLI -> Broker / ESP32 | `D1546631/aita/esp32/cmd` | 0 | No | Plain text | 下發靜音控制指令（`mute` / `unmute`） |

## Telemetry Payload Example

```json
{
  "dis": 64.2,
  "door_alert": true,
  "muted": false
}