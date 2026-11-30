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


def list_row(it, B, show_theme):
    hay = " ".join([it["headline"], it["theme"], summary_of(it), it["opportunity"], case_text(it)] + it["implications"]
                   + [str(v) for v in it["opp_detail"].values()]).lower()
    opp = f'<p class="bz-opp"><b>잠재 기회</b>{E(it["opportunity"])}</p>' if it["opportunity"] else ""
    return (f'<li data-q="{E(hay)}"><span class="d">{B.short(it["idate"])}</span><div>'
            f'<div class="bz-meta">{"<span class=bz-theme>" + E(it["theme"]) + "</span>" if show_theme else ""}'
            f'<span class="bz-star" aria-label="중요도 {it["score"]}점">{stars(it["score"])}</span></div>'
            f'<h3><a class="t" href="../articles/{it["id"]}.html">{E(it["headline"])}</a></h3>'
            f'<p>{E(summary_of(it))}</p>{opp}</div></li>')


LIST_JS = """<script>
(function(){
document.querySelectorAll('[data-bzlist]').forEach(function(w){
  var rows=[].slice.call(w.querySelectorAll('.bz-list>li')); if(!rows.length){w.querySelector('.bz-tool').hidden=true;return;}
  var inp=w.querySelector('input'), sel=w.querySelector('select'), pager=w.querySelector('.bz-pager'),
      none=w.querySelector('.bz-none'), page=1, size=5;
  try{var v=localStorage.getItem('bzSize'); if(v){size=+v; sel.value=v;}}catch(e){}
  function hits(){var q=inp.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
    return rows.filter(function(r){var h=r.getAttribute('data-q');return q.every(function(t){return h.indexOf(t)>-1;});});}
  function btn(label,p,dis,cur,aria){var b=document.createElement('button');b.type='button';b.textContent=label;
    if(aria)b.setAttribute('aria-label',aria); if(dis)b.disabled=true; if(cur){b.className='on';b.setAttribute('aria-current','page');}
    b.onclick=function(){page=p;draw();w.scrollIntoView({block:'start',behavior:'smooth'});}; pager.appendChild(b);}
  function draw(){var h=hits(), pages=Math.max(1,Math.ceil(h.length/size)); if(page>pages)page=pages;
    rows.forEach(function(r){r.hidden=true;}); h.slice((page-1)*size,page*size).forEach(function(r){r.hidden=false;});
    none.hidden=h.length>0;
    pager.innerHTML=''; if(pages<2)return;
    btn('‹',page-1,page===1,false,'이전 페이지');
    var a=Math.max(1,page-2), b=Math.min(pages,a+4); a=Math.max(1,b-4);
    for(var i=a;i<=b;i++)btn(String(i),i,false,i===page);
    btn('›',page+1,page===pages,false,'다음 페이지');}
  inp.addEventListener('input',function(){page=1;draw();});
  w.querySelector('form').addEventListener('submit',function(){page=1;draw();});
  sel.addEventListener('change',function(){size=+sel.value;page=1;try{localStorage.setItem('bzSize',sel.value);}catch(e){}draw();});
  draw();
});
})();
</script>"""


