"""電腦端 MQTT 門禁 CLI 監控與控制工具。"""

from __future__ import annotations

import os
import time
from typing import Any

import paho.mqtt.client as mqtt

from src.mqtt_logger import count_alert_records, parse_door_payload, save_records

STUDENT_ID = os.getenv("MQTT_STUDENT_ID", "D1546631")
BROKER = os.getenv("MQTT_BROKER", "mqtt.clearsky.idv.tw")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USERNAME = os.getenv("MQTT_USER", "aita")
PASSWORD = os.getenv("MQTT_PASS", "")

DOOR_TOPIC = f"{STUDENT_ID}/aita/esp32/door"
CMD_TOPIC = f"{STUDENT_ID}/aita/esp32/cmd"


def build_mqtt_client(records: list[dict[str, Any]]) -> mqtt.Client:
    """建立並設定 paho-mqtt 用戶端。

    Args:
        records: 用來存放收到事件的清單。

    Returns:
        已設定回呼與帳密的 MQTT Client。
    """
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    if USERNAME:
        client.username_pw_set(USERNAME, PASSWORD)

    def on_connect(c: mqtt.Client, _userdata: Any, _flags: Any, reason_code: Any, _properties: Any = None) -> None:
        print(f"[MQTT] 已連線 (rc={reason_code})，訂閱 {DOOR_TOPIC}")
        c.subscribe(DOOR_TOPIC)

    def on_message(_c: mqtt.Client, _userdata: Any, msg: mqtt.MQTTMessage) -> None:
        raw = msg.payload.decode("utf-8", errors="replace")
        event = parse_door_payload(raw)
        records.append(event)
        print(f"[EVENT] {event}")

    client.on_connect = on_connect
    client.on_message = on_message
    return client


def send_command(command: str) -> None:
    """發送靜音或解除靜音指令到 ESP32。

    Args:
        command: 指令內容（"mute" 或 "unmute"）。
    """
    client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    if USERNAME:
        client.username_pw_set(USERNAME, PASSWORD)
    try:
        client.connect(BROKER, PORT, keepalive=30)
        client.publish(CMD_TOPIC, command)
        client.disconnect()
        print(f"[CMD] 已發送 {command} -> {CMD_TOPIC}")
    except OSError as exc:
        print(f"[ERR] 發送指令失敗：{exc}")


def run_cli() -> None:
    """啟動互動式 CLI 選單。"""
    records: list[dict[str, Any]] = []
    client = build_mqtt_client(records)
    connected = False

    try:
        client.connect(BROKER, PORT, keepalive=60)
        client.loop_start()
        connected = True
    except OSError as exc:
        print(f"[WARN] 暫時無法連線至 {BROKER}:{PORT}（{exc}），仍可使用離線選單。")

    try:
        while True:
            print("\n=== 門禁監控 CLI ===")
            print("1. 查看目前已收到的事件筆數與警報統計")
            print("2. 發送 mute（靜音）")
            print("3. 發送 unmute（解除靜音）")
            print("4. 匯出 logs/door_events.json 與 .csv")
            print("0. 離開")
            choice = input("請選擇：").strip()

            if choice == "1":
                alerts = count_alert_records({"batches": [records]})
                print(f"總筆數：{len(records)}，門禁警報次數：{alerts}")
            elif choice == "2":
                send_command("mute")
            elif choice == "3":
                send_command("unmute")
            elif choice == "4":
                try:
                    json_path, csv_path = save_records(records)
                    print(f"已儲存：{json_path} 、 {csv_path}")
                except RuntimeError as exc:
                    print(f"[ERR] {exc}")
            elif choice == "0":
                break
            else:
                print("無效選項，請重新輸入。")
            time.sleep(0.1)
    finally:
        if connected:
            client.loop_stop()
            client.disconnect()


if __name__ == "__main__":
    run_cli()
