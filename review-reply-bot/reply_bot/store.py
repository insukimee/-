"""처리 기록 저장 (SQLite). 같은 리뷰를 두 번 처리하지 않도록 막는 용도."""
from __future__ import annotations

import csv
import sqlite3
from datetime import datetime
from pathlib import Path


class Store:
    def __init__(self, path: str | Path = "reply_log.db"):
        self.db = sqlite3.connect(str(path))
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS replies (
                platform TEXT, review_id TEXT, author TEXT, rating INTEGER,
                review_text TEXT, reply TEXT, method TEXT, status TEXT, at TEXT,
                PRIMARY KEY (platform, review_id))"""
        )
        self.db.commit()

    def seen(self, platform: str, review_id: str) -> bool:
        row = self.db.execute(
            "SELECT status FROM replies WHERE platform=? AND review_id=?",
            (platform, review_id),
        ).fetchone()
        return row is not None and row[0] in ("posted", "skipped")

    def log(self, platform: str, review: dict, reply: str, method: str, status: str):
        self.db.execute(
            "INSERT OR REPLACE INTO replies VALUES (?,?,?,?,?,?,?,?,?)",
            (
                platform, review["id"], review.get("author"), review.get("rating"),
                review.get("text"), reply, method, status,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        self.db.commit()

    def export_csv(self, path: str | Path):
        rows = self.db.execute("SELECT * FROM replies ORDER BY at").fetchall()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["플랫폼", "리뷰ID", "작성자", "별점", "리뷰", "답글", "작성방식", "상태", "시각"])
            w.writerows(rows)
        return len(rows)
