"""MQTT 門禁事件記錄與統計模組。"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def parse_door_payload(raw_text: str) -> dict[str, Any]:
    """解析 ESP32 上傳的 JSON 字串並補上接收時間。

    Args:
        raw_text: MQTT 收到的原始 UTF-8 字串。

    Returns:
        包含 timestamp、dis、door_alert、muted 的字典。
    """
    timestamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    try:
        data = json.loads(raw_text)
        if not isinstance(data, dict):
            raise ValueError("Payload is not a JSON object")
    except (json.JSONDecodeError, ValueError) as exc:
        return {
            "timestamp": timestamp,
            "dis": None,
            "door_alert": False,
            "muted": False,
            "error": str(exc),
            "raw": raw_text,
        }

    return {
        "timestamp": timestamp,
        "dis": data.get("dis"),
        "door_alert": bool(data.get("door_alert", False)),
        "muted": bool(data.get("muted", False)),
    }


def count_alert_records(node: Any) -> int:
    """以遞迴方式統計巢狀結構中 door_alert 為 True 的事件數量。

    Args:
        node: 紀錄清單、字典或純量值。

    Returns:
        符合條件的事件總數。
    """
    if isinstance(node, dict):
        current = 1 if node.get("door_alert") is True else 0
        return current + sum(count_alert_records(value) for value in node.values())
    if isinstance(node, list):
        return sum(count_alert_records(item) for item in node)
    return 0


def save_records(records: list[dict[str, Any]], output_dir: str = "logs") -> tuple[Path, Path]:
    """將事件紀錄同時存為 JSON 與 CSV 檔案。

    Args:
        records: 事件字典清單。
        output_dir: 輸出資料夾路徑。

    Returns:
        (json_path, csv_path) 路徑元組。
    """
    target_dir = Path(output_dir)
    json_path = target_dir / "door_events.json"
    csv_path = target_dir / "door_events.csv"

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        with json_path.open("w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

        fieldnames = ["timestamp", "dis", "door_alert", "muted", "error", "raw"]
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
    except OSError as exc:
        raise RuntimeError(f"寫入紀錄檔失敗：{exc}") from exc

    return json_path, csv_path
