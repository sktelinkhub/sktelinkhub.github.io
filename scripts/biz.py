"""사업 인텔리전스(Business Intelligence) 페이지 빌드.

data/biz/YYYY-MM-DD.json 을 읽어
  - biz/index.html            최신 호 + 지난 호
  - biz/YYYY-MM-DD.html       호별 페이지
  - biz/<부문>.html           부문별 모아보기
  - articles/YYYY-MM-DD-5N.html  분석 상세 (N = 부문 순서 1~5)
를 만든다. 스키마는 README.md "사업 인텔리전스" 절 참고.
"""
import glob
import json
import os
from html import escape as E

BIZ_THEMES = [
    ("INTL_COMM", "국제통신", "intl"),
    ("SATELLITE", "위성통신", "satellite"),
    ("MVNO", "MVNO", "mvno"),
    ("SMART_CARD", "Smart Card", "smartcard"),
    ("EMERGING_OPPORTUNITY", "신사업 시그널", "emerging"),
]
THEME = {k: (t, s, i) for i, (k, t, s) in enumerate(BIZ_THEMES, 1)}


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
            f'<h3><a href="{R}articles/{it["id"]}.html">{E(it["headline"])}</a></h3>'
            f'<p class="bz-sum">{E(summary_of(it))}</p>{opp}</article>')


