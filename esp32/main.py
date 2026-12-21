import json
import network
import time
from machine import Pin, PWM, time_pulse_us
from umqtt.simple import MQTTClient

# ---- 預設範例設定（真實帳密請放在同資料夾的 wifi_config.py，勿上傳 GitHub） ----
STUDENT_ID = "D1546631"
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASS = "YOUR_WIFI_PASSWORD"
MQTT_BROKER = "mqtt.clearsky.idv.tw"
MQTT_PORT = 1883
MQTT_USER = "YOUR_MQTT_USER"
MQTT_PASS = "YOUR_MQTT_PASSWORD"

try:
  from wifi_config import (
      WIFI_SSID,
      WIFI_PASS,
      MQTT_BROKER,
      MQTT_PORT,
      MQTT_USER,
      MQTT_PASS,
  )
except ImportError:
  print("警告：找不到 wifi_config.py，目前使用預設範例設定")

CLIENT_ID = STUDENT_ID.encode()
PUB_TOPIC = (STUDENT_ID + "/aita/esp32/door").encode()
CMD_TOPIC = (STUDENT_ID + "/aita/esp32/cmd").encode()

TRIG_PIN = 19
ECHO_PIN = 18
BUZZER_PIN = 25

DOOR_THRESHOLD_CM = 80.0
COOLDOWN_SEC = 15
LOOP_SLEEP_SEC = 1
MELODY_DUTY = 500

muted = False
last_trigger_sec = -999

trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)
trig.value(0)

# 音符頻率表（Hz）
C2, CS2, D2, DS2, E2, F2, FS2, G2, GS2, A2, AS2, B2 = (
    65,
    69,
    73,
    78,
    82,
    87,
    92,
    98,
    104,
    110,
    117,
    123,
)
C3, CS3, D3, DS3, E3, F3, FS3, G3, GS3, A3, AS3, B3 = (
    131,
    139,
    147,
    156,
    165,
    175,
    185,
    196,
    208,
    220,
    233,
    247,
)
C4, CS4, D4, DS4, E4, F4, FS4, G4, GS4, A4, AS4, B4 = (
    262,
    277,
    294,
    311,
    330,
    349,
    370,
    392,
    415,
    440,
    466,
    494,
)
C5, CS5, D5, DS5, E5, F5, FS5, G5, GS5, A5, AS5, B5 = (
    523,
    554,
    587,
    622,
    659,
    698,
    740,
    784,
    831,
    880,
    932,
    988,
)
C6, CS6, D6, DS6, E6, F6, FS6, G6, GS6, A6, AS6, B6 = (
    1047,
    1109,
    1175,
    1245,
    1319,
    1397,
    1480,
    1568,
    1661,
    1760,
    1865,
    1976,
)
REST = 0

BPM = 135
BEAT = 60 / BPM
SIXTEENTH = BEAT / 4
EIGHTH = BEAT / 2
QUARTER = BEAT
HALF = BEAT * 2
ONE = BEAT * 4

