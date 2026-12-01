"""기회 테마 판정 도우미 (주간 판정 작업용).

python3 scripts/themes_check.py            # 테마별 판정 지표와 아직 묶이지 않은 시그널을 출력
python3 scripts/themes_check.py --snapshot # 위 결과를 data/meta/themes_history/YYYY-MM-DD.json 으로 저장
판정 기준은 data/meta/themes.json 의 criteria, 날짜 기준은 같은 파일의 updated.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import biz  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = biz.load_themes(ROOT)
C = dict(dates=3, players=2, span_days=14, window_days=30, fade_days=45, watch_expire_days=30, watch_show=6)
C.update(T.get("criteria") or {})
today = T.get("updated")
items = [it for d in biz.load_biz(ROOT) for it in d["items"]]
byid = {it["id"]: it for it in items}
out = {"date": today, "themes": {}}
for t in T.get("themes", []):
    m = biz.theme_metrics(t, byid, C, today)
    out["themes"][t["id"]] = {"name": t["name"], "stage": m["stage"], "trend": m["trend"], "signals": len(m["sig"]),
                              "dates": m["ndates"], "players": m["nplayers"], "span": m["span"], "last": m["last"]}
assigned = {i for t in T.get("themes", []) for i in t.get("signals", [])}
out["unassigned"] = [{"id": it["id"], "date": it["idate"], "theme": it["theme"], "headline": it["headline"]}
                     for it in items if it["id"] not in assigned]
print(json.dumps(out, ensure_ascii=False, indent=1))
if "--snapshot" in sys.argv:
    d = os.path.join(ROOT, "data", "meta", "themes_history")
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, f"{today}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
