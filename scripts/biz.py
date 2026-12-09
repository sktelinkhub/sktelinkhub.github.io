"""사업 인텔리전스(Business Intelligence) 페이지 빌드.

data/biz/YYYY-MM-DD.json 을 읽어
  - biz/index.html            최신 호 + 지난 호 (biz/index.html?date=YYYY-MM-DD 로 특정 호를 연다; 호별 페이지는 만들지 않음)
  - biz/<부문>.html           부문별 모아보기
  - articles/YYYY/MM/YYYY-MM-DD-5N.html  분석 상세 (N = 부문 순서 1~5)
를 만든다. 스키마는 README.md "사업 인텔리전스" 절 참고.
"""
import glob
import hashlib
import re
import json
import os
from html import escape as E


def apath(i):
    """기사 페이지 경로: articles/YYYY/MM/<id>.html (id 는 YYYY-MM-DD-로 시작)."""
    return f"articles/{i[:4]}/{i[5:7]}/{i}.html"

BIZ_THEMES = [
    ("INTL_COMM", "국제통신", "intl"),
    ("SATELLITE", "위성통신", "satellite"),
    ("MVNO", "MVNO", "mvno"),
    ("SMART_CARD", "Smart Card", "smartcard"),
    ("EMERGING_OPPORTUNITY", "신사업 시그널", "emerging"),
]
THEME = {k: (t, s, i) for i, (k, t, s) in enumerate(BIZ_THEMES, 1)}

# 세부 주제(topic). 각 분석의 "topic" 필드에 아래 코드 중 하나를 쓴다(scripts/topic_check.py 가 빈도를 점검).
# travel_esim 은 모든 부문에서 쓸 수 있는 공통 주제이며, 사이트 전체 상한을 적용한다.
TOPICS = {
    "INTL_COMM": {"travel_esim": "여행 eSIM", "roaming": "로밍(5G SA·IoT·정산)", "a2p_rcs": "A2P 메시징·RCS",
                  "wholesale_voice": "도매(Wholesale) 음성", "network_api": "네트워크 API(Open Gateway·CAMARA)",
                  "cpaas": "CPaaS·옴니채널", "fraud": "통신 사기 방어(AIT·플래시콜·스캠)", "ipx_signaling": "IPX·시그널링"},
    "SATELLITE": {"d2d_ntn": "위성 D2D·NTN", "leo_b2b": "위성 B2B·재판매·업종 패키지", "inflight_maritime": "항공·해상 연결",
                  "satellite_iot": "위성 IoT", "multi_orbit": "멀티오빗(GEO·MEO·LEO)", "spectrum_policy": "주파수·제도",
                  "in_orbit": "궤도 서비스·위성 인프라", "travel_esim": "여행 eSIM"},
    "MVNO": {"value_added": "부가서비스·ARPU", "plan_pricing": "요금제·브랜드", "cross_industry": "이종 결합·신규 진입",
             "mvne_platform": "MVNE·MVNA 플랫폼", "policy_wholesale": "정책·도매대가", "security_cx": "보안·고객 만족",
             "ai_ops": "AI·제로터치 운영", "travel_esim": "여행 eSIM"},
    "SMART_CARD": {"transit_ip_card": "캐릭터·IP 교통카드", "inbound_transit": "외국인·관광 교통카드 결합",
                   "open_loop_payment": "오픈루프·탭 결제", "esim_rsp": "eSIM·iSIM·RSP(SGP.32 등)", "sim_identity": "SIM 인증·Mobile ID",
                   "eco_secure_sim": "특수 SIM(친환경·보안·PQC)", "mobile_wallet": "모바일 지갑·결제", "travel_esim": "여행 eSIM"},
    "EMERGING_OPPORTUNITY": {"embedded_connectivity": "비통신 플랫폼·기기 내장 통신", "telco_finance": "통신+금융",
                             "satellite_vertical": "위성 신규 업종", "network_quality": "네트워크 품질 등급·슬라이싱",
                             "inbound_alliance": "방한객 혜택 연합", "digital_identity": "디지털 신원·여행증명",
                             "anti_scam": "사기 방지 서비스", "ai_service": "AI 신규 서비스", "travel_esim": "여행 eSIM"},
}
TOPIC_RULES = {"global_capped": {"travel_esim": {"window": 5, "max": 1}},  # 사이트 전체, 이번 호 포함 최근 5개 호 안에 최대 1건(중요도 5 예외)
               "no_repeat": ["INTL_COMM"]}  # 직전 호와 같은 topic 연속 금지


def stars(n):
    n = max(1, min(5, int(n or 3)))
    return "★" * n + "☆" * (5 - n)


