"""排班與工時的計算規則（不處理網頁和資料庫）"""
from datetime import date, timedelta

SHIFTS = ["早班 7:30-16:30", "中班 11:00-15:00", "晚班 12:30-21:30"]
WEEKDAY_NEED = [2, 0, 2]          # 平日 早/中/晚 需要人數
HOLIDAY_NEED = [2, 1, 2]          # 六日、國定假日
HOURS = [8, 4, 8]                 # 各班扣掉休息後的工時
CYCLE_START = date(2027, 1, 4)    # 第一個 28 天週期的週一


def day_of(week, d):
    """week 是週一的日期字串，回傳第 d 天的日期字串"""
    return (date.fromisoformat(week) + timedelta(days=d)).isoformat()


def next_monday():
    today = date.today()
    return (today + timedelta(days=7 - today.weekday())).isoformat()


def cycle_of(week):
    return (date.fromisoformat(week) - CYCLE_START).days // 28


def auto_schedule(week, staff, prefs, holidays):
    """先排正職（每週最多 5 天、不產生加班），再用有填意願的工讀補缺"""
    cells = [[[] for _ in SHIFTS] for _ in range(7)]
    is_holiday = [day_of(week, d) in holidays for d in range(7)]

    def gap(d, i):
        need = HOLIDAY_NEED if d > 4 or is_holiday[d] else WEEKDAY_NEED
        return need[i] - len(cells[d][i])

    def worked(name, d):
        return any(name in people for people in cells[d])

    def count(name):
        return sum(worked(name, d) for d in range(7))

    def put(name, full_time):
        off = prefs.get(name, {}).get("off", [[] for _ in range(7)])
        choices = []
        for d in range(7):
            if worked(name, d):
                continue
            total_gap = sum(max(0, gap(d, i)) for i in range(len(SHIFTS)))
            for i in range(len(SHIFTS)):
                if gap(d, i) > 0 and i not in off[d] and not (full_time and i == 1):
                    choices.append((total_gap, gap(d, i), -d, -i, d, i))  # 同一天先補缺最多的班
        # 缺人最多的日子優先
        for *_, d, i in sorted(choices, reverse=True):
            cells[d][i].append(name)
            # 正職非國假的日子至少要休 2 天
            rest = sum(not worked(name, x) and not is_holiday[x] for x in range(7))
            if not full_time or rest >= 2:
                return
            cells[d][i].pop()

    full = [s["name"] for s in staff if s["type"] == "正職"]
    part = [s["name"] for s in staff if s["type"] != "正職" and s["name"] in prefs]
    for _ in range(5):
        for name in full:
            put(name, True)
    for _ in range(7):
        for name in sorted(part, key=count):
            if count(name) < prefs[name]["want"]:
                put(name, False)
    return cells


def week_hours(name, saved):
    """回傳某人在一週班表中每天的班別與工時"""
    return [{"day": d, "shift": SHIFTS[i], "hours": HOURS[i]}
            for d, day in enumerate(saved["cells"])
            for i, people in enumerate(day) if name in people]
