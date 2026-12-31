"""網頁伺服器：執行 python app.py 後開 http://127.0.0.1:5000"""
import os

from flask import Flask, jsonify, request, send_file

import database as db
import scheduler as sc

app = Flask(__name__)
BOSS_PIN = os.environ.get("BOSS_PIN", "1234")   # 正式使用請改掉


def check_boss(pin):
    if pin != BOSS_PIN:
        raise ValueError("密碼錯誤")


def find_staff(name, code):
    for person in db.load_staff():
        if person["name"] == name and person["code"] and person["code"] == code:
            return person
    raise ValueError("姓名或個人密碼錯誤")


def names():
    return [s["name"] for s in db.load_staff()]


def last_monday():
    return sc.day_of(sc.next_monday(), -14)


def base():
    return {"week": sc.next_monday(), "shifts": sc.SHIFTS, "hours": sc.HOURS,
            "holidays": db.load_holidays()}


def init():
    return {"names": names()}


def login(name, code):
    person, schedules = find_staff(name, code), db.load("schedule")
    this_week = sc.day_of(sc.next_monday(), -7)
    published = [{"week": w, "cells": schedules[w]["cells"]}
                 for w in (this_week, sc.next_monday())
                 if w in schedules and schedules[w]["published"]]
    last = schedules.get(last_monday())
    mine = sc.week_hours(name, last) if last and last["published"] else []
    return {**base(), "type": person["type"], "pref": week_prefs(sc.next_monday()).get(name),
            "published": published, "lastWeek": last_monday(), "mine": mine}


def save_pref(name, code, pref):
    find_staff(name, code)
    off, want = pref.get("off"), pref.get("want")
    if not isinstance(off, list) or len(off) != 7 or not isinstance(want, int):
        raise ValueError("資料格式錯誤")
    db.save("pref", f"{sc.next_monday()}|{name}",
            {"off": off, "want": want, "note": str(pref.get("note", ""))[:100]})


def week_prefs(week):
    return {k.split("|", 1)[1]: v for k, v in db.load("pref").items() if k.startswith(week + "|")}


def boss_data(pin):
    check_boss(pin)
    week, schedules = sc.next_monday(), db.load("schedule")
    past = [{"week": w, "cells": s["cells"]} for w, s in schedules.items()
            if w != week and sc.cycle_of(w) == sc.cycle_of(week)]
    return {**base(), "staff": [{"name": p["name"], "type": p["type"]} for p in db.load_staff()],
            "weekday": sc.WEEKDAY_NEED, "holiday": sc.HOLIDAY_NEED,
            "prefs": week_prefs(week), "saved": schedules.get(week), "past": past}


def auto(pin):
    check_boss(pin)
    week = sc.next_monday()
    return sc.auto_schedule(week, db.load_staff(), week_prefs(week), db.load_holidays())


def save_schedule(pin, week, cells, published):
    check_boss(pin)
    db.save("schedule", week, {"cells": cells, "published": published})


def seed():
    """第一次執行時建立上週範例班表，方便展示「我的時數」"""
    if db.load("schedule"):
        return
    staff, week = db.load_staff(), last_monday()
    demo = {p["name"]: {"want": 3} for p in staff}
    cells = sc.auto_schedule(week, staff, demo, db.load_holidays())
    db.save("schedule", week, {"cells": cells, "published": True})


API = {"init": init, "login": login, "savePref": save_pref, "bossData": boss_data,
       "auto": auto, "saveSchedule": save_schedule}
seed()


@app.get("/")
def home():
    return send_file("templates/index.html")


@app.post("/api/<name>")
def api(name):
    if name not in API:
        return jsonify(error="沒有這個功能"), 404
    try:
        return jsonify(result=API[name](*request.get_json()))
    except ValueError as e:
        return jsonify(error=str(e)), 400


if __name__ == "__main__":
    # 要讓同一個 Wi-Fi 的手機連線，把 HOST 設成 0.0.0.0
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000)