def signal_box(items, R):
    hot = [it for it in items if it["score"] >= 4]
    if not hot:
        return ""
    rows = "".join(f'<li><a href="{R}articles/{it["id"]}.html"><span class="bz-theme">{E(it["theme"])}</span>{E(it["headline"])}'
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


def build_biz(B, issues_daily, arts):
    """B: build 모듈(head/header/footer/write/kdate/md/short 등 재사용)."""
    root = B.ROOT
    biz = load_biz(root)
    L = issues_daily[-1]
    chips = "".join(f'<a href="{{R}}biz/{s}.html">{E(t)}</a>' for _, t, s in BIZ_THEMES)

    # 부문별 페이지
    all_items = sorted([it for d in biz for it in d["items"]], key=lambda x: x["id"], reverse=True)
    for key, title, slug in BIZ_THEMES:
        its = [it for it in all_items if it["key"] == key]
        rows = "".join(f'<li><span class="d">{B.short(it["idate"])}</span><div><span class="kick s">{E(title)} · 중요도 {stars(it["score"])}</span>'
                       f'<h3><a class="t" href="../articles/{it["id"]}.html">{E(it["headline"])}</a></h3><p>{E(summary_of(it))}</p></div></li>' for it in its)
        out = B.head(f"{title} · 사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
<div class="crumb"><a href="../index.html">홈</a> › <a href="index.html">사업 인텔리전스</a></div>
<div class="page-head"><h1>{E(title)}</h1><p>사업 인텔리전스 · {E(title)} 부문 분석 전체 {len(its)}건 · 최신순</p></div>
<div class="secchips bz-chips">{chips.replace('{R}', '../')}</div>
<ul class="list">{rows}</ul>
{'' if its else '<p class="empty-msg">아직 분석이 없습니다.</p>'}""" + B.footer()
        B.write(f"biz/{slug}.html", out)

    # 호별 + 목록(index)
    past = "".join(f'<li><span class="d">{B.short(d["date"])}</span><div><h3><a class="t" href="{d["date"]}.html">{E(B.kdate(d["date"]))} 사업 인텔리전스</a></h3>'
                   f'<p>{E(" · ".join(it["headline"] for it in d["items"][:2]))}</p></div></li>' for d in reversed(biz))
    for i, d in enumerate(biz):
        out = B.head(f"{B.kdate(d['date'])} 사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
<div class="crumb"><a href="../index.html">홈</a> › <a href="index.html">사업 인텔리전스</a></div>
<div class="page-head"><h1>사업 인텔리전스</h1><p>{E(B.kdate(d['date']))} · 수집 범위 {E(d.get('range', ''))}</p></div>
{issue_body(d, '../')}""" + B.footer()
        B.write(f"biz/{d['date']}.html", out)
    if biz:
        d = biz[-1]
        latest = f"""<div class="label"><h2>최신 호</h2><span>{E(B.kdate(d['date']))} · 수집 범위 {E(d.get('range', ''))} · <a href="{d['date']}.html">이 호만 보기</a></span></div>
{issue_body(d, '../')}"""
    else:
        latest = '<p class="empty-msg">첫 호는 2026년 12월 1일(화) 아침에 발행됩니다.</p>'
    out = B.head(f"사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
<div class="page-head"><h1>사업 인텔리전스</h1><p>국제통신 · 위성통신 · MVNO · Smart Card · 신사업 시그널 — 평일 아침, 원문을 확인한 사업 관점 분석</p></div>
<div class="secchips bz-chips">{chips.replace('{R}', '../')}</div>
{latest}
<div class="label"><h2>지난 호</h2></div><ul class="list">{past or '<li><span></span><p>아직 없습니다.</p></li>'}</ul>""" + B.footer()
    B.write("biz/index.html", out)

    # 상세 페이지
    amap = {x["id"]: x for x in all_items}
    back = {}
    for x in all_items:
        for f in x.get("follows", []):
            back.setdefault(f, []).append(x["id"])
    for d in biz:
        for it in d["items"]:
            R = "../"
            chain_src = dict(id=it["id"], follows=it["follows"])
            chain = B.story_chain(chain_src | {"date": it["idate"], "idate": it["idate"]},
                                  {k: v | {"title": v["headline"], "date": v["idate"]} for k, v in amap.items()}, back)
            story = B.story_html({"id": it["id"]}, chain)
            share_src = {"id": it["id"], "title": it["headline"], "points": [summary_of(it)]}
            market = "".join(f"<p>{E(p)}</p>" for p in it["market"] if p)
            imp = "".join(f"<li>{E(p)}</li>" for p in it["implications"] if p)
            imp = f'<h2 class="imp">시사점</h2><ol class="bz-imp">{imp}</ol>' if imp else ""
            cases = "".join(
                f'<li>{"<b>" + E(c["who"]) + "</b> " if c.get("who") else ""}{E(c.get("what", ""))}'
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
            others = "".join(f'<li><a href="{x["id"]}.html"{" aria-current=page" if x["id"] == it["id"] else ""}>'
                             f'<span><span class="t">{E(x["headline"])}</span><small>{E(x["theme"])} · {stars(x["score"])}</small></span></a></li>' for x in d["items"])
            out = B.head(f"{it['headline']} · 사업 인텔리전스 · {B.SITE_NAME}", R) + B.header(R, L, "biz") + f"""
<div class="crumb"><a href="{R}index.html">홈</a> › <a href="{R}biz/index.html">사업 인텔리전스</a> › <a href="{R}biz/{it['slug']}.html">{E(it['theme'])}</a></div>
<header class="post-head">
<span class="kick">사업 인텔리전스 · {E(it['theme'])} · 중요도 <span class="bz-star">{stars(it['score'])}</span></span>
<h1>{E(it['headline'])}</h1>
<div class="post-meta"><span class="meta">{E(B.kdate(it['idate']))} · <a class="u" href="{R}biz/{it['idate']}.html">이 호 전체 보기</a></span>{B.share_bar(share_src, "icons")}</div>
</header>
<div class="post-grid">
<div>
<article class="post">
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
<section class="side-box"><h2>이 호의 사업 인텔리전스 <a href="{R}biz/{it['idate']}.html">전체 ›</a></h2><ul>{others}</ul></section>
<section class="side-box"><h2>부문별 보기</h2><div class="secchips">{chips.replace('{R}', R)}</div></section>
</aside>
</div>
""" + B.SHARE_JS + B.kakao_js() + B.hit_js(it["id"]) + B.footer()
            B.write(f"articles/{it['id']}.html", out)
    return biz, all_items


def home_block(biz):
    """홈 화면용 사업 인텔리전스 블록 (최신 호)."""
    if not biz:
        return ""
    d = biz[-1]
    rows = "".join(f'<li><a href="articles/{it["id"]}.html"><span class="bz-theme">{E(it["theme"])}</span>'
                   f'<span class="t">{E(it["headline"])}</span><span class="bz-star">{stars(it["score"])}</span></a></li>' for it in d["items"])
    return (f'<div class="label"><h2>사업 인텔리전스</h2><span>{E(d["date"][5:].replace("-", "/"))} · <a href="biz/index.html">전체 보기 ›</a></span></div>'
            f'<ul class="bz-home">{rows}</ul>')


def search_entries(all_items, short):
    return [{"id": it["id"], "t": it["headline"], "s": it["theme"], "y": "사업 인텔리전스", "d": short(it["idate"]),
             "x": " ".join(it["market"] + it["implications"] + [case_text(it), it["opportunity"]] + [str(v) for v in it["opp_detail"].values()])} for it in all_items]
