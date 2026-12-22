#!/usr/bin/env python3
"""기회·위협 가설 보드 점검 도우미 (data/meta/hypotheses.json).

python3 scripts/hyp_check.py            # 가설별 현황, 이번 검증 대상, 아직 연결되지 않은 분석
python3 scripts/hyp_check.py --max 4    # 이번 검증 대상 수(기본 4)
python3 scripts/hyp_check.py --json     # JSON 으로 출력

이번 검증 대상: '검증 전' 가설은 모두, 그 밖에는 ① 지난 검증 뒤 새 사례(시그널)가 붙은 가설 ② 검증한 지 오래된 가설 순으로 --max 개까지.
기각된 가설은 새 사례가 붙었을 때만 다시 대상이 된다.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biz  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    mx = int(args[args.index("--max") + 1]) if "--max" in args else 4
    H = biz.load_hyps(ROOT)
    items = [it for d in biz.load_biz(ROOT) for it in d["items"]]
    byid = {it["id"]: it for it in items}
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
    rows = []
    for h in H.get("hypotheses", []):
        sig = [byid[i] for i in h.get("signals", []) if i in byid]
        chk = h.get("checked", "")
        new = [x for x in sig if not chk or x["idate"] > chk]
        age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(chk)).days if chk else 999
        v = h.get("verdict") or "검증 전"
        if v == "검증 전":
            pr = 0
        elif new:
            pr = 1
        elif v == "기각":
            pr = 9
        else:
            pr = 2
        rows.append(dict(id=h["id"], kind=h.get("kind", "기회"), name=h["name"], verdict=v, checked=chk, age=age, signals=len(sig),
                         new_since_check=[x["id"] for x in new], cases=len((h.get("market") or {}).get("cases") or []), prio=pr))
    ordered = [r for r in sorted(rows, key=lambda r: (r["prio"], -len(r["new_since_check"]), -r["age"])) if r["prio"] < 9]
    fresh = [r for r in ordered if r["prio"] == 0]  # 검증 전 가설은 개수 제한 없이 모두 이번에 검증
    queue = fresh + [r for r in ordered if r["prio"] != 0][:max(0, mx - len(fresh))]
    seen = {i for h in H.get("hypotheses", []) for i in h.get("signals", [])} | set(H.get("unassigned", []))
    loose = [{"id": it["id"], "date": it["idate"], "theme": it["theme"], "headline": it["headline"], "opportunity": it.get("opportunity", "")}
             for it in items if it["id"] not in seen]
    pending = [{"id": i, "date": byid[i]["idate"], "theme": byid[i]["theme"], "headline": byid[i]["headline"]}
               for i in H.get("unassigned", []) if i in byid]
    res = {"today": today, "last_check": H.get("updated", ""), "hypotheses": rows, "queue": [r["id"] for r in queue],
           "unassigned": pending, "not_linked_yet": loose}
    if "--json" in args:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print(f"[기회 가설 점검] 오늘 {today} · 마지막 검증 {res['last_check'] or '-'} · 가설 {len(rows)}개")
    for r in sorted(rows, key=lambda r: r["prio"]):
        print(f"  - ({r['kind']}) [{r['verdict']}] {r['id']}: 사례 {r['signals']}건(검증 뒤 새 사례 {len(r['new_since_check'])}건) · 시장 사례 {r['cases']}건 · "
              f"검증 {r['checked'] or '안 함'}  {r['name']}")
    print("\n■ 이번 검증 대상(순서대로): " + (", ".join(res["queue"]) or "없음"))
    print(f"\n■ 가설에 연결 보류(unassigned) {len(pending)}건")
    for x in pending:
        print(f"  - {x['id']} [{x['theme']}] {x['headline']}")
    print(f"\n■ 아직 어느 쪽에도 없는 분석 {len(loose)}건")
    for x in loose:
        print(f"  - {x['id']} [{x['theme']}] {x['headline']} / 기회: {x['opportunity']}")


if __name__ == "__main__":
    main()