def load_biz(root):
    issues = []
    for f in sorted(glob.glob(os.path.join(root, "data", "biz", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        d["items"] = []
        for it in d.get("themes", []):
            key = it.get("key")
            if key not in THEME or not it.get("headline"):
                continue
            title, slug, n = THEME[key]
            it = dict(it)
            it.update(id=f"{d['date']}-{50 + n}", theme=title, slug=slug, idate=d["date"], issue=d.get("issue", 0),
                      score=int(it.get("score", 3)), market=it.get("market", []) if isinstance(it.get("market"), list) else [it.get("market", "")],
                      implications=it.get("implications", []), cases=norm_cases(it.get("cases", "")), opportunity=it.get("opportunity", ""),
                      opp_detail=it.get("opp_detail", {}) or {},
                      players=[x for x in it.get("players", []) if isinstance(x, dict) and x.get("name")],
                      sources=it.get("sources", []), refs=it.get("refs", []), follows=it.get("follows", []))
            d["items"].append(it)
        d["items"].sort(key=lambda x: x["id"])
        issues.append(d)
    issues.sort(key=lambda x: x["date"])
    return issues


def norm_cases(c):
    """cases: 예전 형식(문자열) 또는 새 형식([{who, what, name, url}])."""
    if isinstance(c, str):
        return [{"who": "", "what": c, "name": "", "url": ""}] if c.strip() else []
    return [x for x in c if isinstance(x, dict) and (x.get("what") or x.get("who"))]


OPP_LABELS = [("target", "대상 사업"), ("partner", "협력 대상"), ("model", "추진 방식"), ("next", "검토할 첫 단계")]


def case_text(it):
    return " ".join(f'{c.get("who", "")} {c.get("what", "")}' for c in it["cases"])


def summary_of(it):
    m = (it["market"] or [""])[0]
    return m.split(". ")[0].rstrip(".") + "." if m else ""


def theme_card(it, R):
    opp = f'<p class="bz-opp"><b>잠재 기회</b>{E(it["opportunity"])}</p>' if it["opportunity"] else ""
    return (f'<article class="bz-card"><div class="bz-top"><span class="bz-theme">{E(it["theme"])}</span>'
            f'<span class="bz-star" aria-label="중요도 {it["score"]}점">{stars(it["score"])}</span></div>'
            f'<h3><a href="{R}{apath(it["id"])}">{E(it["headline"])}</a></h3>'
            f'<p class="bz-sum">{E(summary_of(it))}</p>{opp}</article>')


def signal_box(items, R):
    hot = [it for it in items if it["score"] >= 4]
    if not hot:
        return ""
    rows = "".join(f'<li><a href="{R}{apath(it["id"])}"><span class="bz-theme">{E(it["theme"])}</span>{E(it["headline"])}'
                   f'<span class="bz-star">{stars(it["score"])}</span></a></li>' for it in hot)
    return f'<section class="bz-signal"><h2>오늘의 주목 시그널 <span>중요도 4점 이상</span></h2><ul>{rows}</ul></section>'


def issue_body(d, R, all_keys=True):
    have = {it["key"]: it for it in d["items"]}
    cards = []
    for key, title, slug in BIZ_THEMES:
        if key in have:
            cards.append(theme_card(have[key], R))
        elif all_keys:
            cards.append(f'<article class="bz-card empty"><div class="bz-top"><span class="bz-theme">{E(title)}</span></div>'
                         f'<p class="bz-sum">이번 호 수집 범위에서 새로 분석할 만한 소식이 없었습니다.</p></article>')
    return signal_box(d["items"], R) + f'<div class="bz-grid">{"".join(cards)}</div>'


def list_row(it, B, show_theme):
    hay = " ".join([it["headline"], it["theme"], summary_of(it), it["opportunity"], case_text(it)] + it["implications"]
                   + [str(v) for v in it["opp_detail"].values()]).lower()
    opp = f'<p class="bz-opp"><b>잠재 기회</b>{E(it["opportunity"])}</p>' if it["opportunity"] else ""
    return (f'<li data-q="{E(hay)}"><span class="d">{B.short(it["idate"])}</span><div>'
            f'<div class="bz-meta">{"<span class=bz-theme>" + E(it["theme"]) + "</span>" if show_theme else ""}'
            f'<span class="bz-star" aria-label="중요도 {it["score"]}점">{stars(it["score"])}</span></div>'
            f'<h3><a class="t" href="../{apath(it["id"])}">{E(it["headline"])}</a></h3>'
            f'<p>{E(summary_of(it))}</p>{opp}</div></li>')


LIST_JS = ""  # 목록 검색·필터·정렬·페이지 나눔은 assets/site.js


ROLE_ORDER = {"주체": 0, "제휴": 1, "사례": 2}


def _raw_slug(name):
    a = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return a if a and name.isascii() else "p-" + hashlib.md5(name.encode("utf-8")).hexdigest()[:8]


_ALIAS = None


def player_alias():
    """data/meta/player_alias.json
    {"aliases": {"다른 표기": "대표 표기"}, "slugs": {"대표 표기": "url-slug"}}
    aliases: 같은 사업자의 다른 이름을 하나로 묶는다. slugs: 사업자 페이지 주소를 지정한다.
    바뀐 옛 주소는 player_redirects()로 404.html 에서 새 주소로 이동시킨다."""
    global _ALIAS
    if _ALIAS is None:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "meta", "player_alias.json")
        try:
            _ALIAS = json.load(open(p, encoding="utf-8"))
        except Exception:
            _ALIAS = {}
    return _ALIAS


def canon(name):
    n = (name or "").strip()
    return player_alias().get("aliases", {}).get(n, n)


def pslug(name):
    n = canon(name)
    return player_alias().get("slugs", {}).get(n) or _raw_slug(n)


def player_redirects(all_items):
    """옛 사업자 주소 → 새 주소 (별칭 통합·주소 지정으로 바뀐 것만)."""
    red = {}
    for it in all_items:
        for x in it["players"]:
            old, new = _raw_slug(x["name"].strip()), pslug(x["name"])
            if old != new:
                red[f"/biz/players/{old}.html"] = f"/biz/players/{new}.html"
    return red


def build_players(all_items):
    P = {}
    for it in all_items:  # 최신순
        for x in it["players"]:
            n = canon(x["name"])
            e = P.setdefault(n, {"name": n, "slug": pslug(n), "country": x.get("country", ""), "hits": []})
            if not e["country"] and x.get("country"):
                e["country"] = x["country"]
            if not any(h[0]["id"] == it["id"] for h in e["hits"]):
                e["hits"].append((it, x.get("role", "")))
    return sorted(P.values(), key=lambda e: (-len(e["hits"]), -int(e["hits"][0][0]["idate"].replace("-", "")), e["name"]))


def tab_bar(tabs_def, R, active, counts=None, nplayers=None, nopen=None):
    h = "".join(f'<a href="{R}biz/{s2}.html"{" class=on aria-current=page" if s2 == active else ""}>{E(t2)}'
                f'{"<span>" + str(counts[k2]) + "</span>" if counts else ""}</a>' for k2, t2, s2 in tabs_def)
    h += (f'<a class="sep{" on" if active == "opps" else ""}" href="{R}biz/opportunities.html"'
          f'{" aria-current=page" if active == "opps" else ""}>기회 보드{"<span>" + str(nopen) + "</span>" if nopen is not None else ""}</a>')
    # 사업자 탭은 상단에서 뺐다(사업자 목록·페이지는 기사·사이드바 링크로 계속 접근)
    return f'<nav class="bz-tabs" aria-label="사업 부문">{h}</nav>'


def link_players(text, players, R):
    out = E(text)
    for x in sorted(players, key=lambda x: -len(x["name"])):
        n = E(x["name"])
        if n and n in out:
            out = out.replace(n, f'\x00{pslug(x["name"])}\x01{n}\x02', 1)
    return re.sub("\x00(.*?)\x01(.*?)\x02", lambda m: f'<a class="pl" href="{R}biz/players/{m.group(1)}.html">{m.group(2)}</a>', out)


LIST_TPL = """<section class="bz-list-wrap" data-bzlist>
<div class="bz-tool">
<form class="bz-search" role="search" onsubmit="return false"><input type="search" placeholder="{ph}에서 검색 (기업·키워드·기회)" aria-label="검색"><button type="submit">검색</button></form>{extra}
<label class="bz-size">보기 <select aria-label="한 페이지에 보기"><option value="5">5개씩</option><option value="10">10개씩</option><option value="15">15개씩</option><option value="20">20개씩</option></select></label>
</div>
<ul class="bz-list">{rows}</ul>
<p class="empty-msg bz-none" hidden>검색 결과가 없습니다.</p>
{empty}
<nav class="bz-pager" aria-label="페이지"></nav>
</section>"""


def issue_carousel(biz, B):
    panes = "".join(f'<div class="bz-ipane" data-date="{d["date"]}" data-title="{E(B.kdate(d["date"]))}" data-range="{E(d.get("range", ""))}"'
                    f'{"" if i == len(biz) - 1 else " hidden"}>{issue_body(d, "../")}</div>' for i, d in enumerate(biz))
    return f"""<section class="bz-issues" data-issues>
<div class="bz-inav"><button type="button" class="bz-arrow" data-go="-1" aria-label="이전 호">‹</button>
<div class="bz-ititle"><button type="button" class="bz-date" aria-label="날짜 선택"><h2></h2><svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="1" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 10h18M8 3v4M16 3v4" stroke="currentColor" stroke-width="2"/></svg></button>
<input type="date" class="bz-dpick" min="{biz[0]["date"]}" max="{biz[-1]["date"]}" value="{biz[-1]["date"]}" aria-label="날짜 선택"><span></span></div>
<button type="button" class="bz-arrow" data-go="1" aria-label="다음 호">›</button></div>
<p class="bz-dmsg" hidden></p>
{panes}</section>"""


def dash_html(key, title):
    return f"""<section class="bz-dash" data-dash="{key}">
<div class="bz-dash-top"><h2>{'사업 인텔리전스 현황판' if key == 'ALL' else E(title) + ' 현황판'}</h2>
<div class="bz-period" role="group" aria-label="기간"><button type="button" data-p="15">15일</button><button type="button" data-p="30" class="on">30일</button><button type="button" data-p="90">90일</button></div></div>
<div class="ngrid bz-kpi"></div>
<div class="bz-dgrid"><div class="bz-box"><h3 class="bz-ch-t"></h3><div class="bz-chart"></div></div><div class="bz-box"><h3 class="bz-li-t"></h3><ol class="bz-dlist"></ol></div></div>
<div class="bz-trend"><h3>최근 <b class="bz-pn">30</b>일 시그널 분석</h3><ul></ul><small></small></div>
</section>"""


def dash_payload(biz, all_items, root):
    try:
        trend = json.load(open(os.path.join(root, "data", "meta", "biz_trend.json"), encoding="utf-8"))
    except Exception:
        trend = {}
    items = [{"d": it["idate"], "k": it["key"], "s": it["score"], "h": it["headline"], "id": it["id"], "t": it["theme"],
              "o": it["opportunity"], "g": it["opp_detail"].get("target", "")} for it in all_items]
    data = {"items": items, "themes": [[k, t] for k, t, _ in BIZ_THEMES], "trend": trend}
    return "<script>var BZ=" + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + ";</script>"


DASH_JS = ""  # 호 넘기기·?date= 는 assets/site.js


# ── 잠재 기회 보드 ─────────────────────────────────────────────
# 상태·담당자·메모·우선순위·다음 확인일은 Notion "사업 인텔리전스 아카이브"에서 관리하고,
# 사업 인텔리전스 작업이 매일 data/meta/opps.json 으로 내려받는다(사이트는 보기 전용).
OPP_STATUS = ["검토 필요", "검토 중", "추진", "보류", "종료"]
OPP_PRIO = {"상": 0, "중": 1, "하": 2}
NOTION_BIZ_DB = "https://app.notion.com/p/4281d8490b5781cda000ea0d257ef97c"


def load_opps(root):
    p = os.path.join(root, "data", "meta", "opps.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def opp_state(it, O):
    st = dict((O.get("items") or {}).get(it["id"], {}))
    if st.get("status") not in OPP_STATUS:
        st["status"] = "검토 필요"
    return st


def opp_card(it, st, today, R):
    od = it.get("opp_detail") or {}
    pr = st.get("priority", "")
    nx = st.get("next", "")
    due = " due" if nx and nx <= today and st["status"] not in ("종료",) else ""
    meta = [f'<span class="bz-theme">{E(it["theme"])}</span>']
    if pr:
        meta.append(f'<span class="op-pr p{OPP_PRIO.get(pr, 2)}">우선순위 {E(pr)}</span>')
    if st.get("owner"):
        meta.append(f'<span class="op-who">담당 {E(st["owner"])}</span>')
    if nx:
        meta.append(f'<span class="op-next{due}">다음 확인 {E(nx[5:].replace("-", "/"))}</span>')
    det = "".join(f"<dt>{lab}</dt><dd>{E(od[k])}</dd>" for k, lab in OPP_LABELS if od.get(k))
    hay = " ".join([it["theme"], it["headline"], it.get("opportunity", ""), st.get("owner", ""), st.get("memo", "")] + [str(v) for v in od.values()]).lower()
    return (f'<li class="op-card" data-st="{E(st["status"])}" data-key="{E(it["key"])}" data-q="{E(hay)}">'
            f'<div class="bz-meta">{"".join(meta)}</div>'
            f'<h3>{E(it.get("opportunity") or it["headline"])}</h3>'
            f'<p class="op-src"><a href="{R}{apath(it["id"])}">{E(it["headline"])}</a> · {E(it["idate"][5:].replace("-", "/"))}</p>'
            + (f'<details><summary>기회 상세</summary><dl class="op-dl">{det}</dl></details>' if det else "")
            + (f'<p class="op-memo"><b>메모</b> {E(st["memo"])}</p>' if st.get("memo") else "")
            + (f'<a class="op-edit" href="{E(st["notion"])}" target="_blank" rel="noopener">Notion에서 수정 ›</a>' if st.get("notion") else "")
            + "</li>")


OPP_JS = ""  # assets/site.js


def load_themes(root):
    p = os.path.join(root, "data", "meta", "themes.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def theme_metrics(t, byid, C, today):
    """근거 시그널로 판정 지표 계산: 서로 다른 날짜 수, 주체 사업자 수, 기간, 국내/해외, 단계, 강도."""
    import datetime as _dt
    sig = [byid[i] for i in t.get("signals", []) if i in byid]
    sig.sort(key=lambda x: x["idate"])
    td = _dt.date.fromisoformat(today)
    win = [x for x in sig if (td - _dt.date.fromisoformat(x["idate"])).days < C["window_days"]]
    prev = [x for x in sig if C["window_days"] <= (td - _dt.date.fromisoformat(x["idate"])).days < 2 * C["window_days"]]
    dates = sorted({x["idate"] for x in win})
    mains = set()
    dom = ovs = 0
    for x in win:
        ps = [p for p in x["players"] if p.get("role") == "주체"] or x["players"][:1]
        for p in ps:
            mains.add(p["name"])
        if ps:
            if ps[0].get("country") == "한국":
                dom += 1
            else:
                ovs += 1
    span = (_dt.date.fromisoformat(dates[-1]) - _dt.date.fromisoformat(dates[0])).days if dates else 0
    ok = {"dates": len(dates) >= C["dates"], "players": len(mains) >= C["players"], "span": span >= C["span_days"]}
    last = sig[-1]["idate"] if sig else ""
    if not sig or (td - _dt.date.fromisoformat(last)).days >= C["fade_days"]:
        stage = "약화"
    elif all(ok.values()):
        stage = "확인된 흐름"
    elif (td - _dt.date.fromisoformat(last)).days >= C.get("watch_expire_days", 30):
        stage = "보관"  # 관찰 단계에서 30일간 새 시그널 없음
    else:
        stage = "관찰"
    if not prev:
        trend = "신규"
    elif len(win) > len(prev):
        trend = "강해짐"
    elif len(win) < len(prev):
        trend = "약해짐"
    else:
        trend = "유지"
    secs = []
    for x in sig:
        if x["theme"] not in secs:
            secs.append(x["theme"])
    return dict(sig=sig, ndates=len(dates), nplayers=len(mains), mains=sorted(mains), span=span, ok=ok, stage=stage,
                trend=trend, dom=dom, ovs=ovs, secs=secs, first=sig[0]["idate"] if sig else "", last=last)


def sig_row(x, O, R):
    st = opp_state(x, O)
    extra = []
    if st["status"] != "검토 필요":
        extra.append(f'<span class="op-st">{E(st["status"])}</span>')
    if st.get("owner"):
        extra.append(f'<span class="op-who">담당 {E(st["owner"])}</span>')
    memo = f'<p class="op-memo"><b>메모</b> {E(st["memo"])}</p>' if st.get("memo") else ""
    return (f'<li><span class="d">{E(x["idate"][5:].replace("-", "/"))}</span><div>'
            f'<a href="{R}{apath(x["id"])}">{E(x["headline"])}</a>'
            f'<p class="op-opp"><span class="bz-theme">{E(x["theme"])}</span>{E(x.get("opportunity", ""))}{"".join(extra)}</p>{memo}</div></li>')


def tcard(t, m, O, C, R, open_=False):
    chips = [
        (m["ok"]["dates"], f'날짜 {m["ndates"]}/{C["dates"]}'),
        (m["ok"]["players"], f'사업자 {m["nplayers"]}/{C["players"]}'),
        (m["ok"]["span"], f'기간 {m["span"]}/{C["span_days"]}일'),
    ]
    prog = "".join(f'<span class="th-c{" ok" if ok else ""}">{"✓ " if ok else ""}{E(lab)}</span>' for ok, lab in chips)
    trend_cls = {"강해짐": "up", "약해짐": "down"}.get(m["trend"], "")
    ev = t.get("eval") or {}
    evh = ""
    if ev:
        evh = '<dl class="th-ev">' + "".join(f"<dt>{k}</dt><dd>{E(ev[k])}</dd>" for k in ("적합도", "영향", "난이도", "시급성") if ev.get(k)) + "</dl>"
    memo = t.get("memo") or {}
    memoh = ""
    if memo:
        memoh = '<details class="th-memo"><summary>검토 메모</summary><dl>' + "".join(
            f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in memo.items() if v) + "</dl></details>"
    sigs = "".join(sig_row(x, O, R) for x in reversed(m["sig"]))
    return (f'<article class="th-card" id="t-{E(t["id"])}">'
            f'<div class="bz-meta"><span class="th-tr {trend_cls}">{E(m["trend"])}</span>{"".join("<span class=bz-theme>" + E(s_) + "</span>" for s_ in m["secs"])}</div>'
            f'<h3>{E(t["name"])}</h3><p class="th-sum">{E(t.get("summary", ""))}</p>'
            f'<p class="th-stat">시그널 {len(m["sig"])}건 · 주체 사업자 {m["nplayers"]}곳 · 해외 {m["ovs"]} / 국내 {m["dom"]} · {E(m["first"][5:].replace("-", "/"))}~{E(m["last"][5:].replace("-", "/"))}</p>'
            f'<div class="th-prog" aria-label="확인된 흐름 기준 진행도">{prog}</div>{evh}{memoh}'
            f'<details class="th-sigs"{" open" if open_ else ""}><summary>근거 시그널 {len(m["sig"])}건</summary><ul class="th-list">{sigs}</ul></details>'
            f'</article>')


def build_opps(B, all_items, tabs_def, counts, nplayers, L):
    """기회 보드 = 기회 테마 보드. data/meta/themes.json(주 1회 판정)을 바탕으로 그린다."""
    O = load_opps(B.ROOT)
    T = load_themes(B.ROOT)
    C = dict(dates=3, players=2, span_days=14, window_days=30, fade_days=45, watch_expire_days=30, watch_show=6)
    C.update(T.get("criteria") or {})
    today = T.get("updated") or __import__("datetime").date.today().isoformat()
    byid = {it["id"]: it for it in all_items}
    rows = [(t, theme_metrics(t, byid, C, today)) for t in T.get("themes", [])]
    names = {t["id"]: t["name"] for t, _ in rows}
    conf = [r for r in rows if r[1]["stage"] == "확인된 흐름"]
    watch = [r for r in rows if r[1]["stage"] == "관찰"]
    fade = [r for r in rows if r[1]["stage"] == "약화"]
    keep = [r for r in rows if r[1]["stage"] == "보관"]
    key = lambda r: (-sum(r[1]["ok"].values()), -len(r[1]["sig"]), r[1]["last"])
    conf.sort(key=lambda r: (-len(r[1]["sig"]), r[1]["last"]))
    watch.sort(key=key)
    R = "../"
    # 월간 변화
    mon = T.get("monthly", [])
    def mblock(mm, latest):
        y, mo = mm["month"].split("-")
        parts = []
        for k, lab in (("new_confirmed", "새로 확인된 흐름"), ("stronger", "강해진 테마"), ("weaker", "약해진 테마"), ("new_watch", "새로 관찰 시작")):
            ids = mm.get(k) or []
            parts.append(f'<div><dt>{lab} <b>{len(ids)}</b></dt><dd>{"".join("<a href=#t-" + E(i) + ">" + E(names.get(i, i)) + "</a>" for i in ids) or "<span class=th-none>없음</span>"}</dd></div>')
        body = f'<p>{E(mm.get("note", ""))}</p><dl class="th-mon">{"".join(parts)}</dl>'
        title = f'{int(y)}년 {int(mo)}월'
        return (f'<div class="th-month"><h3>{title}</h3>{body}</div>' if latest else
                f'<details class="th-month"><summary>{title}</summary>{body}</details>')
    monh = ""
    if mon:
        mon = sorted(mon, key=lambda x: x["month"], reverse=True)
        monh = '<section class="th-sec"><h2>월간 변화</h2>' + mblock(mon[0], True) + "".join(mblock(x, False) for x in mon[1:]) + "</section>"
    if conf:
        confh = '<div class="th-grid">' + "".join(tcard(t, m, O, C, R) for t, m in conf) + "</div>"
    else:
        near = watch[0] if watch else None
        hint = ""
        if near:
            miss = ", ".join(lab for ok, lab in ((near[1]["ok"]["dates"], "날짜"), (near[1]["ok"]["players"], "사업자"), (near[1]["ok"]["span"], "기간")) if not ok)
            hint = f' 가장 가까운 테마는 <a href="#t-{E(near[0]["id"])}">{E(near[0]["name"])}</a>입니다(남은 조건: {miss}).'
        confh = f'<p class="empty-msg">아직 기준을 넘은 테마가 없습니다.{hint}</p>'
    nshow = int(C.get("watch_show", 6))
    if watch:
        watchh = '<div class="th-grid">' + "".join(tcard(t, m, O, C, R) for t, m in watch[:nshow]) + "</div>"
        if len(watch) > nshow:
            watchh += ('<details class="th-more"><summary>관찰 중 더 보기 <span>' + str(len(watch) - nshow) + '</span></summary><div class="th-grid">' +
                       "".join(tcard(t, m, O, C, R) for t, m in watch[nshow:]) + "</div></details>")
    else:
        watchh = '<p class="empty-msg">관찰 중인 테마가 없습니다.</p>'
    fadeh = ('<details class="th-sec th-fold"><summary>약화 <span>' + str(len(fade)) + '</span> <small>확인된 흐름 이후 45일간 새 시그널 없음</small></summary><div class="th-grid">' +
             "".join(tcard(t, m, O, C, R) for t, m in fade) + "</div></details>") if fade else ""
    keeph = ('<details class="th-sec th-fold"><summary>보관 <span>' + str(len(keep)) + '</span> <small>관찰 중 30일간 새 시그널 없음</small></summary><div class="th-grid">' +
             "".join(tcard(t, m, O, C, R) for t, m in keep) + "</div></details>") if keep else ""
    un = [byid[i] for i in T.get("unassigned", []) if i in byid]
    assigned = {i for t, _ in rows for i in t.get("signals", [])}
    un += [it for it in all_items if it["id"] not in assigned and it["id"] not in T.get("unassigned", []) and it["idate"] > (T.get("updated") or "")]
    unh = ('<details class="th-sec th-fold"><summary>아직 묶이지 않은 시그널 <span>' + str(len(un)) + '</span></summary><ul class="th-list">' +
           "".join(sig_row(x, O, R) for x in sorted(un, key=lambda x: x["idate"], reverse=True)) + "</ul></details>") if un else ""
    crit = f'30일 안에 서로 다른 날짜 {C["dates"]}건 이상 · 주체 사업자 {C["players"]}곳 이상 · 첫·마지막 시그널 간격 {C["span_days"]}일 이상'
    out = B.head(f"기회 보드 · 사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
{tab_bar(tabs_def, "../", "opps", counts, nplayers, len(conf) + len(watch))}
<div class="th-board">
<p class="th-head">여러 날 반복해서 관찰된 사업 시그널을 기회 테마로 묶어 매주 월요일 판정합니다.{(" <span class=op-upd>마지막 판정 " + E(T["updated"]) + "</span>") if T.get("updated") else ""}</p>
{monh}
<section class="th-sec"><h2>확인된 흐름 <span>{len(conf)}</span></h2><p class="th-crit">기준: {crit}</p>{confh}</section>
<section class="th-sec"><h2>관찰 중 <span>{len(watch)}</span></h2>{watchh}</section>
{fadeh}
{keeph}
{unh}
</div>
""" + B.footer()
    B.write("biz/opportunities.html", out)
    return len(conf) + len(watch)

def build_biz(B, issues_daily, arts):
    """B: build 모듈(head/header/footer/write/kdate/md/short 등 재사용)."""
    root = B.ROOT
    biz = load_biz(root)
    L = issues_daily[-1]
    chips = "".join(f'<a href="{{R}}biz/{s}.html">{E(t)}</a>' for _, t, s in BIZ_THEMES)

    # 탭 + 목록 페이지 (전체 = biz/index.html, 부문별 = biz/<slug>.html)
    all_items = sorted(sorted([it for d in biz for it in d["items"]], key=lambda x: x["id"]), key=lambda x: x["idate"], reverse=True)
    tabs_def = [("ALL", "전체", "index")] + [(k, t, s) for k, t, s in BIZ_THEMES]
    players = build_players(all_items)
    counts = {k2: (len(all_items) if k2 == "ALL" else sum(1 for x in all_items if x["key"] == k2)) for k2, _, _ in tabs_def}
    nopen = build_opps(B, all_items, tabs_def, counts, len(players), L)
    for key, title, slug in tabs_def:
        its = all_items if key == "ALL" else [it for it in all_items if it["key"] == key]
        tabs = tab_bar(tabs_def, "../", slug, counts, len(players), nopen)
        rows = "".join(list_row(it, B, key == "ALL") for it in its)
        lead = issue_carousel(biz, B) if key == "ALL" and biz else ""
        out = B.head(f"{'' if key == 'ALL' else title + ' · '}사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
{tabs}
{lead}
{"" if key == "ALL" else LIST_TPL.format(rows=rows, ph=E(title), extra="", empty="" if its else "<p class=empty-msg>아직 분석이 없습니다.</p>")}
""" + (DASH_JS if key == "ALL" else LIST_JS) + B.footer()
        B.write(f"biz/{slug}.html", out)

    # 사업자 목록 + 사업자별 페이지
    prow = []
    for e in players:
        secs = []
        for h, _ in e["hits"]:
            if h["theme"] not in secs:
                secs.append(h["theme"])
        hay = " ".join([e["name"], e["country"]] + secs + [h["headline"] for h, _ in e["hits"]]).lower()
        prow.append(f'<li data-q="{E(hay)}" data-n="{len(e["hits"])}" data-last="{e["hits"][0][0]["idate"]}" data-name="{E(e["name"].lower())}"'
                    f' data-themes="{E("|".join(secs))}" data-country="{E(e["country"])}"><span class="d bz-cnt"><b>{len(e["hits"])}</b>건 언급</span><div>'
                    f'<div class="bz-meta">{"".join("<span class=bz-theme>" + E(t) + "</span>" for t in secs)}</div>'
                    f'<h3><a class="t" href="players/{e["slug"]}.html">{E(e["name"])}</a> <small class="bz-pc">{E(e["country"])}</small></h3>'
                    f'<p>최근 {B.short(e["hits"][0][0]["idate"])} · {E(e["hits"][0][0]["headline"])}</p></div></li>')
    countries = sorted({e["country"] for e in players if e["country"]}, key=lambda c: (c != "한국", c))
    pextra = ('<label class="bz-size">부문 <select data-theme aria-label="부문"><option value="">전체</option>'
              + "".join(f'<option>{E(t)}</option>' for _, t, _ in BIZ_THEMES) + '</select></label>'
              '<label class="bz-size">국가 <select data-country aria-label="국가"><option value="">전체</option>'
              + "".join(f'<option>{E(c)}</option>' for c in countries) + '</select></label>'
              '<label class="bz-size">정렬 <select data-sort aria-label="정렬"><option value="n">언급 많은 순</option>'
              '<option value="last">최근 언급 순</option><option value="name">이름순</option></select></label>')
    out = B.head(f"사업자 · 사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
{tab_bar(tabs_def, "../", "players", counts, len(players), nopen)}
<div class="page-head bz-phead"><h1>사업자</h1><p>사업 인텔리전스에 등장한 사업자 {len(players)}곳 · 이름·국가·부문·관련 분석 제목으로 찾을 수 있습니다</p></div>
{LIST_TPL.format(rows="".join(prow), ph="사업자", extra=pextra, empty="" if players else "<p class=empty-msg>아직 등장한 사업자가 없습니다.</p>")}
""" + LIST_JS + B.footer()
    B.write("biz/players.html", out)
    for e in players:
        R2 = "../../"
        secs = []
        for h, _ in e["hits"]:
            if h["theme"] not in secs:
                secs.append(h["theme"])
        tl = []
        for h, role in e["hits"]:
            case = next((c for c in h["cases"] if e["name"] in c.get("who", "")), None)
            what = case["what"] if case else summary_of(h)
            tl.append(f'<li><span class="d">{B.short(h["idate"])}</span><div><div class="bz-meta"><span class="bz-theme">{E(h["theme"])}</span>'
                      f'{"<span class=bz-role>" + E(role) + "</span>" if role else ""}<span class="bz-star">{stars(h["score"])}</span></div>'
                      f'<h3><a class="t" href="{R2}{apath(h["id"])}">{E(h["headline"])}</a></h3><p>{E(what)}</p>'
                      f'{"<p class=bz-opp><b>잠재 기회</b>" + E(h["opportunity"]) + "</p>" if h["opportunity"] else ""}</div></li>')
        out = B.head(f"{e['name']} · 사업자 · 사업 인텔리전스 · {B.SITE_NAME}", R2) + B.header(R2, L, "biz") + f"""
{tab_bar(tabs_def, R2, "players")}
<div class="bz-phead"><h1>{E(e['name'])}</h1><p>{E(e['country'])}{" · " if e['country'] else ""}{E(" · ".join(secs))} · 언급 {len(e['hits'])}건</p></div>
<section class="bz-list-wrap"><ul class="bz-list bz-tl">{"".join(tl)}</ul></section>
<p class="bz-back"><a href="../players.html">‹ 사업자 목록</a></p>
""" + B.footer()
        B.write(f"biz/players/{e['slug']}.html", out)


    # 상세 페이지
    amap = {x["id"]: x for x in all_items}
    back = {}
    for x in all_items:
        for f in x.get("follows", []):
            back.setdefault(f, []).append(x["id"])
    for d in biz:
        for it in d["items"]:
            R = "../../../"
            chain_src = dict(id=it["id"], follows=it["follows"])
            chain = B.story_chain(chain_src | {"date": it["idate"], "idate": it["idate"]},
                                  {k: v | {"title": v["headline"], "date": v["idate"]} for k, v in amap.items()}, back)
            story = B.story_html({"id": it["id"]}, chain)
            share_src = {"id": it["id"], "title": it["headline"], "points": [summary_of(it)]}
            market = "".join(f"<p>{E(p)}</p>" for p in it["market"] if p)
            imp = "".join(f"<li>{E(p)}</li>" for p in it["implications"] if p)
            imp = f'<h2 class="imp">시사점</h2><ol class="bz-imp">{imp}</ol>' if imp else ""
            cases = "".join(
                f'<li>{"<b>" + link_players(c["who"], it["players"], R) + "</b> " if c.get("who") else ""}{E(c.get("what", ""))}'
                f'{" <a class=src href=" + chr(34) + E(c["url"]) + chr(34) + ">" + E(c.get("name") or "출처") + "</a>" if c.get("url") else ""}</li>'
                for c in it["cases"])
            cases = f'<h2 class="imp">사례</h2><ul class="bz-cases">{cases}</ul>' if cases else ""
            od = it["opp_detail"]
            rows = "".join(f'<dt>{lab}</dt><dd>{E(od[k])}</dd>' for k, lab in OPP_LABELS if od.get(k))
            opp = (f'<div class="bz-oppbox"><b>SK텔링크 잠재 기회</b><p class="bz-opp-t">{E(it["opportunity"])}</p>'
                   f'{"<dl>" + rows + "</dl>" if rows else ""}</div>') if it["opportunity"] else ""
            srcs = "".join(f'<li><a href="{E(s["url"])}">{E(s["name"])}</a></li>' for s in it["sources"])
            refs = "".join(f'<li><a href="{E(r["url"])}">{E(r["title"])}</a> <small>{E(r.get("name", ""))}</small>'
                           f'{"<p>" + E(r["note"]) + "</p>" if r.get("note") else ""}</li>' for r in it["refs"])
            refs = f'<div class="srcs bz-refs"><h2>함께 볼 뉴스</h2><ul>{refs}</ul></div>' if refs else ""
            others = "".join(f'<li><a href="{R}{apath(x["id"])}"{" aria-current=page" if x["id"] == it["id"] else ""}>'
                             f'<span><span class="t">{E(x["headline"])}</span><small>{E(x["theme"])} · {stars(x["score"])}</small></span></a></li>' for x in d["items"])
            ps = sorted(it["players"], key=lambda x: ROLE_ORDER.get(x.get("role", ""), 3))
            pbox = ('<section class="side-box"><h2>이 분석에 등장한 사업자 <a href="' + R + 'biz/players.html">전체 ›</a></h2><ul class="bz-pside">' +
                    "".join(f'<li><a href="{R}biz/players/{pslug(x["name"])}.html">{E(x["name"])}</a><small>{E(x.get("role", ""))}'
                            f'{" · " + E(x["country"]) if x.get("country") else ""}</small></li>' for x in ps) + '</ul></section>') if ps else ""
            out = B.head(f"{it['headline']} · 사업 인텔리전스 · {B.SITE_NAME}", R) + B.header(R, L, "biz") + f"""
{tab_bar(tabs_def, R, it["slug"])}
<header class="post-head">
<span class="kick">사업 인텔리전스 · {E(it['theme'])} · 중요도 <span class="bz-star">{stars(it['score'])}</span></span>
<h1>{E(it['headline'])}</h1>
<div class="post-meta"><span class="meta">{E(B.kdate(it['idate']))} · <a class="u" href="{R}biz/index.html?date={it['idate']}">이 호 전체 보기</a></span><div class="pm-act">{B.bm_btn({"id": it["id"], "title": it["headline"], "sec": "사업 인텔리전스 · " + it["theme"], "date": it["idate"]})}{B.share_bar(share_src, "icons")}</div></div>
</header>
<div class="post-grid">
<div>
<article class="post" data-aid="{it['id']}">
<div class="prose"><h2 class="subt">시장 분석</h2>{market}{imp}{cases}</div>
{opp}
{B.like_html(it['id'])}
{story}
<div class="srcs"><h2>원 출처</h2><ul>{srcs}</ul></div>
{refs}
<div class="share-end"><span>이 소식을 공유하기</span>{B.share_bar(share_src, "end")}</div>
</article>
</div>
<aside class="post-side" aria-label="함께 볼 분석">
<section class="side-box"><h2>이 호의 사업 인텔리전스 <a href="{R}biz/index.html?date={it['idate']}">전체 ›</a></h2><ul>{others}</ul></section>
{pbox}
</aside>
</div>
""" + B.footer()
            B.write(f"{apath(it['id'])}", out)
    return biz, all_items


def home_block(biz):
    """홈 화면용 사업 인텔리전스 블록 (최신 호)."""
    if not biz:
        return ""
    d = biz[-1]
    rows = "".join(f'<li><a href="{apath(it["id"])}"><span class="bz-theme">{E(it["theme"])}</span>'
                   f'<span class="t">{E(it["headline"])}</span><span class="bz-star">{stars(it["score"])}</span></a></li>' for it in d["items"])
    return (f'<div class="label"><h2>사업 인텔리전스</h2><span>{E(d["date"][5:].replace("-", "/"))} · <a href="biz/index.html">전체 보기 ›</a></span></div>'
            f'<ul class="bz-home">{rows}</ul>')


def search_entries(all_items, short):
    """검색 인덱스용(가벼운 필드만): m = 요약 한 줄 + 잠재 기회, p = 등장 사업자."""
    return [{"id": it["id"], "t": it["headline"], "s": it["theme"], "y": "사업 인텔리전스", "d": short(it["idate"]), "r": "",
             "m": (summary_of(it) + (" · 잠재 기회: " + it["opportunity"] if it["opportunity"] else ""))[:180],
             "p": " ".join(canon(x["name"]) for x in it["players"])} for it in all_items]
