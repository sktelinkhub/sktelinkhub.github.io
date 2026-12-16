"""월간 리뷰의 'Global Business Trend' 섹션(사용자 요청, 2026-12-16).

대상 월(직전월)에 기회 가설 보드에서 '추진 검토' 판정을 받은 가설만 모아 보여 준다.
데이터는 data/meta/hypotheses.json 의 history 에서 읽는다(대상 월 날짜에 verdict "추진 검토" 기록이 있는 가설).

사용법(월간 작업):
    import sys; sys.path.insert(0, "scripts")
    from monthly_biz import site_html, mail_block, text_block
    site_html(2026, 12)   # monthly/YYYY-MM.html 에 넣을 <section id="biz"> (참고 출처 앞)
    mail_block(2026, 12)  # templates/mail_monthly.html 의 {{BIZ_BLOCK}} 자리에 넣을 메일 HTML
    text_block(2026, 12)  # 메일 text 버전에 넣을 줄
"""
import html
import json
import os

E = html.escape
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://sktelinkhub.github.io/"
F = "font-family:'NanumSquare','나눔스퀘어','NanumSquareOTF','Malgun Gothic','맑은 고딕',sans-serif;"


def picks(year, month):
    """대상 월에 '추진 검토'로 판정된 가설 목록(판정일 순)."""
    ym = f"{year}-{month:02d}"
    H = json.load(open(os.path.join(ROOT, "data/meta/hypotheses.json"), encoding="utf-8"))
    out = []
    for h in H["hypotheses"]:
        hits = [x for x in h.get("history", []) if x.get("verdict") == "추진 검토" and str(x.get("date", "")).startswith(ym)]
        if hits:
            out.append((hits[-1]["date"], h))
    out.sort(key=lambda x: x[0])
    return out


def _meaning(h):
    return h.get("impact") if h.get("fit") == "미보유 분야" and h.get("impact") else h.get("why", "")


def _counts(h):
    mk = h.get("market") or {}
    return len(mk.get("cases") or []), len(mk.get("counter") or []), len(mk.get("size") or [])


def site_html(year, month):
    ps = picks(year, month)
    head = (f'<section id="biz"><div class="label"><h2>Global Business Trend</h2>'
            f'<span>{year}년 {month}월 기회 가설 보드에서 \'추진 검토\'로 판정된 가설 · '
            f'<a href="../biz/opportunities.html">기회 가설 보드 ›</a></span></div>')
    if not ps:
        return head + f'<p class="mr-biz-none">{month}월에 \'추진 검토\'로 판정된 기회 가설은 없습니다.</p></section>'
    items = []
    for d, h in ps:
        c, n, s = _counts(h)
        now = h.get("verdict", "")
        later = f' · 이후 \'{E(now)}\'(으)로 변경' if now != "추진 검토" else ""
        fit = h.get("fit", "")
        rel = f'{E(fit)} · {E("·".join(h.get("biz") or []))}' if fit else ""
        mean = _meaning(h)
        items.append(
            f'<li><div class="mr-biz-meta"><span class="mr-biz-v">추진 검토</span>'
            f'<span>{E(d[5:].replace("-", "/"))} 판정{later}</span>{"<span>" + rel + "</span>" if rel else ""}</div>'
            f'<h3><a href="../biz/hypotheses/{E(h["id"])}.html">{E(h["name"])}</a></h3>'
            f'<p><b>판정 이유</b> {E(h.get("reason", ""))}</p>'
            + (f'<p><b>{"기존 사업 영향" if fit == "미보유 분야" else "우리 사업에 의미"}</b> {E(mean)}</p>' if mean else "")
            + f'<p class="mr-biz-cnt">시장 검증: 실제 사례 {c} · 반대 근거 {n} · 규모 {s} · '
            f'<a href="../biz/hypotheses/{E(h["id"])}.html">보고서 보기 →</a></p></li>')
    return head + f'<ol class="mr-biz">{"".join(items)}</ol></section>'


def mail_block(year, month):
    ps = picks(year, month)
    ym = f"{year}-{month:02d}"
    out = (f'<tr><td style="height:34px;line-height:34px;font-size:1px">&nbsp;</td></tr>'
           f'<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse"><tr>'
           f'<td style="{F}white-space:nowrap;font-size:12px;line-height:16px;letter-spacing:2.5px;color:#141414;font-weight:bold;padding-right:14px">GLOBAL BUSINESS TREND</td>'
           f'<td width="100%" style="width:100%"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td style="border-top:1px solid #ebebeb;height:1px;line-height:1px;font-size:1px">&nbsp;</td></tr></table></td></tr></table></td></tr>'
           f'<tr><td style="{F}padding:8px 0 2px 0;font-size:13px;line-height:20px;color:#8c8c8c">{month}월 기회 가설 보드에서 \'추진 검토\'로 판정된 가설</td></tr>')
    if not ps:
        return out + f'<tr><td style="{F}padding:14px 0 18px 0;font-size:15px;line-height:23px;color:#6b6b6b">{month}월에 \'추진 검토\'로 판정된 기회 가설은 없습니다.</td></tr>'
    for i, (d, h) in enumerate(ps):
        last = i == len(ps) - 1
        bb = "" if last else "border-bottom:1px solid #ebebeb;"
        url = f'{SITE}biz/hypotheses/{h["id"]}.html'
        rel = "·".join(h.get("biz") or [])
        out += (f'<tr><td style="{F}padding:16px 0 15px 0;{bb}">'
                f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse"><tr>'
                f'<td style="{F}font-size:12px;line-height:18px;font-weight:bold;color:#166534;letter-spacing:1px">추진 검토</td>'
                f'<td style="{F}font-size:12px;line-height:18px;color:#b5b5b5;padding:0 9px">|</td>'
                f'<td style="{F}font-size:12px;line-height:18px;color:#8c8c8c;font-weight:bold">{E(d[5:].replace("-", "/"))} 판정{(" · " + E(rel)) if rel else ""}</td></tr></table>'
                f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse">'
                f'<tr><td style="{F}padding-top:7px;font-size:17px;line-height:26px"><a href="{url}" style="{F}color:#141414;font-weight:bold;text-decoration:none">{E(h["name"])}</a></td></tr>'
                f'<tr><td style="{F}padding-top:5px;font-size:14px;line-height:22px;color:#6b6b6b">{E(h.get("reason", ""))}</td></tr>'
                f'</table></td></tr>')
    out += (f'<tr><td style="{F}padding:4px 0 10px 0;font-size:13px;line-height:20px">'
            f'<a href="{SITE}monthly/{ym}.html#biz" style="{F}color:#2e6f8e;text-decoration:none;font-weight:bold">Global Business Trend 섹션 전체 보기 →</a></td></tr>')
    return out


def text_block(year, month):
    ps = picks(year, month)
    lines = [f"[Global Business Trend] {month}월 기회 가설 보드 '추진 검토' 판정"]
    if not ps:
        lines.append(f"- {month}월에 '추진 검토'로 판정된 기회 가설은 없습니다.")
    for d, h in ps:
        lines.append(f"- {h['name']} ({d[5:].replace('-', '/')} 판정)")
        lines.append(f"  {h.get('reason', '')}")
        lines.append(f"  {SITE}biz/hypotheses/{h['id']}.html")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    y, m = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (2026, 12)
    print(text_block(y, m))
