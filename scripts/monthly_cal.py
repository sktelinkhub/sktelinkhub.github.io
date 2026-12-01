import calendar, html, re, sys
E=html.escape
def cal_html(year, month, events, more, intro=""):
    """events: {day: [(label,url),...]}, more: [(when,label,url,srcname)]"""
    wd="월화수목금토일"
    rows=[]
    for week in calendar.Calendar(0).monthdayscalendar(year, month):
        tds=[]
        for i,d in enumerate(week):
            if d==0: tds.append('<td class="out"></td>'); continue
            ev=events.get(d,[])
            cls="has" if ev else "e"
            lis="".join(f'<li><a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a></li>' for t,u in ev)
            tds.append(f'<td class="{cls}"><span class="d">{d}</span><span class="wd">{month}월 {d}일 ({wd[i]})</span>' + (f"<ul>{lis}</ul>" if lis else "") + "</td>")
        rows.append("<tr>"+"".join(tds)+"</tr>")
    head="".join(f"<th>{c}</th>" for c in wd)
    out=f'<section id="next"><div class="label"><h2>다음 달 주목할 일정</h2><span>{year}년 {month}월</span></div>\n'
    out+=f'<table class="mr-cal"><thead><tr>{head}</tr></thead><tbody>\n'+"\n".join(rows)+'\n</tbody></table>\n'
    if more:
        out+='<div class="mr-cal-more"><h3>날짜 미정·이후 일정</h3><ul class="mr-next">\n'
        for w,t,u,s in more:
            out+=f'<li><b>{E(w)}</b><span>{E(t)} <a class="u" href="{E(u)}" target="_blank" rel="noopener" style="color:var(--slate);font-size:14px">[{E(s)}]</a></span></li>\n'
        out+='</ul></div>\n'
    return out+'</section>'
