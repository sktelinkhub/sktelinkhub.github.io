#!/usr/bin/env python3
"""AI Link (SK텔링크 AI 소식 포털) 사이트 빌더.

python3 scripts/build.py 한 번으로 data/*.json 전체에서 아래를 생성한다.
  index.html                       홈
  search.html, search-index.json   검색
  sectors/<slug>.html              분야 페이지 10개
  articles/YYYY/MM/<id>.html       기사(소식 1건)별 페이지 (옛 articles/<id>.html 은 404.html 이 이동)
  (호별 Daily Letter 페이지는 만들지 않는다: 최신 호 = index.html, 지난 호 = index.html?date=YYYY-MM-DD
   → assets/site.js 가 data/YYYY-MM-DD.json 을 읽어 그린다. 옛 주소 /YYYY-MM-DD.html 은 404.html 이 이동시킨다.)
  letters.html, bookmarks.html     지난 호 목록, 북마크
  404.html                         옛 주소 이동 + 없는 페이지 안내
  data/meta/site.json              latest/issues/biz 키를 빌드 때 갱신(hit_url·kakao_key 등 설정은 유지)
  monthly/index.html               월간 리뷰 목록 (monthly/YYYY-MM.html 은 월간 작업이 직접 작성)
"""
import json, glob, os, re, html, datetime, hashlib, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_NAME = "AI Link"
SITE_URL = "https://sktelinkhub.github.io/"
SECTORS = [("ICT/통신", "ict"), ("미디어", "media"), ("AI/빅데이터", "ai-data"), ("모빌리티", "mobility"),
           ("로봇", "robot"), ("헬스케어", "health"), ("소비재", "consumer"), ("금융", "finance"),
           ("제조·에너지", "industry"), ("공공·정책", "policy")]
SLUG = dict(SECTORS)
TYPES = ["도입", "활용", "결합·제휴", "인수·투자", "규제·정책", "기술·연구"]
WD = "월화수목금토일"
CSS_VER = hashlib.md5(open(os.path.join(ROOT, "assets", "site.css"), "rb").read()).hexdigest()[:8]
JS_VER = hashlib.md5(open(os.path.join(ROOT, "assets", "site.js"), "rb").read()).hexdigest()[:8]
TH_VER = hashlib.md5(open(os.path.join(ROOT, "assets", "theme.js"), "rb").read()).hexdigest()[:8]
E = lambda s: html.escape(str(s), quote=True)


def apath(i):
    """기사 페이지 경로: articles/YYYY/MM/<id>.html (id 는 YYYY-MM-DD-로 시작)."""
    return f"articles/{i[:4]}/{i[5:7]}/{i}.html"


def wbr(t):
    # 헤드라인 줄바꿈: '…' 뒤에서 끊을 수 있게 함
    return E(t).replace('…','…<wbr>')

def kdate(iso, wd=True):
    y, m, d = map(int, iso.split("-"))
    s = f"{y}년 {m}월 {d}일"
    return s + f" ({WD[datetime.date(y, m, d).weekday()]})" if wd else s


def short(iso):
    return iso.replace("-", ".")


def md(iso):
    return f"{int(iso[5:7])}/{int(iso[8:10])}"


def tagline(a):
    return " · ".join(x for x in [a["sec"], a["type"], a["region"]] if x)


# ---------- data ----------
def to_iso(year, mdstr):
    m, d = mdstr.split("/")
    return f"{year}-{int(m):02d}-{int(d):02d}"


def load():
    issues, arts = [], []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        y = d["date"][:4]
        d["arts"] = []
        for i, p in enumerate(d["picks"], 1):
            d["arts"].append(dict(id=f"{d['date']}-p{i}", issue=d["issue"], idate=d["date"], pick=i, sec=p["sec"],
                                  type=p.get("type", ""), region=p.get("region", ""), title=p["title"],
                                  points=p.get("points", []), why=p.get("why", ""), detail="",
                                  summary=(p.get("points") or [""])[0], sources=p.get("sources", []),
                                  subtitle=p.get("subtitle", ""), body=p.get("body", []), impl=p.get("implications", []),
                                  follows=p.get("follows", []), date=to_iso(y, p["date"])))
        for j, o in enumerate(d["others"], 1):
            d["arts"].append(dict(id=f"{d['date']}-{j:02d}", issue=d["issue"], idate=d["date"], pick=0, sec=o["sec"],
                                  type=o.get("type", ""), region=o.get("region", ""), title=o["title"], points=[],
                                  why="", detail=o.get("detail", ""), summary=o["summary"],
                                  sources=[{"name": o["src_name"], "url": o["src_url"]}] + o.get("more_sources", []),
                                  subtitle=o.get("subtitle", ""), body=o.get("body", []), impl=o.get("implications", []),
                                  follows=o.get("follows", []), date=to_iso(y, o["date"])))
        arts += d["arts"]
        issues.append(d)
    issues.sort(key=lambda x: x["date"])
    arts.sort(key=lambda a: (a["date"], a["idate"], 1 if a["pick"] else 0, -a["pick"]), reverse=True)
    return issues, arts


