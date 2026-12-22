#!/usr/bin/env python3
"""오늘 중점으로 볼 렌즈(data/meta/lenses.json)를 알려 준다.

python3 scripts/lens_today.py              # 오늘(KST)
python3 scripts/lens_today.py 2026-12-23   # 특정 날짜

평일마다 렌즈 2개씩 순서대로 돌아가므로 6영업일이면 11개를 모두 한 번 이상 본다.
중점 렌즈는 먼저 깊게 검색하라는 뜻이며, 다른 렌즈에서 더 중요한 변화를 찾으면 그것을 써도 된다.
"""
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def weekday_index(d):
    base = datetime.date(2026, 1, 5)  # 월요일
    days = (d - base).days
    weeks, rem = divmod(days, 7)
    return weeks * 5 + min(rem, 4)


def today_lenses(d=None):
    L = json.load(open(os.path.join(ROOT, "data/meta/lenses.json"), encoding="utf-8"))["lenses"]
    d = d or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    i = weekday_index(d)
    return [L[(2 * i) % len(L)], L[(2 * i + 1) % len(L)]]


if __name__ == "__main__":
    d = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None
    for x in today_lenses(d):
        print(f"■ 중점 렌즈: {x['name']} ({x['key']}) - {x['desc']}")
        print("  관찰 주제: " + " / ".join(x["watch"]))
        print("  검색어 예: " + ", ".join(x["keywords"]))