sarias_song = [
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, EIGHTH),
    (E5, EIGHTH),
    (D5, QUARTER),
    (B4, EIGHTH),
    (C5, EIGHTH),
    (B4, EIGHTH),
    (G4, EIGHTH),
    (E4, HALF),
    (REST, EIGHTH),
    (D4, EIGHTH),
    (E4, EIGHTH),
    (G4, EIGHTH),
    (E4, HALF),
    (REST, QUARTER),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (B4, EIGHTH),
    (E5, EIGHTH),
    (D5, QUARTER),
    (B4, EIGHTH),
    (C5, EIGHTH),
    (E5, EIGHTH),
    (B4, EIGHTH),
    (G4, HALF),
    (REST, EIGHTH),
    (B4, EIGHTH),
    (G4, EIGHTH),
    (D4, EIGHTH),
    (E4, HALF),
    (REST, QUARTER),
    (D4, EIGHTH),
    (E4, EIGHTH),
    (F4, QUARTER),
    (G4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (C5, EIGHTH),
    (B4, EIGHTH),
    (E4, HALF),
    (REST, QUARTER),
    (D4, EIGHTH),
    (E4, EIGHTH),
    (F4, QUARTER),
    (G4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (C5, EIGHTH),
    (D5, EIGHTH),
    (E5, HALF),
    (REST, QUARTER),
    (D4, EIGHTH),
    (E4, EIGHTH),
    (F4, QUARTER),
    (G4, EIGHTH),
    (A4, EIGHTH),
    (B4, QUARTER),
    (C5, EIGHTH),
    (B4, EIGHTH),
    (E4, HALF),
    (REST, QUARTER),
    (D4, EIGHTH),
    (C4, EIGHTH),
    (F4, EIGHTH),
    (E4, EIGHTH),
    (G4, EIGHTH),
    (F4, EIGHTH),
    (A4, EIGHTH),
    (G4, EIGHTH),
    (B4, EIGHTH),
    (A4, EIGHTH),
    (C5, EIGHTH),
    (B4, EIGHTH),
    (D5, EIGHTH),
    (C5, EIGHTH),
    (E5, SIXTEENTH),
    (F5, SIXTEENTH),
    (REST, SIXTEENTH),
    (D5, SIXTEENTH),
    (E5, ONE),
    (REST, HALF),
    (REST, QUARTER),
    (E4, QUARTER),
]


def read_distance_cm():
  """量測超音波距離（公分），逾時回傳 None。"""
  try:
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    duration_us = time_pulse_us(echo, 1, 30000)
    if duration_us < 0:
      return None
    return round((duration_us * 0.0343) / 2, 1)
  except OSError:
    return None


def play_sarias_song():
  """以 ticks_ms() 絕對時間播放莎莉亞之歌。"""
  buzzer = PWM(Pin(BUZZER_PIN))
  start_ms = time.ticks_ms()
  elapsed_sec = 0.0

  try:
    for note, duration in sarias_song:
      target_ms = int(elapsed_sec * 1000)
      while time.ticks_diff(time.ticks_ms(), start_ms) < target_ms:
        time.sleep_ms(1)

      if note == REST:
        buzzer.duty_u16(0)
      else:
        buzzer.freq(note)
        buzzer.duty_u16(MELODY_DUTY)

      off_ms = int((elapsed_sec + duration * 0.8) * 1000)
      while time.ticks_diff(time.ticks_ms(), start_ms) < off_ms:
        time.sleep_ms(1)
      buzzer.duty_u16(0)

      elapsed_sec += duration

    total_end_ms = int(elapsed_sec * 1000)
    while time.ticks_diff(time.ticks_ms(), start_ms) < total_end_ms:
      time.sleep_ms(1)
  finally:
    buzzer.deinit()


def on_mqtt_msg(topic, msg):
  """處理 Node-RED 下發的靜音控制指令。"""
  global muted
  cmd = msg.decode().strip().lower()
  if cmd == "mute":
    muted = True
    print("Muted by Dashboard")
  elif cmd == "unmute":
    muted = False
    print("Unmuted by Dashboard")


def wifi_connect():
  wlan = network.WLAN(network.STA_IF)
  wlan.active(True)
  if not wlan.isconnected():
    wlan.connect(WIFI_SSID, WIFI_PASS)
    for _ in range(20):
      if wlan.isconnected():
        break
      time.sleep(1)
  if not wlan.isconnected():
    raise RuntimeError("Wi-Fi connect failed")
  print("Wi-Fi IP:", wlan.ifconfig()[0])


def mqtt_connect():
  c = MQTTClient(
      CLIENT_ID,
      MQTT_BROKER,
      port=MQTT_PORT,
      user=MQTT_USER,
      password=MQTT_PASS,
      keepalive=60,
  )
  c.set_callback(on_mqtt_msg)
  c.connect()
  c.subscribe(CMD_TOPIC)
  print("MQTT connected & subscribed:", CMD_TOPIC)
  return c


def main():
  global last_trigger_sec
  wifi_connect()
  client = mqtt_connect()

  while True:
    now_sec = time.time()

    try:
      client.check_msg()
    except OSError:
      pass

    dist = read_distance_cm()
    door_alert = False
    if dist is not None and dist < DOOR_THRESHOLD_CM:
      if now_sec - last_trigger_sec >= COOLDOWN_SEC:
        door_alert = True
        last_trigger_sec = now_sec
        print("Door detected:", dist, "cm")
        if not muted:
          play_sarias_song()

    payload = json.dumps({
        "dis": dist,
        "door_alert": door_alert,
        "muted": muted,
    })

    try:
      client.publish(PUB_TOPIC, payload)
      print("Published:", payload)
    except OSError as e:
      print("MQTT error, reconnecting:", e)
      try:
        client.disconnect()
      except Exception:
        pass
      time.sleep(5)
      try:
        wifi_connect()
        client = mqtt_connect()
      except Exception as e2:
        print("Reconnect failed:", e2)

    time.sleep(LOOP_SLEEP_SEC)


if __name__ == "__main__":
  main()