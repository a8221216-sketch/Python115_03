"""資料存取：員工和國假讀文字檔，意願和班表存 SQLite"""
import csv
import json
import shutil
import sqlite3
from pathlib import Path

BASE = Path(__file__).parent


def _db():
    con = sqlite3.connect(BASE / "shift.db")
    con.execute("CREATE TABLE IF NOT EXISTS data (kind TEXT, key TEXT, value TEXT, PRIMARY KEY (kind, key))")
    return con


def load_staff():
    path = BASE / "staff.csv"
    if not path.exists():                      # 第一次執行時複製範例
        shutil.copy(BASE / "staff.example.csv", path)
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{"name": r["姓名"].strip(), "type": r["類型"].strip(),
                 "code": r["密碼"].strip(), "wage": int(r["時薪"] or 0)}
                for r in csv.DictReader(f)]


def load_holidays():
    path = BASE / "holidays.txt"
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def save(kind, key, value):
    con = _db()
    with con:
        con.execute("REPLACE INTO data VALUES (?, ?, ?)", (kind, key, json.dumps(value, ensure_ascii=False)))
    con.close()


def load(kind):
    con = _db()
    rows = con.execute("SELECT key, value FROM data WHERE kind = ?", (kind,)).fetchall()
    con.close()
    return {k: json.loads(v) for k, v in rows}
