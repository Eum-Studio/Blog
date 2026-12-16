# 기준이음 (Gijun Note)

> **라이브 사이트: https://eum-studio.github.io/Blog/** — 세금·부동산·노동·생활금융 제도를 정부·공공기관 공식 원문으로 확인해 정리하는 정보 블로그입니다. 연차수당·주휴수당·선택약정 25%는 글 안의 미니 계산기로 바로 계산할 수 있습니다.

공식 원문으로 확인한 생활 제도 정보 블로그의 정적 사이트입니다.
세금·부동산·자격증·생활금융 글을 Markdown으로 쓰면 HTML·RSS·sitemap·검색 색인까지 자동 생성됩니다.

- 슬로건: **돈이 걸린 제도는, 원문으로 확인합니다**
- 글: 11편 (2026-12-13 기준)
- 수익 구조: Google AdSense · 카카오 애드핏 · 쿠팡 파트너스
- 호스팅: GitHub Pages (서버 비용 0원)

---

## 빠른 시작

```bash
cd sites/info-blog

# 1) 빌드 (기본 base: https://eum-studio.github.io/Blog)
python3 build.py

# 2) 전수 검증
python3 verify.py

# 3) 로컬 미리보기 (선택)
python3 -m http.server 8000
# → http://localhost:8000/index.html
```

배포 도메인이 다르면:

```bash
python3 build.py --base https://내도메인/경로
python3 verify.py
```

---

## 폴더 구조

```
sites/info-blog/
├─ build.py                 # 정적 생성기 (Markdown → HTML/XML/JSON)
├─ verify.py                # 전수 검증 (콘텐츠·링크·SEO·광고·피드)
├─ content/                 # 글 원본 (Markdown + YAML front matter)  ← 여기만 쓰면 됨
│  ├─ 01-yangdo-1house.md
│  └─ … 11편
├─ assets/
│  ├─ css/style.css         # 반응형·다크모드·keep-all 타이포
│  ├─ js/ads.js             # ★ 광고 3중 CONFIG (AdSense/애드핏/쿠팡)
│  ├─ js/site.js            # 테마·목차 하이라이트
│  ├─ js/search.js          # 클라이언트 검색
│  ├─ favicon.svg
│  └─ img/og-cover.svg
├─ posts/                   # (생성) 글 페이지
├─ category/                # (생성) 카테고리 허브
├─ index.html · about.html · privacy.html · terms.html · contact.html · editorial.html
├─ search.html · 404.html
├─ sitemap.xml · robots.txt · rss.xml · ads.txt · site.webmanifest · search-index.json
├─ benchmark_notes.md       # 유사 사이트 조사 노트
├─ MONETIZATION.md          # 3중 수익 연동 가이드
├─ ADSENSE.md               # AdSense 승인·운영
├─ SOURCE_NOTES.md          # 출처·검증 대장
└─ DEPLOY.md                # 배포 비교·절차
```

`content/`와 `build.py`, `verify.py`, 운영 문서는 **배포 대상이 아닙니다**. 산출물만 올리세요.

---

## 글 작성 형식

`content/12-새글.md`처럼 파일을 추가합니다.

```markdown
---
title: "제목 (검색어가 들어가게)"
slug: "english-or-korean-slug"
category: "tax"          # tax | realestate | cert | money
description: "검색 결과에 나올 60~160자 요약."
date: "2026-12-20"
updated: "2026-12-20"
featured: false
order: 1
tags: ["태그1", "태그2"]
keywords: ["검색어1", "검색어2"]
recommend:               # 쿠팡 파트너스 카드 (선택)
  - title: "상품명"
    note: "한 줄 설명"
    query: "검색어"       # 또는 url: "https://link.coupang.com/a/..."
faq:                     # FAQ (선택, 2개 이상 권장)
  - q: "질문"
    a: "답변"
sources:                 # 2개 이상 필수
  - label: "국세청 — 안내"
    url: "https://..."
    checked: "2026-12-20"
    org: "국세청"
---

도입부 2문단.

:::summary 세 줄 요약
- 핵심 1
- 핵심 2
- 핵심 3
:::

## 섹션 제목

본문. 표는 Markdown 표로.

| 항목 | 값 |
| --- | --- |
| 예시 | 1% |

:::warn 주의
주의할 점.
:::

- [ ] 체크리스트
- [x] 완료 항목

## 정리

마무리.
```

지원 문법: `##`~`####`, 표, 목록(중첩 1단계), 체크리스트, 인용, 코드블록,
콜아웃(`:::summary`, `:::check`, `:::warn`, `:::info`, `:::law`), 굵게·기울임·링크·인라인 코드.

### 규칙

- `sources`에 1차 기관 자료를 2개 이상, `checked` 날짜를 반드시 적습니다.
- 본문에서 확인하지 못한 수치는 “공고 확인”으로 남깁니다.
- 슬러그는 배포 후 바꾸지 않습니다(URL 안정성).
- 글 길이는 공백 제외 2,500자 이상을 권장합니다(verify.py가 1,800자 미만을 실패 처리).

---

## 자동 검사 항목 (verify.py)

- front matter 필수값·카테고리·슬러그 중복·설명 중복
- 본문 분량·섹션 수·표·콜아웃
- 출처 개수·확인일·URL 형식
- HTML: `lang`, title, description, canonical, h1 1개, 자리표시자(TODO) 금지
- 구조화 데이터: Article / BreadcrumbList / FAQPage JSON 파싱
- 내부 링크·앵커 전수 검사
- sitemap·rss·robots·ads.txt·search-index 정합성
- 광고 3중 설정·대가성 문구·애드핏 폴백
- 반응형 CSS 토큰(`--ad-h`, 420px/720px 미디어쿼리, keep-all)
- 과장·단정 표현 경고

---

## 수익화

`assets/js/ads.js`의 `BLOG_AD_CONFIG`만 채우면 됩니다.

| 경로 | 넣을 값 |
| --- | --- |
| AdSense | `adsense.client` + `adsense.slots.*` |
| 카카오 애드핏 | `adfit.units.*` (DAN-…) |
| 쿠팡 파트너스 | 글 front matter `recommend[].url` + `coupang.partnersId` |

자세한 절차는 `MONETIZATION.md`, 승인·정책은 `ADSENSE.md`를 보세요.

---

## 디자인 메모

- 본문 `word-break: keep-all` + `overflow-wrap: anywhere`로 한글 어절 줄바꿈을 유지하고 긴 URL만 예외 처리
- 제목 `text-wrap: balance`, `clamp()`로 360px~1280px 대응
- 다크 모드: 시스템 설정 + 수동 전환(localStorage)
- 광고 슬롯 높이 예약(`--ad-h`)으로 CLS 0
- 인쇄 시 광고·목차·푸터 숨김
