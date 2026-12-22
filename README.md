# AI Link

SK텔링크 팀을 위한 AI 소식 포털입니다. 평일 아침 Daily Letter, 매월 첫 영업일 월간 리뷰를 발행합니다.
사이트: https://sktelinkhub.github.io/

## 구조
- `data/YYYY-MM-DD.json` — 호별 데이터 (Today's Pick 5건 + 분야별 소식). 형식은 기존 파일 참고.
  - picks[]: sec, type, region, date(M/D), title, points[3], why, sources[{name,url}]
  - others[]: sec, type, region, date(M/D), title, summary(1문장), detail(2~3문장), src_name, src_url, (선택) more_sources[{name,url}]
  - sec 값(정확히): ICT/통신(위성통신·우주 인프라 포함), 미디어, AI/빅데이터, 모빌리티, 로봇, 헬스케어, 소비재, 금융, 제조·에너지, 공공·정책
  - (상세 페이지용, picks·others 공통) subtitle(소제목 1줄), body[](상세 본문 문단: Pick 4~6개, 분야별 2~3개), implications[](시사점 1~2문단)
    → 목록 화면은 points/why/summary만 쓰고, 기사 페이지는 subtitle/body/implications를 보여준다(목록과 같은 문장을 반복하지 말 것)
  - numbers[] (선택, 3~4개): value(예: "127%"), label(한 줄 설명), ref(연결 기사: Pick은 "p1"~"p5", 분야별은 "01"~), source(수치 출처 기관)
  - type 값: 도입, 활용, 결합·제휴, 인수·투자, 규제·정책, 기술·연구
- `scripts/build.py` — 아래 전부를 생성
  - `index.html` 홈, `search.html` + `search-index.json` 검색
  - `sectors/<slug>.html` 분야 페이지 10개
  - 기사 페이지는 연·월 폴더에 둔다: `articles/YYYY/MM/<YYYY-MM-DD>-p1..p5.html` Today's Pick 기사, `articles/YYYY/MM/<YYYY-MM-DD>-01..NN.html` 분야별 소식 기사(Global Business Trend `-5N` 도 같은 규칙). 경로는 build.py·biz.py 의 `apath(id)`, site.js 의 `ap(id)` 한 곳에서 만든다. 옛 주소 `/articles/<id>.html` 은 404.html 이 새 주소로 이동시킨다. 메일 템플릿의 기사 링크는 `articles/{{YYYY}}/{{MM}}/…`({{MM}} = 두 자리 월).
  - 호별 페이지(`YYYY-MM-DD.html`)는 만들지 않는다. 최신 호 = `index.html`(Today's Pick·숫자·분야별 소식 전체), 지난 호 = `index.html?date=YYYY-MM-DD`(`assets/site.js`가 `data/YYYY-MM-DD.json`을 읽어 그림). 메일의 "이번 호 전체 보기"도 이 주소를 쓴다.
  - `404.html`: 옛 주소 `/YYYY-MM-DD.html` → `/index.html?date=…`, `/biz/YYYY-MM-DD.html` → `/biz/index.html?date=…` 로 자동 이동(이미 보낸 메일 링크 보호)
  - `letters.html` 지난 호 목록, `bookmarks.html` 북마크(브라우저 localStorage)
  - `search-index.json`: 가벼운 필드만(id, t 제목, s 분야, y 유형, d 날짜, r 지역, m 요약 한 줄, p 사업자). 본문은 넣지 않는다.
  - `data/meta/site.json`: 빌드가 latest·issues·biz 키를 갱신(hit_url·kakao_key 설정은 유지). 상단 바 "최신 제N호"는 site.js가 이 파일로 그리므로 기사 페이지는 새 호가 나와도 다시 쓰이지 않는다.
  - `monthly/index.html` 월간 리뷰 목록 (`monthly/YYYY-MM.html`은 월간 작업이 직접 작성, 스타일은 `assets/site.css` 사용)
    - 월간 페이지 구성: 이달의 핵심 5가지(#core) → Insight Report ①②(#insight-1, #insight-2) → 다음 달 주목할 일정 달력(#next) → Global Business Trend(#biz) → 참고 출처(#sources). 분야별 리뷰·규제 동향 섹션은 두지 않는다.
    - Global Business Trend 섹션(#biz, 2026년 12월호부터): 대상 월에 기회 가설 보드에서 '추진 검토'로 판정된 가설만 정리한다. `scripts/monthly_biz.py`의 `site_html(year, month)`(페이지), `mail_block(year, month)`(메일 `{{BIZ_BLOCK}}` 자리), `text_block(year, month)`(메일 text)로 만든다. 해당 가설이 없으면 "없습니다" 안내가 들어간다.
    - 다음 달 일정 달력은 `scripts/monthly_cal.py`의 `cal_html(year, month, events, more)`로 만든다. events = {일: [(짧은 일정명, 출처 URL), ...]}, more = [("12월 초"·"연말"처럼 날짜 미정 표기, 일정명, 출처 URL, 출처 도메인), ...]. 스타일은 site.css의 `.mr-cal`(모바일에서는 일정 있는 날만 목록으로 표시).
- `assets/site.css` 공통 스타일, `assets/theme.js` 화면 모드·글자 크기 설정을 그리기 전에 적용(head에서 defer 없이), `assets/site.js` 공통 스크립트(화면 모드 토글·맨 위로·글자 크기·제목+링크 복사, 페이지에 인라인 스크립트를 넣지 않는다: 검색·필터·지난 호·공유·유용해요·조회·북마크·읽음 표시), `assets/sktelink-logo.png` CI

## 발행 절차
1. `data/`에 새 JSON 추가
2. `python3 scripts/build.py`
3. commit & push → GitHub Pages 자동 반영

## 조회수·유용해요 (많이 본 소식)

- `data/meta/site.json` — `{"hit_url": "<Apps Script 웹 앱 /exec 주소>"}`. 값이 있으면 기사 페이지가 열릴 때 조회 신호를 보낸다(브라우저당 기사별 하루 1회).
- `data/meta/views.json` — 매일 작업이 Google 시트(hits·likes 탭: date, id, count)에서 오늘 포함 최근 15일 날짜 행만 기사별로 합산해 쓴다: `{"updated": "YYYY-MM-DD", "days": 15, "counts": {"기사ID": 조회수}, "likes": {"기사ID": 유용해요 수}}`.
- 홈 "많이 본 소식" 5건 = 최근 15일(최신 호 날짜 기준)에 발행된 Daily Letter 기사(Today's Pick + 분야별 소식, Global Business Trend 제외) 중 점수(조회수 + 유용해요×3) 높은 순 → 점수 있는 기사가 5건이 안 되면 최신 호부터 각 호 Pick 순위(1위들, 다음 2위들…)로 채움. 기간·가중치는 scripts/build.py 의 POP_DAYS·LIKE_W.

## 후속 보도 연결 (이 소식의 흐름)

- picks/others 각 항목에 선택 필드 `follows`: 이 소식이 이어받는 **이전 기사 ID** 배열 (예: `["2026-11-27-p1"]`). 같은 사건·같은 주체의 후속 전개일 때만 넣는다(단순히 같은 분야인 것은 제외).
- 빌드가 follows와 그 역방향을 따라 묶어, 묶음이 2건 이상이면 기사 페이지에 "이 소식의 흐름" 타임라인을 날짜순으로 보여 준다.

## 유용해요 (👍)

- 기사 끝 "유용해요" 버튼 → Apps Script `?a=like&id=…` → 같은 시트의 `likes` 탭(date, id, count). 브라우저당 기사별 1회.

## 발행 상태

- `mail/status.json` — 공휴일이라 발행하지 않는 날 매일 작업이 `{"date": "YYYY-MM-DD", "status": "holiday"}`로 덮어쓴다. 발송기는 9시까지 새 호가 없으면 경고 메일을 보내되, 이 파일이 오늘 날짜 holiday면 보내지 않는다.

## Global Business Trend (biz)

- 데이터: `data/biz/YYYY-MM-DD.json`
  ```
  {"date": "YYYY-MM-DD", "issue": N, "range": "YYYY.MM.DD ~ MM.DD",
   "themes": [ {"key": "INTL_COMM|SATELLITE|MVNO|SMART_CARD|EMERGING_OPPORTUNITY|THREAT_SIGNAL",
                "topic": "세부 주제 코드(scripts/biz.py TOPICS, 예: travel_esim, roaming, a2p_rcs)",
                "headline": "핵심 헤드라인", "score": 1~5,
                "market": ["시장 분석 문단", ...],          # 1~2문단, 첫 문장은 목록·메일 요약으로 쓰임
                "implications": ["시사점1", "시사점2", "시사점3"],  # 2~3개
                "cases": [{"who": "사업자", "what": "무엇을 어떻게(도입·확대·결합)", "name": "매체", "url": "..."}],  # 2~3개
                "opportunity": "잠재 기회 한 줄(30자 이내, 카드·메일용)",
                "opp_detail": {"target": "대상 사업", "partner": "협력 대상", "model": "추진 방식", "next": "검토할 첫 단계"},
                # 신사업·위협 시그널(EMERGING_OPPORTUNITY, THREAT_SIGNAL)만: 2026-12-22 사용자 요청
                "lens": "렌즈 이름(data/meta/lenses.json, 예: 기술 확산)",
                "ideas": ["우리 발상(신사업) 또는 방어·전환 방안(위협) 2~3개, 사실이 아닌 해석"],
                "checks": ["확인할 것 1~2개"],
                "impact": "(위협만) 우리 사업이 잠식되는 경로 1~2문장", "affected": ["(위협만) 위협받는 우리 사업"],
                "players": [{"name": "사업자명(표기 통일)", "role": "주체|제휴|사례", "country": "국가"}],  # 사업자 탭·사업자 페이지
                "sources": [{"name": "매체", "url": "..."}],  # 주요 분석 근거 원문
                "refs": [{"title": "함께 볼 뉴스 제목", "name": "매체", "url": "...", "note": "한 줄"}],  # 최대 2
                "follows": ["이전 Global Business Trend ID"] } ] }
  ```
  분석할 소식이 없는 부문은 themes에서 뺀다(페이지에 "없음"으로 표시).
- ID: `YYYY-MM-DD-5N` (N = 부문 순서: 1 국제통신, 2 위성통신, 3 MVNO, 4 Smart Card, 5 신사업 시그널, 6 위협 시그널). 상세 페이지는 `articles/YYYY/MM/<ID>.html`.
- 사업자: `biz/players.html`(목록), `biz/players/<slug>.html`(사업자별 타임라인). 사례의 사업자명은 자동 링크.
- 기회 보드: `biz/opportunities.html` = 기회 가설 보드(추진 검토 → 더 지켜봄 → 검증 전 → 기각, 판정이 바뀐 가설은 카드에 표시), 가설별 상세 보고서 `biz/hypotheses/<id>.html`. 데이터 `data/meta/hypotheses.json`, 설계·판정 기준은 `docs/opportunity-hypotheses.md`, 점검은 `python3 scripts/hyp_check.py`. Global Business Trend 작업은 매일 새 분석을 가설 signals 에 연결하거나 unassigned 에 넣고(가설 생성·판정 변경은 하지 않음), 기회 가설 검증 작업(월·목 오전)이 시장 전체를 따로 조사해 판정한다.
  - 기사별 상태·담당자·메모·우선순위·다음 확인일은 Notion "Global Business Trend 아카이브"에서 관리하고, Global Business Trend 작업이 매일 `data/meta/opps.json`으로 내려받아 근거 시그널 옆에 표시한다: `{"updated", "items": {"기사ID": {"status", "owner", "memo", "priority", "next", "notion"}}}`.
- 페이지: `biz/index.html`(최신 호+지난 호, 특정 호는 `biz/index.html?date=YYYY-MM-DD`; 호별 페이지는 만들지 않음), `biz/<intl|satellite|mvno|smartcard|emerging>.html`, `biz/players.html`(검색·부문·국가 필터·정렬).
- 세부 주제(topic) 빈도 관리: 주제를 고르기 전에 `python3 scripts/topic_check.py` 를 실행한다. 규칙(scripts/biz.py TOPIC_RULES): travel_esim(여행 eSIM)은 사이트 전체(모든 부문 합산)에서 이번 호를 포함한 최근 5개 호 안에 메인 최대 1건(중요도 5만 예외, 막힌 소식은 그 부문 refs로), 국제통신은 직전 호와 같은 topic 연속 금지. 30일간 안 다룬 topic을 먼저 검색한다.
- 사업자 별칭: `data/meta/player_alias.json` = {"aliases": {"다른 표기": "대표 표기"}, "slugs": {"대표 표기": "주소-슬러그"}}. 같은 사업자를 하나로 묶고 페이지 주소를 지정한다. 바뀐 옛 주소는 404.html이 새 주소로 이동시킨다. 한글 등 영문이 아닌 이름의 사업자가 새로 등장하면 slugs에 읽을 수 있는 영문 주소(소문자·하이픈, 공식 영문명 기준, 확인 안 되면 한글 발음)를 추가한다(추가하지 않으면 p-해시 주소가 된다). 홈에 최신 호 블록, 검색에 포함.
- 현황판 흐름 분석: `data/meta/biz_trend.json` = {"updated": "YYYY-MM-DD", "basis": "분석 기준 설명", "periods": {"15": {"ALL": [...], "INTL_COMM": [...], ...}, "30": {...}, "90": {...}}} — 기간·탭별 2~3문장 bullet. 숫자 카드·그래프는 사이트가 data/biz 에서 자동 집계.
- 메일: `templates/mail_biz.html` → `mail/biz-latest.json` (type "biz", id "biz-YYYY-MM-DD").