# ---------- layout ----------
def head(title, R):
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<link rel="icon" href="{R}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{R}assets/favicon-32.png">
<link rel="apple-touch-icon" href="{R}assets/apple-touch-icon.png">
<link rel="manifest" href="{R}manifest.webmanifest">
<meta name="theme-color" content="#121212">
<title>{E(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@600;700&family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{R}assets/site.css?v={CSS_VER}">
<script src="{R}assets/theme.js?v={TH_VER}"></script>
<script src="{R}assets/site.js?v={JS_VER}" defer></script>
</head>
<body>
<div class="wrap">"""


def header(R, latest, current=None):
    nav = "".join(f'<a href="{R}sectors/{s}.html"{" aria-current=page" if current == n else ""}>{E(n)}</a>' for n, s in SECTORS)
    nav += f'<a href="{R}monthly/"{" aria-current=page" if current == "monthly" else ""}>월간 리뷰</a>'
    nav += f'<a class="nav-biz" href="{R}biz/index.html"{" aria-current=page" if current == "biz" else ""}>Global Business Trend</a>'
    return f"""
<div class="top"><span><b id="today"></b> <span class="latest">· <a class="u" href="{R}index.html">최신 호 보기</a></span></span><span class="top-r"><button type="button" class="top-theme" aria-label="화면 모드 바꾸기" title="화면 모드">화면 <b>자동</b></button><a class="top-bm" href="{R}bookmarks.html">북마크 <span class="bm-n"></span></a></span></div>
<header class="mast">
<a class="logo" href="{R}index.html" aria-label="{SITE_NAME} 홈"><img src="{R}assets/sktelink-logo.png" alt="SK텔링크" width="96" height="46"><span>AI Link</span></a>
<form class="search" role="search" action="{R}search.html" method="get" data-root="{R}"><input name="q" type="search" placeholder="기사 검색 (예: 로보택시, 규제, 금융)" aria-label="기사 검색" autocomplete="off"><button type="submit">검색</button><div class="drop" aria-live="polite"></div></form>
</header>
<nav class="cats" aria-label="분야">{nav}</nav>"""


def footer():
    return f"""
<footer class="site"><span>{SITE_NAME} · 평일 아침 발행 · 전 세계 AI 도입·활용·규제 소식</span><span>요약은 원문을 바탕으로 새로 작성했으며, 기사 원문의 저작권은 각 매체에 있습니다.</span></footer>
</div>
</body>
</html>
"""


def write(rel, text):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def item_li(a, R):
    pk = '<em class="pick">Pick</em>' if a["pick"] else ""
    return f"""<li data-type="{E(a['type'])}"><span class="d">{short(a['date'])}</span><div><span class="kick s">{pk}{E(tagline(a))}</span><h3><a class="t" href="{R}{apath(a['id'])}">{E(a['title'])}</a></h3><p>{E(a['summary'])}</p></div></li>"""


# ---------- pages ----------
def site_conf():
    """data/meta/site.json: {"hit_url": 조회수 웹 앱 주소}"""
    p = os.path.join(ROOT, "data", "meta", "site.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


POP_DAYS = 15   # 많이 본 소식 집계 기간(일)
LIKE_W = 3      # 유용해요 1 = 조회 3


def week_views():
    """data/meta/views.json: {"updated": "YYYY-MM-DD", "days": 15, "counts": {기사ID: 최근 15일 조회수}, "likes": {기사ID: 최근 15일 유용해요}}"""
    p = os.path.join(ROOT, "data", "meta", "views.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


ICON_COPYT = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="13" rx="1.5"/><path d="M16 8V5a1.5 1.5 0 0 0-1.5-1.5h-9A1.5 1.5 0 0 0 4 5v11a1.5 1.5 0 0 0 1.5 1.5H8M11 12.5h6M11 16h4"/></svg>'
ICON_LINK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5"/></svg>'
ICON_TG = '<svg class="fill" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.7 4.2 3.2 10.9c-1.2.5-1.2 1.2-.2 1.5l4.5 1.4 1.7 5.3c.2.6.4.8.8.8.4 0 .6-.2.9-.5l2.2-2.1 4.6 3.4c.8.5 1.4.2 1.6-.8l2.9-13.8c.3-1.2-.4-1.7-1.5-1.3Zm-3.3 3.6-8 7.2-.3 3.3-1.4-4.6 9.3-5.9c.4-.3.8-.1.4 0Z"/></svg>'
ICON_SHARE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg>'
ICON_KAKAO = '<svg class="fill" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4C7 4 3 7.1 3 11c0 2.5 1.7 4.7 4.2 5.9l-.9 3.3c-.1.3.3.6.6.4l3.9-2.6c.4 0 .8.1 1.2.1 5 0 9-3.1 9-7.1S17 4 12 4Z"/></svg>'
ICON_MAIL = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="m3.5 6 8.5 7 8.5-7"/></svg>'


def share_bar(a, cls=""):
    """기사 공유: 링크 복사 + 메일로 보내기(Outlook 등 기본 메일 앱의 새 메일 창)."""
    from urllib.parse import quote
    url = f"{SITE_URL}{apath(a['id'])}"
    summ = (a.get("points") or [a.get("summary") or ""])[0]
    subject = f"[AI Link] {a['title']}"
    body = f"{a['title']}\n\n{summ}\n\n기사 보기: {url}\n\n— SKTL AI Link"
    mail = f"mailto:?subject={quote(subject)}&body={quote(body)}"
    tg = f"https://t.me/share/url?url={quote(url, safe='')}&text={quote(a['title'])}"
    return (f'<div class="share {cls}">'
            f'<button type="button" class="sh-btn sh-native" hidden aria-label="공유하기" title="공유하기" data-url="{E(url)}" data-title="{E(a["title"])}">{ICON_SHARE}<span>공유하기</span></button>'
            f'<button type="button" class="sh-btn sh-copy" aria-label="링크 복사" title="링크 복사" data-url="{E(url)}">{ICON_LINK}<span>링크 복사</span></button>'
            f'<button type="button" class="sh-btn sh-copy" aria-label="제목과 링크 복사" title="제목과 링크 복사" data-url="{E(url)}" data-text="{E("[AI Link] " + a["title"] + chr(10) + url)}">{ICON_COPYT}<span>제목+링크 복사</span></button>'
            f'<a class="sh-btn" aria-label="메일로 보내기" title="메일로 보내기" href="{E(mail)}">{ICON_MAIL}<span>메일</span></a>'
            f'<button type="button" class="sh-btn sh-kakao" hidden aria-label="카카오톡으로 공유" title="카카오톡으로 공유" data-url="{E(url)}" data-title="{E(a["title"])}" data-desc="{E(summ)}">{ICON_KAKAO}<span>카카오톡</span></button>'
            f'<a class="sh-btn sh-tg" aria-label="텔레그램으로 공유" title="텔레그램으로 공유" href="{E(tg)}" target="_blank" rel="noopener">{ICON_TG}<span>텔레그램</span></a>'
            f'<span class="sh-msg" role="status" aria-live="polite"></span></div>')


SHARE_JS = ""  # assets/site.js 로 옮김


def kakao_js():
    return ""  # assets/site.js 가 data/meta/site.json 의 kakao_key 로 불러옴


ICON_THUMB = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10v11H4a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1h3Zm0 0 4.2-7.3c.3-.5 1-.7 1.5-.4 1 .6 1.5 1.8 1.2 2.9L13.2 9H19a2 2 0 0 1 2 2.3l-1.3 8A2 2 0 0 1 17.7 21H7"/></svg>'


def like_html(aid):
    # 유용해요 버튼: data/meta/site.json 에 hit_url 이 있을 때 assets/site.js 가 보이게 하고 처리한다.
    return (f'<div class="like" hidden><span>이 소식이 도움이 됐나요?</span>'
            f'<button type="button" class="like-btn" data-id="{aid}" aria-pressed="false">{ICON_THUMB}<span class="lb">유용해요</span></button></div>')


def hit_js(aid):
    return ""  # 조회 기록은 assets/site.js 가 <article data-aid> 로 처리


def nv_size(v):
    """숫자 카드 값이 카드 폭을 넘지 않도록 길이에 따라 글자 크기 단계를 고른다."""
    w = 0.0
    for m in re.finditer(r"[0-9][0-9.,]*|[^0-9]+", v):
        t = m.group(0)
        if t[0].isdigit():
            w += sum(0.3 if c in ",." else 0.62 for c in t)
        else:
            w += 0.5 * sum(1.0 if ord(c) > 0x2E80 else (0.3 if c == " " else 0.6) for c in t)
    return "" if w <= 5.4 else (" m" if w <= 7 else " s")


def nv_html(v):
    """숫자는 크게 두고, 숫자가 아닌 단위(조·억·원·%·GW·대 등)는 작은 글씨로 감싼다."""
    out = []
    for m in re.finditer(r"[0-9][0-9.,]*|[^0-9]+", v):
        t = m.group(0)
        out.append(E(t) if t[0].isdigit() else '<small class="unit">%s</small>' % E(t))
    return "".join(out)


def number_cards(d, R, title="숫자로 보는 오늘"):
    amap = {a["id"]: a for a in d["arts"]}
    cards = []
    for nb in d.get("numbers", []):
        a = amap.get(f"{d['date']}-{nb['ref']}")
        if not a:
            continue
        cards.append(f"""<a class="ncard" href="{R}{apath(a['id'])}"><strong class="nv{nv_size(nb['value'])}">{nv_html(nb['value'])}</strong><span class="nl">{E(nb['label'])}</span><span class="ns">{E(nb.get('source', ''))} · <span class="u">관련 기사 →</span></span></a>""")
    if not cards:
        return ""
    return f"""<div class="label"><h2>{title}</h2></div><div class="ngrid">{''.join(cards)}</div>"""


def issue_picks_html(d, R=""):
    """호 화면의 Today's Pick 부분: 왼쪽 1위 크게 + 오른쪽 2~5위 목록. assets/site.js 의 renderIssue 와 같은 마크업."""
    picks = [a for a in d["arts"] if a["pick"]]
    p1 = picks[0]
    hero = f"""<a class="hero-main" id="pick-1" href="{R}{apath(p1['id'])}">
<span class="kick"><span class="num big1">1</span>{E(p1['sec'])} · {E(p1['type'])}</span>
<h2 class="t">{wbr(p1['title'])}</h2>
<ul class="pts">{''.join(f'<li>{E(t)}</li>' for t in p1['points'])}</ul>
<p class="why"><b>왜 중요한가</b>{E(p1['why'])}</p>
<span class="meta">{E(p1['region'])} · {md(p1['date'])} · 출처 {len(p1['sources'])}건</span></a>"""
    side = "".join(f"""<li><a id="pick-{a['pick']}" href="{R}{apath(a['id'])}"><span class="num">{a['pick']}</span><span><span class="kick">{E(a['sec'])} · {E(a['type'])}</span><strong class="t">{E(a['title'])}</strong><span class="meta">{E(a['region'])} · {md(a['date'])}</span></span></a></li>""" for a in picks[1:])
    return f'<div class="hero">{hero}<ol class="side">{side}</ol></div>' + number_cards(d, R)


def issue_secs_html(d, R=""):
    cards = []
    for n, s_ in SECTORS:
        its = [a for a in d["arts"] if not a["pick"] and a["sec"] == n]
        rows = "".join(f"""<li class="lc"><a href="{R}{apath(a['id'])}"><span class="t">{E(a['title'])}</span><small>{E(a['summary'])}</small></a></li>""" for a in its)
        cards.append(f"""<section class="sec-card" id="sec-{s_}"><header><a href="{R}sectors/{s_}.html">{E(n)}</a><span>{len(its)}건</span></header><ul>{rows or '<li class="empty">해당 기간 주요 소식 없음</li>'}</ul></section>""")
    return f'<div class="grid lgrid">{"".join(cards)}</div>'


def issue_meta(d):
    return f"제{d['issue']}호 · {kdate(d['date'])} · 수집 범위 {d['range']}"


def build_home(issues, arts, monthly, bizblock=""):
    """홈 = 최신 호 전체. index.html?date=YYYY-MM-DD 로 열면 site.js 가 그 호로 바꿔 그린다."""
    L = issues[-1]
    last = datetime.date.fromisoformat(L["date"])
    # 많이 본 소식: 최근 15일(최신 호 날짜 기준) 발행된 Daily Letter 기사(Pick + 분야별) 중 점수순 5건
    # 점수 = 조회수 + 유용해요 × 3 (data/meta/views.json, Daily 작업이 매일 갱신)
    # 점수가 있는 기사가 5건이 안 되면 최신 호부터 각 호 Pick 순위(1위→2위…)로 채움
    wk_issues = [x for x in reversed(issues) if 0 <= (last - datetime.date.fromisoformat(x["date"])).days < POP_DAYS]
    wk_arts = [a for x in wk_issues for a in x["arts"]]
    V = week_views()
    hits, likes = V.get("counts", {}), V.get("likes", {})
    score = lambda a: hits.get(a["id"], 0) + LIKE_W * likes.get(a["id"], 0)
    wk = sorted((a for a in wk_arts if score(a) > 0), key=lambda a: -score(a))[:5]
    for r in range(1, 6):
        for x in wk_issues:
            a = next((a for a in x["arts"] if a["pick"] == r), None)
            if a and a not in wk and len(wk) < 5:
                wk.append(a)
    week = "".join(f"""<li><a href="{apath(a['id'])}"><span class="rank">{i}</span><span><span class="t">{E(a['title'])}</span><span class="sum">{E(a['points'][0] if a.get('points') else a.get('summary', ''))}</span><small>{E(a['sec'])} · {md(a['date'])}</small></span></a></li>""" for i, a in enumerate(wk, 1))
    if monthly:
        mf, mt = monthly[0]
        mblock = f"""<a class="monthly" href="monthly/{E(mf)}" style="display:block"><span class="kick s">최신호</span><h4 class="t">{E(mt)}</h4><p>Insight Report와 10개 분야별 월간 리뷰, 규제 동향을 정리했습니다.</p></a>"""
    else:
        mblock = """<div class="monthly"><span class="kick s">AI Link 월간 리뷰</span><h4>첫 호 발행 예정</h4></div>"""
    past = "".join(f'<li><a href="index.html?date={x["date"]}"><span class="t">제{x["issue"]}호 · {E(kdate(x["date"]))}</span><small>{E(x["picks"][0]["title"])} 외 Pick 4건</small></a></li>' for x in list(reversed(issues))[1:4])
    out = head(SITE_NAME, "") + header("", L) + f"""
<div id="issue" data-date="{L['date']}" data-issue="{L['issue']}">
<div class="iss-past" hidden></div>
<div class="label" id="picks"><h2>Today's Pick</h2><span class="iss-meta">{E(issue_meta(L))}</span></div>
<div class="iss-picks">{issue_picks_html(L)}</div>
<div class="iss-biz">{bizblock}</div>
<div class="label" id="sectors"><h2>분야별 소식</h2><span>Today's Pick에 실린 소식은 제외</span></div>
<div class="iss-secs">{issue_secs_html(L)}</div>
</div>
<div class="lower">
<section><div class="label"><h3>많이 본 소식</h3></div><ol class="week">{week}</ol></section>
<section><div class="label"><h3>월간 리뷰</h3><a href="monthly/">전체 보기 ›</a></div>{mblock}
<div class="label"><h3>Daily Letter 지난 호</h3><a href="letters.html">전체 보기 ›</a></div><ul class="issues dl">{past}</ul></section>
</div>""" + footer()
    write("index.html", out)

def build_sectors(issues, arts):
    R = "../"
    L = issues[-1]
    for n, s in SECTORS:
        its = [a for a in arts if a["sec"] == n]
        types = [t for t in TYPES if any(a["type"] == t for a in its)]
        btns = '<button type="button" aria-pressed="true" data-f="">전체</button>' + "".join(f'<button type="button" aria-pressed="false" data-f="{E(t)}">{E(t)}</button>' for t in types)
        out = head(f"{n} · {SITE_NAME}", R) + header(R, L, n) + f"""
<div class="page-head"><h1>{E(n)}</h1><p>{E(n)} 분야의 AI 도입·활용·규제 소식 · 전체 {len(its)}건 · 최신순</p></div>
<div class="sec-list" data-seclist>
<div class="sec-tool"><div class="filters" role="group" aria-label="유형 필터" data-typefilter>{btns if its else ''}</div>
{'<label class="bz-size">보기 <select aria-label="한 페이지에 보기"><option value="5">5개씩</option><option value="10">10개씩</option><option value="20">20개씩</option></select></label>' if len(its) > 5 else ''}</div>
<ul class="list" id="lst">{''.join(item_li(a, R) for a in its)}</ul>
{'' if its else '<p class="empty-msg">아직 등록된 소식이 없습니다.</p>'}
<nav class="bz-pager" aria-label="페이지"></nav>
</div>""" + footer()
        write(f"sectors/{s}.html", out)

def story_chain(a, amap, back):
    """follows(이전 보도)와 그 역방향(후속 보도)을 따라 이어진 기사 묶음을 날짜순으로."""
    seen, todo = set(), [a["id"]]
    while todo:
        i = todo.pop()
        if i in seen or i not in amap:
            continue
        seen.add(i)
        todo += amap[i].get("follows", []) + back.get(i, [])
    return sorted((amap[i] for i in seen), key=lambda x: (x["date"], x["idate"], x["id"]))


def story_html(a, chain, R="../../../"):
    if len(chain) < 2:
        return ""
    items = []
    for x in chain:
        cur = x["id"] == a["id"]
        t = f'<span class="t">{E(x["title"])}</span>'
        link = t if cur else f'<a href="{R}{apath(x["id"])}">{t}</a>'
        items.append(f'<li{" class=cur aria-current=page" if cur else ""}><time>{E(kdate(x["date"]))}{"<em>지금 보는 기사</em>" if cur else ""}</time>{link}</li>')
    return f'<section class="story"><h2>이 소식의 흐름 <span>{len(chain)}건</span></h2><ol>{"".join(items)}</ol></section>'


def build_articles(issues, arts):
    R = "../../../"
    L = issues[-1]
    amap = {x["id"]: x for x in arts}
    back = {}
    for x in arts:
        for f in x.get("follows", []):
            back.setdefault(f, []).append(x["id"])
    for d in issues:
        A = d["arts"]
        for k, a in enumerate(A):
            if a["body"]:
                body = (f'<h2 class="subt">{E(a["subtitle"])}</h2>' if a["subtitle"] else "") + \
                       "".join(f"<p>{E(t)}</p>" for t in a["body"]) + \
                       (f'<h2 class="imp">시사점</h2>' + "".join(f"<p>{E(t)}</p>" for t in a["impl"]) if a["impl"] else "")
                body = f'<div class="prose">{body}</div>'
            elif a["pick"]:
                body = f"""<ul class="pts">{''.join(f'<li>{E(t)}</li>' for t in a['points'])}</ul>
<p class="why"><b>왜 중요한가</b>{E(a['why'])}</p>"""
            else:
                body = f"""<p class="lead">{E(a['detail'] or a['summary'])}</p>"""
            srcs = "".join(f'<li><a href="{E(s["url"])}">{E(s["name"])}</a></li>' for s in a["sources"])
            prv = A[k - 1] if k > 0 else None
            nxt = A[k + 1] if k + 1 < len(A) else None
            pn = '<div class="pn">' + (f'<a href="{R}{apath(prv["id"])}"><small>← 이전 기사</small><span class="t">{E(prv["title"])}</span></a>' if prv else '<span></span>') + \
                 (f'<a class="next" href="{R}{apath(nxt["id"])}"><small>다음 기사 →</small><span class="t">{E(nxt["title"])}</span></a>' if nxt else '<span></span>') + '</div>'
            kick = f"Today's Pick {a['pick']} · " if a["pick"] else ""
            ipicks = [x for x in A if x["pick"]]
            side_picks = "".join(f'<li><a href="{R}{apath(x["id"])}"{" aria-current=page" if x["id"] == a["id"] else ""}><span class="n2">{x["pick"]}</span><span><span class="t">{E(x["title"])}</span><small>{E(x["sec"])}</small></span></a></li>' for x in ipicks)
            chips = "".join(f'<a href="{R}sectors/{sl}.html">{E(n)}</a>' for n, sl in SECTORS)
            out = head(f"{a['title']} · {SITE_NAME}", R) + header(R, L, a["sec"]) + f"""
<div class="crumb"><a href="{R}index.html">홈</a> › <a href="{R}sectors/{SLUG[a['sec']]}.html">{E(a['sec'])}</a></div>
<header class="post-head">
<span class="kick">{E(kick)}{E(tagline(a))}</span>
<h1>{E(a['title'])}</h1>
<div class="post-meta"><span class="meta">{E(kdate(a['date']))} · <a class="u" href="{R}index.html?date={a['idate']}">제{a['issue']}호 Daily Letter에 수록</a></span><div class="pm-act">{bm_btn(a)}{share_bar(a, "icons")}</div></div>
</header>
<div class="post-grid">
<div>
<article class="post" data-aid="{a['id']}">
{body}
{like_html(a["id"])}
{story_html(a, story_chain(a, amap, back))}
<div class="srcs"><h2>원 출처</h2><ul>{srcs}</ul></div>
<div class="share-end"><span>이 소식을 공유하기</span>{share_bar(a, "end")}</div>
</article>
{pn}
<section class="related"><div class="label"><h3>{E(a['sec'])} 관련 소식</h3><a href="{R}sectors/{SLUG[a['sec']]}.html">전체 보기 ›</a></div><ul class="list" data-related="{E(a['sec'])}"></ul></section>
</div>
<aside class="post-side" aria-label="함께 볼 소식">
<section class="side-box"><h2>제{a['issue']}호 Today's Pick <a href="{R}index.html?date={a['idate']}">전체 ›</a></h2><ol>{side_picks}</ol></section>
<section class="side-box"><h2>최신 소식</h2><ul data-latest></ul></section>
<section class="side-box"><h2>분야별 보기</h2><div class="secchips">{chips}</div></section>
</aside>
</div>
""" + footer()
            write(f"{apath(a['id'])}", out)


def bm_btn(a, title=None, sec=None):
    """북마크(스크랩) 버튼. 저장은 assets/site.js 가 브라우저 localStorage 에 한다."""
    return (f'<button type="button" class="bm-btn" aria-pressed="false" data-id="{E(a["id"])}" data-title="{E(title or a["title"])}"'
            f' data-sec="{E(sec or a.get("sec", ""))}" data-date="{E(a.get("date") or a.get("idate", ""))}">'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12v18l-6-4.5L6 21Z"/></svg><span>북마크</span></button>')


def build_bookmarks(issues):
    out = head(f"북마크 · {SITE_NAME}", "") + header("", issues[-1]) + """
<div class="page-head"><h1>북마크</h1><p>이 브라우저에 저장한 관심 기사입니다. 다른 기기·브라우저와는 공유되지 않습니다.</p></div>
<ul class="list" id="bm-list"></ul>
<p class="empty-msg" id="bm-empty" hidden>아직 북마크한 기사가 없습니다. 기사 페이지의 ‘북마크’ 버튼으로 저장할 수 있습니다.</p>
<p class="bm-tools"><button type="button" id="read-clear">읽음 표시 모두 지우기</button> <span class="meta" id="read-n"></span></p>""" + footer()
    write("bookmarks.html", out)


def build_404(biz_redirects=None):
    """GitHub Pages 는 없는 주소에 404.html 을 보여 준다. 옛 호별 주소는 새 주소로 바로 이동시킨다."""
    red = json.dumps(biz_redirects or {}, ensure_ascii=False)
    out = head(f"페이지를 찾을 수 없습니다 · {SITE_NAME}", "/") + f"""
<script>(function(){{var p=location.pathname,h=location.hash,m,R={red};
if((m=p.match(/^\\/(\\d{{4}}-\\d{{2}}-\\d{{2}})\\.html$/)))location.replace('/index.html?date='+m[1]+h);
else if((m=p.match(/^\\/biz\\/(\\d{{4}}-\\d{{2}}-\\d{{2}})\\.html$/)))location.replace('/biz/index.html?date='+m[1]+h);
else if((m=p.match(/^\\/articles\\/(\\d{{4}})-(\\d{{2}})-(\\d{{2}}-[\\w]+)\\.html$/)))location.replace('/articles/'+m[1]+'/'+m[2]+'/'+m[1]+'-'+m[2]+'-'+m[3]+'.html'+location.search+h);
else if(R[p])location.replace(R[p]+h);}})();</script>
<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 없는 페이지입니다.</p></div>
<p><a class="u" href="/index.html">AI Link 홈으로 가기 ›</a></p>
<footer class="site"><span>{SITE_NAME}</span></footer></div>
</body>
</html>
"""
    write("404.html", out)


def write_site_meta(issues, biz):
    """data/meta/site.json 의 latest·issues·biz 를 갱신한다(다른 설정 키는 그대로 둔다).
    상단 바 '최신 제N호'와 지난 호 이전/다음 이동을 site.js 가 이 파일로 그리므로 기사 페이지는 매일 바뀌지 않는다."""
    p = os.path.join(ROOT, "data", "meta", "site.json")
    conf = site_conf()
    L = issues[-1]
    conf["latest"] = {"date": L["date"], "issue": L["issue"]}
    conf["issues"] = [[d["date"], d["issue"]] for d in issues]
    conf["biz"] = [[d["date"], d.get("issue", 0)] for d in biz]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(conf, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def clip(t, n=140):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n - 1] + "…"


def build_search(issues, arts, extra=()):
    """search-index.json: 검색에 필요한 필드만 둔다(본문 전체는 넣지 않음).
    id, t 제목, s 분야, y 유형, d 날짜(YYYY.MM.DD), r 국가·지역, m 핵심 요약 한 줄."""
    L = issues[-1]
    idx = [{"id": a["id"], "t": a["title"], "s": a["sec"], "y": a["type"], "d": short(a["date"]), "r": a["region"],
            "m": clip(a["summary"])} for a in arts] + list(extra)
    write("search-index.json", json.dumps(idx, ensure_ascii=False, separators=(",", ":")))
    opts_s = "".join(f'<option>{E(n)}</option>' for n, _ in SECTORS)
    opts_t = "".join(f'<option>{E(t)}</option>' for t in TYPES + ["Global Business Trend"])
    fld = "height:44px;border:1.5px solid var(--ink);padding:0 12px;font:16px 'Noto Sans KR',sans-serif;background:var(--bg);color:var(--ink)"
    out = head(f"검색 · {SITE_NAME}", "") + header("", L) + f"""
<div class="page-head"><h1>기사 검색</h1><p>제목·핵심 요약·분야·유형·지역에서 찾습니다</p></div>
<form class="filters" role="search" onsubmit="return false" data-searchpage>
<input id="sq" type="search" placeholder="검색어" aria-label="검색어" style="{fld};flex:1 1 260px">
<select id="ss" aria-label="분야" style="{fld}"><option value="">전체 분야</option>{opts_s}</select>
<select id="st" aria-label="유형" style="{fld}"><option value="">전체 유형</option>{opts_t}</select>
</form>
<p class="meta" id="cnt"></p>
<ul class="list" id="out"></ul>""" + footer()
    write("search.html", out)

def build_monthly_index(issues):
    L = issues[-1]
    files = sorted([f for f in glob.glob(os.path.join(ROOT, "monthly", "*.html")) if os.path.basename(f) != "index.html"], reverse=True)
    monthly = []
    for f in files:
        t = re.search(r"<title>(.*?)</title>", open(f, encoding="utf-8").read(), re.S)
        monthly.append((os.path.basename(f), t.group(1).strip() if t else os.path.basename(f)))
    rows = "".join(f'<li><span class="d">{E(n[:7].replace("-", "."))}</span><div><h3><a class="t" href="{E(n)}">{E(t)}</a></h3><p>Insight Report 포함</p></div></li>' for n, t in monthly)
    out = head(f"월간 리뷰 · {SITE_NAME}", "../") + header("../", L, "monthly") + f"""
<div class="page-head"><h1>월간 리뷰</h1><p>매월 첫 영업일 발행 · 한 달의 핵심 흐름과 Insight Report</p></div>
<ul class="list">{rows}</ul>
{'' if monthly else '<p class="empty-msg">첫 호(2026년 11월호)는 12월 1일(화)에 발행됩니다.</p>'}""" + footer()
    write("monthly/index.html", out)
    return monthly


def build_letter_index(issues):
    L = issues[-1]
    rows = "".join(f'<li><span class="d">{short(d["date"])}</span><div><h3><a class="t" href="index.html?date={d["date"]}">제{d["issue"]}호 · {E(kdate(d["date"]))}</a></h3><p>{E(" · ".join(p["title"] for p in d["picks"][:3]))}</p></div></li>' for d in reversed(issues))
    out = head(f"지난 호 · {SITE_NAME}", "") + header("", L) + f"""
<div class="page-head"><h1>지난 호</h1><p>Daily Letter 전체 {len(issues)}호 · 최신순</p></div>
<ul class="list">{rows}</ul>""" + footer()
    write("letters.html", out)


def main():
    issues, arts = load()
    monthly = build_monthly_index(issues)
    import biz as BZ
    biz, biz_items = BZ.build_biz(sys.modules[__name__], issues, arts)
    build_home(issues, arts, monthly, BZ.home_block(biz))
    build_sectors(issues, arts)
    build_articles(issues, arts)
    build_bookmarks(issues)
    build_404(BZ.player_redirects(biz_items))
    write_site_meta(issues, biz)
    build_search(issues, arts, BZ.search_entries(biz_items, short))
    build_letter_index(issues)
    print(f"built: {len(issues)} issue(s), {len(arts)} article(s), {len(monthly)} monthly, {len(biz)} biz")


if __name__ == "__main__":
    main()