def issue_carousel(biz, B):
    panes = "".join(f'<div class="bz-ipane" data-title="{E(B.kdate(d["date"]))}" data-range="{E(d.get("range", ""))}" data-href="{d["date"]}.html"'
                    f'{"" if i == len(biz) - 1 else " hidden"}>{issue_body(d, "../")}</div>' for i, d in enumerate(biz))
    return f"""<section class="bz-issues" data-issues>
<div class="bz-inav"><button type="button" class="bz-arrow" data-go="-1" aria-label="이전 호">‹</button>
<div class="bz-ititle"><h2></h2><span></span></div>
<button type="button" class="bz-arrow" data-go="1" aria-label="다음 호">›</button></div>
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


DASH_JS = r"""<script>
(function(){
var D=window.BZ; if(!D)return;
function day(s){var p=s.split('-');return new Date(+p[0],p[1]-1,+p[2]);}
var today=new Date(); today=new Date(today.getFullYear(),today.getMonth(),today.getDate());
function ago(s){return Math.round((today-day(s))/864e5);}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function stars(n){return '★★★★★'.slice(0,n)+'☆☆☆☆☆'.slice(0,5-n);}
var TN={}; D.themes.forEach(function(t){TN[t[0]]=t[1];});
function card(v,unit,label,sub){return '<div class="ncard"><strong class="nv">'+esc(v)+(unit?'<span class="unit">'+unit+'</span>':'')+'</strong><span class="nl">'+esc(label)+'</span><span class="ns">'+esc(sub)+'</span></div>';}
document.querySelectorAll('[data-dash]').forEach(function(w){
  var key=w.getAttribute('data-dash'), P=30;
  function draw(){
    var all=D.items.filter(function(x){return key==='ALL'||x.k===key;});
    var cur=all.filter(function(x){var a=ago(x.d);return a>=0&&a<P;}), prev=all.filter(function(x){var a=ago(x.d);return a>=P&&a<2*P;});
    var hot=cur.filter(function(x){return x.s>=4;}), avg=cur.length?(cur.reduce(function(a,x){return a+x.s;},0)/cur.length).toFixed(1):'–';
    var per='최근 '+P+'일';
    var k=card(cur.length,'건','분석 건수',per)+card(hot.length,'건','주목 시그널 (★4 이상)',per)+card(avg,cur.length?'점':'','평균 중요도','5점 만점');
    if(key==='ALL'){var c={};cur.forEach(function(x){c[x.k]=(c[x.k]||0)+1;});var best=Object.keys(c).sort(function(a,b){return c[b]-c[a];})[0];
      var tops=best?Object.keys(c).filter(function(x){return c[x]===c[best];}):[];
      k+=card(!best?'–':(tops.length>1?'동률':TN[best]),'','가장 활발한 부문',!best?'분석 없음':(tops.length>1?tops.length+'개 부문 각 '+c[best]+'건':c[best]+'건'));}
    else{var dlt=cur.length-prev.length;k+=card((dlt>0?'+':'')+dlt,'건','직전 '+P+'일 대비',' 직전 '+prev.length+'건 → 최근 '+cur.length+'건');}
    w.querySelector('.bz-kpi').innerHTML=k;
    var ch=w.querySelector('.bz-chart'), h='';
    if(key==='ALL'){w.querySelector('.bz-ch-t').textContent='부문별 분석 건수 · 평균 중요도';
      var mx=1;D.themes.forEach(function(t){var n=cur.filter(function(x){return x.k===t[0];}).length;if(n>mx)mx=n;});
      D.themes.forEach(function(t){var xs=cur.filter(function(x){return x.k===t[0];}),n=xs.length,av=n?(xs.reduce(function(a,x){return a+x.s;},0)/n).toFixed(1):'–';
        h+='<div class="hb"><span class="hl">'+esc(t[1])+'</span><span class="ht"><i style="width:'+(n/mx*100)+'%"></i></span><span class="hv">'+n+'건 · ★'+av+'</span></div>';});
    }else{w.querySelector('.bz-ch-t').textContent='기간별 분석 건수 추이';
      var nb={15:5,30:6,90:6}[P], step=P/nb, mx2=1, bk=[];
      for(var i=nb-1;i>=0;i--){var lo=i*step,hi=(i+1)*step,xs=cur.filter(function(x){var a=ago(x.d);return a>=lo&&a<hi;});
        var st=new Date(today-(hi-1)*864e5);bk.push({n:xs.length,hot:xs.filter(function(x){return x.s>=4;}).length,l:(st.getMonth()+1)+'/'+st.getDate()});if(xs.length>mx2)mx2=xs.length;}
      h='<div class="vb">'+bk.map(function(b){return '<div class="vc"><span class="vv">'+b.n+'</span><span class="vt"><i style="height:'+(b.n/mx2*100)+'%"></i>'+(b.hot?'<i class="hot" style="height:'+(b.hot/mx2*100)+'%"></i>':'')+'</span><span class="vl">'+b.l+'~</span></div>';}).join('')+'</div><p class="bz-legend"><i></i>분석 건수 <i class="hot"></i>★4 이상</p>';}
    ch.innerHTML=h;
    var ol=w.querySelector('.bz-dlist'), lt=w.querySelector('.bz-li-t'), rows;
    if(key==='ALL'){lt.textContent='주목 시그널 Top 5';
      rows=cur.slice().sort(function(a,b){return b.s-a.s||(a.d<b.d?1:-1);}).filter(function(x){return x.s>=4;}).slice(0,5).map(function(x){
        return '<li><a href="../articles/'+x.id+'.html"><span class="bz-theme">'+esc(x.t)+'</span>'+esc(x.h)+'</a><small>'+x.d.slice(5).replace('-','/')+' · '+stars(x.s)+'</small></li>';});
    }else{lt.textContent='최근 잠재 기회';
      rows=cur.filter(function(x){return x.o;}).slice(0,5).map(function(x){
        return '<li><a href="../articles/'+x.id+'.html">'+esc(x.o)+'</a><small>'+x.d.slice(5).replace('-','/')+(x.g?' · 대상 사업: '+esc(x.g):'')+'</small></li>';});}
    ol.innerHTML=rows.length?rows.join(''):'<li class="none">'+(key==='ALL'?'이 기간에 ★4 이상 시그널이 없습니다.':'이 기간에 정리된 잠재 기회가 없습니다.')+'</li>';
    w.querySelector('.bz-pn').textContent=P;
    var T=(D.trend.periods||{})[String(P)]||{}, tx=T[key]||[];
    w.querySelector('.bz-trend ul').innerHTML=tx.length?tx.map(function(t){return '<li>'+esc(t)+'</li>';}).join(''):'<li class="none">이 기간의 흐름 분석은 다음 발행 때 갱신됩니다.</li>';
    w.querySelector('.bz-trend small').textContent=D.trend.updated?('분석 기준일 '+D.trend.updated.replace(/-/g,'.')+(D.trend.basis?' · '+D.trend.basis:'')):'';
  }
  w.querySelectorAll('.bz-period button').forEach(function(b){b.onclick=function(){P=+b.getAttribute('data-p');
    w.querySelectorAll('.bz-period button').forEach(function(x){x.classList.toggle('on',x===b);});draw();};});
  draw();
});
document.querySelectorAll('[data-issues]').forEach(function(w){
  var ps=[].slice.call(w.querySelectorAll('.bz-ipane')), i=ps.length-1, pv=w.querySelector('[data-go="-1"]'), nx=w.querySelector('[data-go="1"]');
  function show(){ps.forEach(function(p,j){p.hidden=j!==i;});var p=ps[i];
    w.querySelector('.bz-ititle h2').textContent=p.getAttribute('data-title');
    w.querySelector('.bz-ititle span').innerHTML='수집 범위 '+esc(p.getAttribute('data-range'))+' · <a href="'+p.getAttribute('data-href')+'">이 호 페이지 ›</a>';
    pv.disabled=i===0; nx.disabled=i===ps.length-1;}
  pv.onclick=function(){if(i>0){i--;show();}}; nx.onclick=function(){if(i<ps.length-1){i++;show();}};
  if(ps.length)show();
});
})();
</script>"""


def build_biz(B, issues_daily, arts):
    """B: build 모듈(head/header/footer/write/kdate/md/short 등 재사용)."""
    root = B.ROOT
    biz = load_biz(root)
    L = issues_daily[-1]
    chips = "".join(f'<a href="{{R}}biz/{s}.html">{E(t)}</a>' for _, t, s in BIZ_THEMES)

    # 탭 + 목록 페이지 (전체 = biz/index.html, 부문별 = biz/<slug>.html)
    all_items = sorted(sorted([it for d in biz for it in d["items"]], key=lambda x: x["id"]), key=lambda x: x["idate"], reverse=True)
    tabs_def = [("ALL", "전체", "index")] + [(k, t, s) for k, t, s in BIZ_THEMES]
    dash_data = dash_payload(biz, all_items, root)
    for key, title, slug in tabs_def:
        its = all_items if key == "ALL" else [it for it in all_items if it["key"] == key]
        tabs = "".join(f'<a href="{s2}.html"{" class=on aria-current=page" if s2 == slug else ""}>{E(t2)}'
                       f'<span>{len(all_items) if k2 == "ALL" else sum(1 for x in all_items if x["key"] == k2)}</span></a>'
                       for k2, t2, s2 in tabs_def)
        rows = "".join(list_row(it, B, key == "ALL") for it in its)
        lead = dash_html(key, title)
        if key == "ALL" and biz:
            lead += issue_carousel(biz[-60:], B)
        out = B.head(f"{'' if key == 'ALL' else title + ' · '}사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
<div class="crumb"><a href="../index.html">홈</a> › <a href="index.html">사업 인텔리전스</a></div>
<nav class="bz-tabs" aria-label="사업 부문">{tabs}</nav>
{lead}
<section class="bz-list-wrap" data-bzlist>
<div class="bz-tool">
<form class="bz-search" role="search" onsubmit="return false"><input type="search" placeholder="{E('전체' if key == 'ALL' else title)}에서 검색 (기업·키워드·기회)" aria-label="검색"><button type="submit">검색</button></form>
<label class="bz-size">보기 <select aria-label="한 페이지에 보기"><option value="5">5개씩</option><option value="10">10개씩</option><option value="15">15개씩</option><option value="20">20개씩</option></select></label>
</div>
<ul class="bz-list">{rows}</ul>
<p class="empty-msg bz-none" hidden>검색 결과가 없습니다.</p>
{'' if its else '<p class="empty-msg">아직 분석이 없습니다.</p>'}
<nav class="bz-pager" aria-label="페이지"></nav>
</section>
""" + dash_data + DASH_JS + LIST_JS + B.footer()
        B.write(f"biz/{slug}.html", out)

    # 호별 + 목록(index)
    past = "".join(f'<li><span class="d">{B.short(d["date"])}</span><div><h3><a class="t" href="{d["date"]}.html">{E(B.kdate(d["date"]))} 사업 인텔리전스</a></h3>'
                   f'<p>{E(" · ".join(it["headline"] for it in d["items"][:2]))}</p></div></li>' for d in reversed(biz))
    issue_tabs = "".join(f'<a href="{s2}.html">{E(t2)}</a>' for _, t2, s2 in tabs_def)
    for i, d in enumerate(biz):
        prv = f'<a class="bz-arrow" href="{biz[i-1]["date"]}.html" aria-label="이전 호">‹</a>' if i > 0 else '<span class="bz-arrow off">‹</span>'
        nxt = f'<a class="bz-arrow" href="{biz[i+1]["date"]}.html" aria-label="다음 호">›</a>' if i < len(biz) - 1 else '<span class="bz-arrow off">›</span>'
        out = B.head(f"{B.kdate(d['date'])} 사업 인텔리전스 · {B.SITE_NAME}", "../") + B.header("../", L, "biz") + f"""
<div class="crumb"><a href="../index.html">홈</a> › <a href="index.html">사업 인텔리전스</a> › {E(B.kdate(d['date']))}</div>
<nav class="bz-tabs" aria-label="사업 부문">{issue_tabs}</nav>
<section class="bz-issues"><div class="bz-inav">{prv}<div class="bz-ititle"><h2>{E(B.kdate(d['date']))}</h2><span>수집 범위 {E(d.get('range', ''))}</span></div>{nxt}</div>
{issue_body(d, '../')}</section>""" + B.footer()
        B.write(f"biz/{d['date']}.html", out)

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
