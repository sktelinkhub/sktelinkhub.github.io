#!/usr/bin/env python3
"""Global Business Trend 세부 주제(topic) 빈도 점검.

python3 scripts/topic_check.py                 # 오늘(KST) 발행 기준 점검
python3 scripts/topic_check.py --date 2026-12-10   # 특정 발행일 기준(그 날짜 파일이 있으면 제외하고 계산: 재실행용)
python3 scripts/topic_check.py --json          # 결과를 JSON으로

규칙(scripts/biz.py TOPIC_RULES):
  - travel_esim: 사이트 전체(모든 부문 합산), 이번 호를 포함한 최근 5개 호 안에 메인 주제 최대 1건.
    → 직전 4개 호에 이미 1건 이상 있으면 이번 호는 메인으로 쓸 수 없다(중요도 5점만 예외).
      막힌 소식은 그 부문 분석의 refs(함께 볼 뉴스)로 넣는다.
  - INTL_COMM: 직전 호와 같은 topic 을 연속으로 메인으로 쓰지 않는다.
출력: 막힌 topic, 부문별 최근 5개 호·30일 topic 건수, 30일간 다루지 않은 topic(우선 검색 대상).
"""
import datetime
import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biz import TOPICS, TOPIC_RULES, BIZ_THEMES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {k: t for k, t, _ in BIZ_THEMES}


def load(before):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "biz", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        if d["date"] >= before or not d.get("issue"):
            continue
        out.append(d)
    return out


def main():
    args = sys.argv[1:]
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
    if "--date" in args:
        today = args[args.index("--date") + 1]
    issues = load(today)
    rows = [(d["date"], d.get("issue"), t["key"], t.get("topic", ""), int(t.get("score", 3)), t.get("headline", ""))
            for d in issues for t in d.get("themes", []) if t.get("headline")]
    res = {"date": today, "blocked": [], "warnings": [], "sections": {}}

    # 1) 사이트 전체 상한
    for tp, rule in TOPIC_RULES["global_capped"].items():
        prev = [d["date"] for d in issues[-(rule["window"] - 1):]]
        used = [r for r in rows if r[0] in prev and r[3] == tp]
        if len(used) >= rule["max"]:
            res["blocked"].append({"topic": tp, "scope": "ALL", "reason": f"직전 {rule['window'] - 1}개 호에 {len(used)}건 "
                                   f"({', '.join(r[0][5:] + ' ' + NAMES[r[2]] for r in used)}) → 이번 호 메인 금지(중요도 5만 예외), refs로"})
    # 2) 직전 호 같은 topic 연속 금지
    if issues:
        last = issues[-1]["date"]
        for key in TOPIC_RULES["no_repeat"]:
            for r in rows:
                if r[0] == last and r[2] == key and r[3]:
                    res["blocked"].append({"topic": r[3], "scope": key, "reason": f"직전 호({last[5:]})와 같은 topic 연속 금지"})
    # 3) 부문별 현황
    recent5 = {d["date"] for d in issues[-5:]}
    d30 = (datetime.date.fromisoformat(today) - datetime.timedelta(days=30)).isoformat()
    for key, title, _ in BIZ_THEMES:
        r5 = Counter(r[3] or "(미분류)" for r in rows if r[2] == key and r[0] in recent5)
        r30 = Counter(r[3] or "(미분류)" for r in rows if r[2] == key and r[0] >= d30)
        unused = [t for t in TOPICS[key] if t not in r30 and t not in TOPIC_RULES["global_capped"]]
        res["sections"][key] = {"recent5": dict(r5), "d30": dict(r30), "unused30": unused}
        miss = [r for r in rows if r[2] == key and not r[3]]
        if miss:
            res["warnings"].append(f"{title}: topic 없는 분석 {len(miss)}건")

    if "--json" in args:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print(f"[topic 점검] 발행일 {today} · 기준 {len(issues)}개 호(직전 {issues[-1]['date'] if issues else '-'})")
    print("\n■ 이번 호 메인 주제로 쓸 수 없는 topic")
    for b in res["blocked"]:
        lab = TOPICS.get(b["scope"], {}).get(b["topic"]) or TOPICS["INTL_COMM"].get(b["topic"], b["topic"])
        print(f"  - [{'전체' if b['scope'] == 'ALL' else NAMES[b['scope']]}] {b['topic']}({lab}): {b['reason']}")
    if not res["blocked"]:
        print("  (없음)")
    for key, title, _ in BIZ_THEMES:
        s = res["sections"][key]
        fmt = lambda c: ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda x: -x[1])) or "-"
        print(f"\n■ {title} ({key})")
        print(f"  최근 5개 호: {fmt(s['recent5'])}")
        print(f"  최근 30일 : {fmt(s['d30'])}")
        print(f"  30일간 안 다룬 topic(우선 검색): {', '.join(f'{t}({TOPICS[key][t]})' for t in s['unused30']) or '-'}")
    for w in res["warnings"]:
        print("  ! " + w)


if __name__ == "__main__":
    main()
