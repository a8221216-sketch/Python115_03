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


def init():
    staff, schedules = db.load_staff(), db.load("schedule")
    this_week = sc.day_of(sc.next_monday(), -7)
    published = [{"week": w, "cells": schedules[w]["cells"]}
                 for w in (this_week, sc.next_monday())
                 if w in schedules and schedules[w]["published"]]
    return {"names": [s["name"] for s in staff],
            "fulltime": [s["name"] for s in staff if s["type"] == "正職"],
            "holidays": db.load_holidays(), "shifts": sc.SHIFTS,
            "week": sc.next_monday(), "published": published}


def save_pref(name, code, pref):
    find_staff(name, code)
    db.save("pref", f"{sc.next_monday()}|{name}", pref)


def week_prefs(week):
    return {k.split("|", 1)[1]: v for k, v in db.load("pref").items() if k.startswith(week + "|")}


def boss_data(pin):
    check_boss(pin)
    week, schedules = sc.next_monday(), db.load("schedule")
    past = [{"week": w, "cells": s["cells"]} for w, s in schedules.items()
            if w != week and sc.cycle_of(w) == sc.cycle_of(week)]
    return {"week": week, "weekday": sc.WEEKDAY_NEED, "holiday": sc.HOLIDAY_NEED,
            "prefs": week_prefs(week), "saved": schedules.get(week), "past": past}


def auto(pin):
    check_boss(pin)
    week = sc.next_monday()
    return sc.auto_schedule(week, db.load_staff(), week_prefs(week), db.load_holidays())


def save_schedule(pin, week, cells, published):
    check_boss(pin)
    db.save("schedule", week, {"cells": cells, "published": published})


def my_pay(name, code, month):
    person = find_staff(name, code)
    return sc.my_pay(person, db.load("schedule"), db.load_holidays(), month)


API = {"init": init, "savePref": save_pref, "bossData": boss_data,
       "auto": auto, "saveSchedule": save_schedule, "myPay": my_pay}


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
