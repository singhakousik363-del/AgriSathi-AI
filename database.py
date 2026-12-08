"""Small SQLite helper for AgriSathi AI scan history."""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).with_name("agrisathi.db")


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                crop_name TEXT NOT NULL,
                image_name TEXT NOT NULL,
                result TEXT NOT NULL,
                confidence TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0,
                analysis_json TEXT NOT NULL
            )"""
        )


def add_scan(crop_name: str, image_name: str, result: str, confidence: str,
             is_demo: bool, analysis: dict[str, Any]) -> int:
    with _connect() as conn:
        cursor = conn.execute(
            """INSERT INTO scans (crop_name, image_name, result, confidence, is_demo, analysis_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (crop_name, image_name, result, confidence, int(is_demo), json.dumps(analysis)),
        )
        return int(cursor.lastrowid)


def list_scans() -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM scans ORDER BY id DESC LIMIT 100").fetchall()
    scans = []
    for row in rows:
        item = dict(row)
        item["is_demo"] = bool(item["is_demo"])
        item["analysis"] = json.loads(item.pop("analysis_json"))
        scans.append(item)
    return scans


def get_stats() -> dict[str, int]:
    with _connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0]
        demos = conn.execute("SELECT COUNT(*) FROM scans WHERE is_demo = 1").fetchone()[0]
        today = conn.execute("SELECT COUNT(*) FROM scans WHERE date(created_at) = date('now')").fetchone()[0]
    return {"total_scans": total, "demo_scans": demos, "today_scans": today}


def clear_scans() -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM scans")


def csv_export() -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "Crop", "Image", "Result", "Confidence", "Type", "Green %", "Yellow %", "Brown %", "Dark %"])
    for scan in list_scans():
        colors = scan["analysis"].get("percentages", {})
        writer.writerow([
            scan["id"], scan["created_at"], scan["crop_name"], scan["image_name"],
            scan["result"], scan["confidence"], "Illustrative demo" if scan["is_demo"] else "Visual analysis",
            colors.get("green", ""), colors.get("yellow", ""), colors.get("brown", ""), colors.get("dark", ""),
        ])
    return output.getvalue()
