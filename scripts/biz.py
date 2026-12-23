"""Global Business Trend 페이지 빌드.

data/biz/YYYY-MM-DD.json 을 읽어
  - biz/index.html            최신 호 + 지난 호 (biz/index.html?date=YYYY-MM-DD 로 특정 호를 연다; 호별 페이지는 만들지 않음)
  - biz/<부문>.html           부문별 모아보기
  - articles/YYYY/MM/YYYY-MM-DD-5N.html  분석 상세 (N = 부문 순서 1~5)
를 만든다. 스키마는 README.md "Global Business Trend" 절 참고.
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
    ("THREAT_SIGNAL", "위협 시그널", "threat"),  # 2026-12-22 사용자 요청: 우리 사업을 잠식할 수 있는 변화
]
# 신사업·위협 시그널은 렌즈(data/meta/lenses.json)로 변화를 찾고, 사실·발상(방어 방안)·확인할 것을 나눠 보여 준다.
LENS_KEYS = ("EMERGING_OPPORTUNITY", "THREAT_SIGNAL")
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
                   "eco_secure_sim": "특수 SIM(친환경·보안·PQC)", "mobile_wallet": "모바일 지갑·결제",
                   "card_maker": "SIM·카드 제조사 동향(수주·공장·제품)", "card_os": "SIM/카드 O/S·보안칩·IoT SIM 공급",
                   "afc_ticketing": "교통 요금징수(AFC)·티켓팅 사업", "payment_id_card": "결제·신분·출입 카드 신상품",
                   "event_ticket": "공연·관람 티켓 디지털화", "travel_esim": "여행 eSIM"},
    "EMERGING_OPPORTUNITY": {"embedded_connectivity": "비통신 플랫폼·기기 내장 통신", "telco_finance": "통신+금융",
                             "satellite_vertical": "위성 신규 업종", "network_quality": "네트워크 품질 등급·슬라이싱",
                             "inbound_alliance": "방한객 혜택 연합", "digital_identity": "디지털 신원·여행증명",
                             "anti_scam": "사기 방지 서비스", "ai_service": "AI 신규 서비스",
                             "telco_nontelco": "해외 통신사의 비통신 신사업", "ai_telco_service": "AI로 바뀌는 통신 서비스",
                             "adjacent_industry": "인접 산업(결제·모빌리티·여행·IoT) 새 사업 모델",
                             "agent_identity": "AI 에이전트 인증·결제 검증", "ai_security": "AI 보안",
                             "public_safety": "공공안전·특수 통신", "new_need": "기술·산업 변화가 만드는 새 필요", "travel_esim": "여행 eSIM"},
    "THREAT_SIGNAL": {"sim_demand": "SIM 물량 감소(eSIM·iSIM·무SIM)", "voice_sms_substitution": "국제전화·SMS 대체(메신저·RCS·AI)",
                      "fraud_security": "사기·보안 사고", "wholesale_pressure": "도매가·정산·수익성 압박",
                      "new_entrant": "신규 경쟁자 진입(빅테크·플랫폼·위성 D2D)", "regulation_burden": "규제 부담·의무 강화",
                      "supply_chain": "공급망·지정학 리스크", "tech_shift": "기술 전환에 따른 수요 이탈", "travel_esim": "여행 eSIM"},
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
                      opp_detail={k: (biz_name(v) if k == "target" else v) for k, v in (it.get("opp_detail", {}) or {}).items()},
                      players=[x for x in it.get("players", []) if isinstance(x, dict) and x.get("name")],
                      sources=it.get("sources", []), refs=it.get("refs", []), follows=it.get("follows", []),
                      lens=it.get("lens", ""), ideas=[x for x in (it.get("ideas") or []) if x], checks=[x for x in (it.get("checks") or []) if x],
                      impact=it.get("impact", ""), affected=[biz_name(a) for a in (it.get("affected") or [])])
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


def opp_label(it):
    return "대응 방향" if it.get("key") == "THREAT_SIGNAL" else "잠재 기회"


def lens_chip(it):
    return f'<span class="bz-lens">렌즈 · {E(it["lens"])}</span>' if it.get("lens") else ""


def theme_card(it, R):
    opp = f'<p class="bz-opp"><b>{opp_label(it)}</b>{E(it["opportunity"])}</p>' if it["opportunity"] else ""
    thr = " bz-card-threat" if it.get("key") == "THREAT_SIGNAL" else ""
    return (f'<article class="bz-card{thr}"><div class="bz-top"><span class="bz-theme">{E(it["theme"])}</span>{lens_chip(it)}'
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
                         f'<p class="bz-sum">오늘은 주목할만한 시그널을 찾지 못했습니다.</p></article>')
    return signal_box(d["items"], R) + f'<div class="bz-grid">{"".join(cards)}</div>'


def list_row(it, B, show_theme):
    hay = " ".join([it["headline"], it["theme"], it.get("lens", ""), it.get("impact", ""), summary_of(it), it["opportunity"], case_text(it)] + it["implications"] + it.get("ideas", [])
                   + [str(v) for v in it["opp_detail"].values()]).lower()
    opp = f'<p class="bz-opp"><b>{opp_label(it)}</b>{E(it["opportunity"])}</p>' if it["opportunity"] else ""
    return (f'<li data-q="{E(hay)}"><span class="d">{B.short(it["idate"])}</span><div>'
            f'<div class="bz-meta">{"<span class=bz-theme>" + E(it["theme"]) + "</span>" if show_theme else ""}{lens_chip(it)}'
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
          f'{" aria-current=page" if active == "opps" else ""}>기회·위협 보드{"<span>" + str(nopen) + "</span>" if nopen is not None else ""}</a>')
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
<div class="bz-dash-top"><h2>{'Global Business Trend 현황판' if key == 'ALL' else E(title) + ' 현황판'}</h2>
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


# ── 잠재 기회·위협 보드 ─────────────────────────────────────────────
# 상태·담당자·메모·우선순위·다음 확인일은 Notion "Global Business Trend 아카이브"에서 관리하고,
# Global Business Trend 작업이 매일 data/meta/opps.json 으로 내려받는다(사이트는 보기 전용).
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


HYP_VERDICTS = [("추진 검토", "go"), ("현실화 중", "risk"), ("더 지켜봄", "watch"), ("검증 전", "new"), ("기각", "no")]
# 위협 가설(kind "위협", 2026-12-22 사용자 요청)은 '현실화 중 / 더 지켜봄 / 검증 전 / 기각'으로 판정한다.
OPP_ORDER = ["추진 검토", "더 지켜봄", "검증 전", "기각"]
THREAT_ORDER = ["현실화 중", "더 지켜봄", "검증 전", "기각"]


def is_threat(h):
    return h.get("kind") == "위협"
HYP_TARGETS = ["로밍·eSIM", "국제전화", "위성", "MVNO", "Smart Card"]


def load_hyps(root):
    """data/meta/hypotheses.json (기회 가설 보드). 구조는 docs/opportunity-hypotheses.md."""
    p = os.path.join(root, "data", "meta", "hypotheses.json")
    H = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    for h in H.get("hypotheses", []):
        h["target"] = biz_name(h.get("target", ""))
        h["biz"] = [biz_name(b) for b in (h.get("biz") or [])]
    return H


# 우리 사업 표기: '알뜰폰'이 아니라 'MVNO' (사용자 요청, 2026-12-23)
BIZ_NAME = {"알뜰폰": "MVNO"}


def biz_name(x):
    return BIZ_NAME.get(x, x)


def _md(d):
    return d[5:].replace("-", "/") if d else ""


def _src(x):
    u, n = x.get("url", ""), x.get("name", "")
    return f' <a class="hv-src" href="{E(u)}" target="_blank" rel="noopener">{E(n or "출처")}</a>' if u else ""


def sig_row(x, O, R):
    st = opp_state(x, O)
    extra = []
    if st["status"] != "검토 필요":
        extra.append(f'<span class="op-st">{E(st["status"])}</span>')
    if st.get("owner"):
        extra.append(f'<span class="op-who">담당 {E(st["owner"])}</span>')
    memo = f'<p class="op-memo"><b>메모</b> {E(st["memo"])}</p>' if st.get("memo") else ""
    return (f'<li><span class="d">{E(_md(x["idate"]))}</span><div>'
            f'<a href="{R}{apath(x["id"])}">{E(x["headline"])}</a>'
            f'<p class="op-opp"><span class="bz-theme">{E(x["theme"])}</span>{E(x.get("opportunity", ""))}{"".join(extra)}</p>{memo}</div></li>')


def sig_card(x, O, R):
    """가설 보고서의 '우리 리포트에서 본 사례' 카드."""
    st = opp_state(x, O)
    extra = ""
    if st["status"] != "검토 필요":
        extra += f'<span class="op-st">{E(st["status"])}</span>'
    if st.get("owner"):
        extra += f'<span class="op-who">담당 {E(st["owner"])}</span>'
    return (f'<li class="hr-sc"><a href="{R}{apath(x["id"])}">'
            f'<span class="hr-sc-top"><span class="bz-theme">{E(x["theme"])}</span><span class="d">{E(x["idate"].replace("-", "."))}</span></span>'
            f'<strong>{E(x["headline"])}</strong>'
            + (f'<span class="hr-sc-opp"><b>잠재 기회</b> {E(x.get("opportunity", ""))}</span>' if x.get("opportunity") else "")
            + (f'<span class="hr-sc-st">{extra}</span>' if extra else "")
            + '</a></li>')


def hyp_progress(sigs, O):
    """가설에 연결된 분석들의 Notion 진행 상태 요약."""
    cnt, owners, nxt = {}, [], []
    for x in sigs:
        st = opp_state(x, O)
        cnt[st["status"]] = cnt.get(st["status"], 0) + 1
        if st.get("owner") and st["owner"] not in owners:
            owners.append(st["owner"])
        if st.get("next") and st["status"] != "종료":
            nxt.append(st["next"])
    parts = [f'{k} {cnt[k]}' for k in OPP_STATUS if cnt.get(k) and k != "검토 필요"]
    if owners:
        parts.append("담당 " + "·".join(owners))
    if nxt:
        parts.append("다음 확인 " + _md(min(nxt)))
    return " · ".join(parts)


def _verdict(h):
    v = h.get("verdict") or "검증 전"
    return v, dict(HYP_VERDICTS).get(v, "new")


def _chg_badge(h):
    """최근 7일 안에 판정이 바뀌었으면 '12/14 더 지켜봄 → 추진 검토' 표시."""
    import datetime as _dt
    hist = h.get("history") or []
    if not hist:
        return ""
    last = hist[-1]
    if last.get("date", "") <= (_dt.date.today() - _dt.timedelta(days=7)).isoformat():
        return ""
    prev = hist[-2]["verdict"] if len(hist) > 1 else ""
    if prev == "검증 전":
        txt = "첫 판정"
    elif prev and prev != last.get("verdict"):
        txt = f'{prev} → {last.get("verdict", "")}'
    else:
        txt = "판정 갱신"
    return f'<span class="hv-chg">{E(_md(last["date"]))} {E(txt)}</span>'


def hyp_url(hid):
    return f"biz/hypotheses/{hid}.html"


def _rel_line(h):
    """카드의 '우리 사업' 한 줄: 기존 사업 / 미보유 분야 + 관련 사업. 위협 가설은 '위협 대상'."""
    fit, biz = h.get("fit", ""), "·".join(h.get("biz") or [])
    if is_threat(h):
        return f'<p class="hv-rel hv-rel-risk"><b>위협 대상</b> {E(biz or "-")}</p>' if biz else ""
    if not fit:
        return ""
    txt = f"{fit} · {biz}" if fit == "기존 사업" else f"{fit} · 영향: {biz}"
    return f'<p class="hv-rel hv-rel-{"own" if fit == "기존 사업" else "new"}"><b>우리 사업</b> {E(txt)}</p>'


def hcard(h, sigs, O, R):
    """기회·위협 보드의 요약 카드. 상세는 가설별 보고서 페이지(biz/hypotheses/<id>.html).
    판정 표시는 판정별 제목 줄에 있으므로 카드 안에는 넣지 않는다 (사용자 요청, 2026-12-23)."""
    v, cls = _verdict(h)
    mk = h.get("market") or {}
    nx = h.get("next") or {}
    url = R + hyp_url(h["id"])
    chk = f'<span class="hv-chk">검증 {E(_md(h["checked"]))}</span>' if h.get("checked") else ""
    body = ""
    if h.get("reason"):
        body += f'<p class="hv-reason"><b>판정 이유</b> {E(h["reason"])}</p>'
    if not body and (h.get("why") or h.get("impact")):
        body = f'<p class="th-sum">{E(h.get("why") or h.get("impact"))}</p>'
    body += _rel_line(h)
    if mk:
        foot = (f'{"현실화 사례" if is_threat(h) else "시장 검증: 실제 사례"} {len(mk.get("cases") or [])} · 반대 근거 {len(mk.get("counter") or [])} · 규모 {len(mk.get("size") or [])}')
    else:
        foot = f'우리 리포트 사례 {len(sigs)}건'
    return (f'<article class="th-card hv-card hv-{cls}" id="h-{E(h["id"])}">'
            f'<div class="bz-meta"><span class="bz-theme">{E(h.get("target", ""))}</span>{_chg_badge(h)}{chk}</div>'
            f'<h3><a href="{url}">{E(h["name"])}</a></h3>{body}'
            f'<p class="hv-foot"><span>{E(foot)}</span><a href="{url}">보고서 보기 →</a></p></article>')


def hyp_page(B, h, sigs, O, L, tabs_def, counts, nplayers, nopen):
    """가설별 보고서 페이지."""
    R = "../../"
    v, cls = _verdict(h)
    mk = h.get("market") or {}
    nx = h.get("next") or {}
    hist = h.get("history") or []

    def src(x):
        u, n = x.get("url", ""), x.get("name", "")
        return f' <a class="hv-src" href="{E(u)}" target="_blank" rel="noopener">{E(n or "출처")} ↗</a>' if u else ""

    def dt(d):
        return E(d.replace("-", ".")) if d else ""
    secs = []
    if h.get("reason"):
        secs.append('<section class="hr-sec"><h2>판정 요약</h2>'
                    f'<p class="hv-reason"><b>판정 이유</b> {E(h["reason"])}</p></section>')
    fit = h.get("fit", "")
    rel = ""
    if is_threat(h):
        if h.get("biz"):
            rel += f'<dt>위협 대상</dt><dd><span class="hv-fit hv-fit-risk">위협</span> {E("·".join(h["biz"]))}</dd>'
        if h.get("impact"):
            rel += f'<dt>잠식 경로</dt><dd>{E(h["impact"])}</dd>'
        if h.get("defense"):
            rel += f'<dt>방어·전환 방향</dt><dd>{E(h["defense"])}</dd>'
        fit = ""
    if fit:
        rel += f'<dt>구분</dt><dd><span class="hv-fit hv-fit-{"own" if fit == "기존 사업" else "new"}">{E(fit)}</span> {E("·".join(h.get("biz") or []))}</dd>'
    if fit == "미보유 분야":
        rel += (f'<dt>기존 사업 영향</dt><dd>{E(h["impact"])}</dd>' if h.get("impact") else "")
        rel += (f'<dt>신규 진입 검토</dt><dd>{E(h["entry"])}</dd>' if h.get("entry") else "")
    elif h.get("why"):
        rel += f'<dt>검증할 흐름 변화</dt><dd>{E(h["why"])}</dd>'
    if rel:
        secs.append(f'<section class="hr-sec"><h2>{"우리 사업에 미치는 위협" if is_threat(h) else "우리 사업과의 관계"}</h2><dl class="hv-next">{rel}</dl></section>')
    if nx.get("question"):
        secs.append(f'<section class="hr-sec"><h2>다음 확인</h2><p>{E(nx["question"])}</p></section>')
    if mk:
        cases = mk.get("cases") or []
        body = (f'<p class="hr-period">조사 기간 {E(mk.get("period", ""))}</p>' if mk.get("period") else "")
        body += f'<p>{E(mk.get("summary", ""))}</p>' if mk.get("summary") else ""
        if cases:
            body += (f'<h3>{"현실화 사례" if is_threat(h) else "실제 사례"} <span>{len(cases)}건 · 사업자 {len({c.get("who") for c in cases})}곳</span></h3><ul class="hr-cases">'
                     + "".join(f'<li><span class="d">{dt(c.get("date", ""))}</span><div><b>{E(c.get("who", ""))}</b>'
                               + (f' <span class="hv-meta">{E(c.get("country", ""))}</span>' if c.get("country") else "")
                               + f'<p>{E(c.get("what", ""))}{src(c)}</p></div></li>' for c in cases) + "</ul>")
        if mk.get("counter"):
            body += f'<h3>{"반대 근거(위협이 약할 수 있는 이유)" if is_threat(h) else "반대 근거·리스크"}</h3><ul class="hv-ul hv-neg">' + "".join(f'<li>{E(c.get("what", ""))}{src(c)}</li>' for c in mk["counter"]) + "</ul>"
        if mk.get("size"):
            body += '<h3>규모</h3><ul class="hv-ul">' + "".join(f'<li><b>{E(c.get("value", ""))}</b> {E(c.get("what", ""))}{src(c)}</li>' for c in mk["size"]) + "</ul>"
        if mk.get("queries"):
            body += f'<details class="hr-q"><summary>사용한 검색어 {len(mk["queries"])}개</summary><p>{E(" · ".join(mk["queries"]))}</p></details>'
        secs.append(f'<section class="hr-sec"><h2>시장 검증</h2>{body}</section>')
    else:
        secs.append('<section class="hr-sec"><h2>시장 검증</h2><p class="hv-empty">아직 시장 검증 전입니다.</p></section>')
    if hist:
        secs.append('<section class="hr-sec"><h2>판정 이력</h2><ul class="hr-hist">' + "".join(
            f'<li><span class="d">{dt(x.get("date", ""))}</span><span class="hv-v hv-{dict(HYP_VERDICTS).get(x.get("verdict"), "new")}">{E(x.get("verdict", ""))}</span> {E(x.get("note", ""))}</li>'
            for x in reversed(hist)) + "</ul></section>")
    prog = hyp_progress(sigs, O)
    rows = "".join(sig_card(x, O, R) for x in sorted(sigs, key=lambda x: x["idate"], reverse=True))
    secs.append(f'<section class="hr-sec"><h2>우리 리포트에서 본 사례 <span>{len(sigs)}건</span></h2>'
                + (f'<p class="hv-meta">진행(Notion): {E(prog)}</p>' if prog else "")
                + f'<ul class="hr-sgrid">{rows or "<li>없음</li>"}</ul></section>')
    chk = f'<span class="hv-chk">검증 {dt(h["checked"])}</span>' if h.get("checked") else ""
    out = B.head(f'{h["name"]} · 기회·위협 보드 · {B.SITE_NAME}', R) + B.header(R, L, "biz") + f"""
{tab_bar(tabs_def, R, "opps", counts, nplayers, nopen)}
<div class="th-board hr-page">
<p class="hr-crumb"><a href="{R}biz/opportunities.html{"#threat" if is_threat(h) else ""}">← 기회·위협 보드</a></p>
<div class="bz-meta"><span class="hv-v hv-{cls}">{E(v)}</span><span class="bz-theme">{E(h.get("target", ""))}</span>{_chg_badge(h)}{chk}</div>
<h1 class="hr-title">{E(h["name"])}</h1>
{"".join(secs)}
<p class="hr-crumb"><a href="{R}biz/opportunities.html{"#threat" if is_threat(h) else ""}">← 기회·위협 보드로 돌아가기</a></p>
</div>
""" + B.footer()
    B.write(hyp_url(h["id"]), out)


def build_opps(B, all_items, tabs_def, counts, nplayers, L):
    """기회·위협 보드 = 기회 가설 보드. data/meta/hypotheses.json(월·목 시장 검증, 매일 근거 연결)으로 그린다."""
    import datetime as _dt
    O = load_opps(B.ROOT)
    H = load_hyps(B.ROOT)
    byid = {it["id"]: it for it in all_items}
    R = "../"
    today = _dt.date.today().isoformat()
    hs = H.get("hypotheses", [])
    def sigs_of(h):
        return [byid[i] for i in h.get("signals", []) if i in byid]
    def grid(lst):
        lst = sorted(lst, key=lambda h: (-(len(h.get("market", {}).get("cases") or [])), -len(h.get("signals", []))))
        cards = "".join(hcard(h, sigs_of(h), O, R) for h in lst)
        # 판정별 3장씩 좌우 이동 (사용자 요청, 2026-12-23).
        # 3장 이하여도 같은 틀(양옆 버튼 자리·같은 카드 폭)로 보여 준다 (사용자 요청, 2026-12-23).
        # 버튼은 카드 줄 왼쪽 끝·오른쪽 끝에 (사용자 요청, 2026-12-23). 제목 줄에는 위치(1–3 / N)만.
        nav = f'<span class="hv-nav"><span class="hv-pos">1–{min(3, len(lst))} / {len(lst)}</span></span>'
        return nav, ('<div class="hv-carw"><button type="button" class="hv-side hv-prev" aria-label="이전 가설" disabled><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
                     '<div class="th-grid hv-track" tabindex="0">' + cards + '</div>'
                     f'<button type="button" class="hv-side hv-next" aria-label="다음 가설"{" disabled" if len(lst) <= 3 else ""}><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div>')
    desc = {"추진 검토": "시장에서 여러 사업자의 실제 출시가 확인되고, 우리 사업과 연결 경로가 분명한 가설",
            "현실화 중": "우리 사업을 잠식하는 흐름이 실제 사례로 확인되어 대응 준비가 필요한 위협",
            "더 지켜봄": "사례가 아직 적거나 시범·발표 단계이거나, 반대 근거가 무시하기 어려운 가설",
            "검증 전": "새로 만들어져 다음 검증(월·목)에서 판정될 가설",
            "기각": "시장 조사에서 근거가 부족하거나 후퇴 사례가 더 많은 가설"}
    def block(lst, order, key, empty):
        groups = {}
        for h in lst:
            groups.setdefault(h.get("verdict") or "검증 전", []).append(h)
        out = []
        for v in order:
            g = groups.get(v) or []
            if not g:
                continue
            cls = dict(HYP_VERDICTS).get(v, "new")
            nav, tr = grid(g)
            if v == "기각":
                out.append(f'<details class="th-sec th-fold hv-car"><summary>기각 <span>{len(g)}</span> <small>{desc[v]}</small>{nav}</summary>{tr}</details>')
            else:
                out.append(f'<section class="th-sec hv-car"><h2><span class="hv-v hv-{cls}">{v}</span> <span>{len(g)}</span>{nav}</h2>{tr}</section>')
        body = "".join(out) or f'<p class="empty-msg">{empty}</p>'
        hid = ' hidden' if key == "threat" else ''
        return f'<div class="hv-pane" id="pane-{key}" role="tabpanel" aria-labelledby="tab-{key}"{hid}>{body}</div>', groups
    opps_l = [h for h in hs if not is_threat(h)]
    thr_l = [h for h in hs if is_threat(h)]
    opp_html, og = block(opps_l, OPP_ORDER, "opp", "아직 기회 가설이 없습니다.")
    thr_html, tg = block(thr_l, THREAT_ORDER, "threat",
                         "아직 위협 가설이 없습니다. 매일 위협 시그널이 쌓이면 월·목 검증에서 만들어집니다.")
    # 기회/위협 상단 탭 (사용자 요청, 2026-12-22). 주소 #threat 로 위협 탭을 바로 연다.
    tabs = ('<div class="hv-tabs" role="tablist">'
            f'<button type="button" class="hv-tab on" id="tab-opp" role="tab" aria-selected="true" data-k="opp">기회 가설 <span>{len(opps_l)}</span></button>'
            f'<button type="button" class="hv-tab hv-tab-risk" id="tab-threat" role="tab" aria-selected="false" data-k="threat">위협 가설 <span>{len(thr_l)}</span></button></div>')
    carjs = """<script>(function(){document.querySelectorAll('.hv-car').forEach(function(c){var t=c.querySelector('.hv-track');if(!t)return;var p=c.querySelector('.hv-prev'),n=c.querySelector('.hv-next'),pos=c.querySelector('.hv-pos'),k=t.children.length;function step(){var a=t.children[0],b=t.children[1];return b?b.offsetLeft-a.offsetLeft:t.clientWidth;}function per(){return Math.max(1,Math.round(t.clientWidth/step()));}function upd(){var s=step(),i=Math.round(t.scrollLeft/s),m=per(),e=Math.min(k,i+m);pos.textContent=(m>1?(i+1)+'–'+e:(i+1))+' / '+k;p.disabled=i<=0;n.disabled=e>=k;}function go(d,ev){ev.preventDefault();ev.stopPropagation();var s=step(),m=per(),i=Math.round(t.scrollLeft/s),j=d>0?Math.min(i+m,k-m):(i%m?Math.floor(i/m)*m:i-m);t.scrollTo({left:Math.max(0,j)*s,behavior:'smooth'});}p.addEventListener('click',function(e){go(-1,e);});n.addEventListener('click',function(e){go(1,e);});var r;t.addEventListener('scroll',function(){cancelAnimationFrame(r);r=requestAnimationFrame(upd);});window.addEventListener('resize',upd);c.addEventListener('toggle',upd);t.addEventListener('keydown',function(e){if(e.key==='ArrowRight')go(1,e);if(e.key==='ArrowLeft')go(-1,e);});upd();});document.querySelectorAll('.hv-tab').forEach(function(b){b.addEventListener('click',function(){window.dispatchEvent(new Event('resize'));});});})();</script>"""
    tabjs = """<script>(function(){var b=document.querySelectorAll('.hv-tab');function show(k,push){b.forEach(function(t){var on=t.dataset.k===k;t.classList.toggle('on',on);t.setAttribute('aria-selected',on);document.getElementById('pane-'+t.dataset.k).hidden=!on;});if(push)history.replaceState(null,'',k==='threat'?'#threat':location.pathname+location.search);}b.forEach(function(t){t.addEventListener('click',function(){show(t.dataset.k,true);});});if(location.hash==='#threat')show('threat');window.addEventListener('hashchange',function(){show(location.hash==='#threat'?'threat':'opp');});})();</script>"""
    # 모든 가설 카드를 가장 큰 카드 높이로 통일 (사용자 요청, 2026-12-23). 숨은 탭·접힌 기각도 함께 잰다.
    eqjs = """<script>(function(){var cs=document.querySelectorAll('.th-board .hv-card');function eq(){var hid=[],cl=[];document.querySelectorAll('.hv-pane[hidden]').forEach(function(p){p.hidden=false;p.style.visibility='hidden';p.style.position='absolute';p.style.width=p.parentNode.clientWidth+'px';hid.push(p);});document.querySelectorAll('.th-board details:not([open])').forEach(function(d){d.open=true;cl.push(d);});cs.forEach(function(c){c.style.height='';});var m=0;cs.forEach(function(c){m=Math.max(m,c.offsetHeight);});cs.forEach(function(c){c.style.height=m+'px';});cl.forEach(function(d){d.open=false;});hid.forEach(function(p){p.hidden=true;p.style.visibility='';p.style.position='';p.style.width='';});}eq();var r;window.addEventListener('resize',function(){clearTimeout(r);r=setTimeout(eq,150);});if(document.fonts)document.fonts.ready.then(eq);})();</script>"""
    secs = [tabs, opp_html, thr_html, tabjs, carjs, eqjs]
    groups = og
    un = [byid[i] for i in H.get("unassigned", []) if i in byid]
    seen = {i for h in hs for i in h.get("signals", [])} | set(H.get("unassigned", []))
    un += [it for it in all_items if it["id"] not in seen]
    unh = ('<details class="th-sec th-fold"><summary>아직 가설에 연결되지 않은 분석 <span>' + str(len(un)) + '</span></summary><ul class="th-list">' +
           "".join(sig_row(x, O, R) for x in sorted(un, key=lambda x: x["idate"], reverse=True)) + "</ul></details>") if un else ""
    upd = (f' <span class="op-upd">마지막 검증 {E(H["updated"])}</span>') if H.get("updated") else ""
    nopen = sum(len(og.get(v) or []) for v in ("추진 검토", "더 지켜봄", "검증 전")) + sum(len(tg.get(v) or []) for v in ("현실화 중", "더 지켜봄", "검증 전"))
    out = B.head(f"기회·위협 보드 · Global Business Trend · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
{tab_bar(tabs_def, "../", "opps", counts, nplayers, nopen)}
<div class="th-board">
<div class="hv-guide"><div class="hv-gimg"><img src="../assets/img/opp-guide.webp" width="1800" height="562" loading="lazy" alt="매일의 사업 뉴스를, 검증된 기회와 대비할 위협으로. 1단계 매일: Global Business Trend - 사업 분야 움직임과 신사업·위협 시그널 분석. 2단계 기회·위협 가설 - 비슷한 사례를 모아 '~가 된다'는 가설로 정리. 3단계 월·목: 시장 검증 - 최근 90일 시장 전체 조사, 실제 사례·반대 근거·규모. 4단계 판정 - 우리 사업 영향. 기회는 추진 검토·더 지켜봄·기각, 위협은 현실화 중·더 지켜봄·기각."></div><p class="hv-swipe">옆으로 밀어서 보세요 →</p></div>
{"".join(secs)}
{unh}
</div>
""" + B.footer()
    B.write("biz/opportunities.html", out)
    # 가설별 보고서 페이지 (지워진 가설의 옛 페이지는 정리)
    d = os.path.join(B.ROOT, "biz", "hypotheses")
    os.makedirs(d, exist_ok=True)
    keep = set()
    for h in hs:
        hyp_page(B, h, sigs_of(h), O, L, tabs_def, counts, nplayers, nopen)
        keep.add(h["id"] + ".html")
    for f in os.listdir(d):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join(d, f))
    return nopen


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
        out = B.head(f"{'' if key == 'ALL' else title + ' · '}Global Business Trend · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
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
    out = B.head(f"사업자 · Global Business Trend · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
{tab_bar(tabs_def, "../", "players", counts, len(players), nopen)}
<div class="page-head bz-phead"><h1>사업자</h1><p>Global Business Trend에 등장한 사업자 {len(players)}곳 · 이름·국가·부문·관련 분석 제목으로 찾을 수 있습니다</p></div>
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
        out = B.head(f"{e['name']} · 사업자 · Global Business Trend · {B.SITE_NAME}", R2) + B.header(R2, L, "biz") + f"""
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
            thr = it["key"] == "THREAT_SIGNAL"
            opp = (f'<div class="bz-oppbox{" bz-oppbox-threat" if thr else ""}"><b>{"SK텔링크 대응 방향" if thr else "SK텔링크 잠재 기회"}</b><p class="bz-opp-t">{E(it["opportunity"])}</p>'
                   f'{"<dl>" + rows + "</dl>" if rows else ""}</div>') if it["opportunity"] else ""
            lensbox = ""
            if it["key"] in LENS_KEYS:
                parts = []
                if thr and (it.get("impact") or it.get("affected")):
                    aff = "".join(f'<span class="bz-aff">{E(a)}</span>' for a in it.get("affected", []))
                    parts.append(f'<div class="lz-col lz-threat"><h3>우리 사업에 미치는 위협</h3>{"<p>" + aff + "</p>" if aff else ""}'
                                 f'{"<p>" + E(it["impact"]) + "</p>" if it.get("impact") else ""}</div>')
                if it.get("ideas"):
                    parts.append(f'<div class="lz-col lz-idea"><h3>{"방어·전환 방안" if thr else "우리 발상"} <small>사실이 아닌 해석</small></h3>'
                                 f'<ul>{"".join("<li>" + E(x) + "</li>" for x in it["ideas"])}</ul></div>')
                if it.get("checks"):
                    parts.append(f'<div class="lz-col lz-check"><h3>확인할 것</h3><ul>{"".join("<li>" + E(x) + "</li>" for x in it["checks"])}</ul></div>')
                lensbox = f'<div class="lz-box">{"".join(parts)}</div>' if parts else ""
            facts_h = "확인된 사실" if it["key"] in LENS_KEYS else "시장 분석"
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
            out = B.head(f"{it['headline']} · Global Business Trend · {B.SITE_NAME}", R) + B.header(R, L, "biz") + f"""
{tab_bar(tabs_def, R, it["slug"])}
<header class="post-head">
<span class="kick">Global Business Trend · {E(it['theme'])}{" · 렌즈 " + E(it["lens"]) if it.get("lens") else ""} · 중요도 <span class="bz-star">{stars(it['score'])}</span></span>
<h1>{E(it['headline'])}</h1>
<div class="post-meta"><span class="meta">{E(B.kdate(it['idate']))} · <a class="u" href="{R}biz/index.html?date={it['idate']}">이 호 전체 보기</a></span><div class="pm-act">{B.bm_btn({"id": it["id"], "title": it["headline"], "sec": "Global Business Trend · " + it["theme"], "date": it["idate"]})}{B.share_bar(share_src, "icons")}</div></div>
</header>
<div class="post-grid">
<div>
<article class="post" data-aid="{it['id']}">
<div class="prose"><h2 class="subt">{facts_h}</h2>{market}{cases}</div>
{lensbox}
<div class="prose">{imp}</div>
{opp}
{B.like_html(it['id'])}
{story}
<div class="srcs"><h2>원 출처</h2><ul>{srcs}</ul></div>
{refs}
<div class="share-end"><span>이 소식을 공유하기</span>{B.share_bar(share_src, "end")}</div>
</article>
</div>
<aside class="post-side" aria-label="함께 볼 분석">
<section class="side-box"><h2>이 호의 Global Business Trend <a href="{R}biz/index.html?date={it['idate']}">전체 ›</a></h2><ul>{others}</ul></section>
{pbox}
</aside>
</div>
""" + B.footer()
            B.write(f"{apath(it['id'])}", out)
    return biz, all_items


def home_block(biz):
    """홈 화면용 Global Business Trend 블록 (최신 호)."""
    if not biz:
        return ""
    d = biz[-1]
    rows = "".join(f'<li><a href="{apath(it["id"])}"><span class="bz-theme">{E(it["theme"])}</span>'
                   f'<span class="t">{E(it["headline"])}</span><span class="bz-star">{stars(it["score"])}</span></a></li>' for it in d["items"])
    return (f'<div class="label"><h2>Global Business Trend</h2><span>{E(d["date"][5:].replace("-", "/"))} · <a href="biz/index.html">전체 보기 ›</a></span></div>'
            f'<ul class="bz-home">{rows}</ul>')


def search_entries(all_items, short):
    """검색 인덱스용(가벼운 필드만): m = 요약 한 줄 + 잠재 기회, p = 등장 사업자."""
    return [{"id": it["id"], "t": it["headline"], "s": it["theme"], "y": "Global Business Trend", "d": short(it["idate"]), "r": "",
             "m": (summary_of(it) + (" · 잠재 기회: " + it["opportunity"] if it["opportunity"] else ""))[:180],
             "p": " ".join(canon(x["name"]) for x in it["players"])} for it in all_items]
