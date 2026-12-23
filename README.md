# AI 門禁監控系統（ESP32 + MQTT + Node-RED + Python CLI）

一句話說明：使用 ESP32 搭配 HC-SR04 超音波感測器與蜂鳴器偵測門口靠近事件，透過 MQTT 上傳至 Node-RED 與 Python CLI 監控並記錄。

- 學生：楊竣宇（D1546631）
- 班級：人工智慧一

## 1. 專題名稱與一句話說明
以低成本感測與即時訊息推送解決宿舍/房間門口進出缺乏紀錄與提醒的問題，並支援 CLI 匯出與遠端靜音控制規劃。

## 2. 解決的情境（使用者故事）
身為宿舍住宿生，我希望門口有人靠近或未關妥時能即時收到提醒並留下紀錄，因為單靠肉眼或事後回想容易漏掉進出時段。

## 3. 硬體清單（BOM）與接線表

| 元件 | 腳位 / 介面 | ESP32 GPIO | 電壓 | 備註 |
| :--- | :--- | :---: | :---: | :--- |
| ESP32 開發板 | 主控 | - | 3.3V / USB | 執行 MicroPython |
| HC-SR04 超音波 | TRIG | GPIO 19 | 5V / 邏輯注意 | 距離量測 |
| HC-SR04 超音波 | ECHO | GPIO 18 | 3.3V 分壓/依模組 | 回波計時 |
| 主動/被動蜂鳴器 | 信號腳 | GPIO 25 | 3.3V | 門禁警示音效 |

## 4. 系統架構圖與裝置爆炸圖
- 系統架構圖：`docs/architecture.png`
- 裝置爆炸圖：`docs/exploded_view.png`

![系統架構圖](docs/architecture.png)

## 5. MQTT Topic 規劃表
完整規格見 `docs/topics.md`（Broker：`mqtt.clearsky.idv.tw:1883`）。

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546631/aita/esp32/door` | ESP32 -> Broker | `{"dis": 64.2, "door_alert": true, "muted": false}` | 0 | 否 | 遙測與警報狀態 |
| `D1546631/aita/esp32/cmd` | Dashboard/CLI -> ESP32 | `mute` / `unmute` | 0 | 否 | 遠端靜音指令 |

## 6. 安裝與執行步驟
1. 確認本機已安裝 `uv`，在專案根目錄執行：
   ```bash
   uv sync
   uv run src/cli_monitor.py