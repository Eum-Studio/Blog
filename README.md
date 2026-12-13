# 기준노트 (Blog)

세금·부동산·자격증 제도를 정부·공공기관 공식 원문으로 확인해 기준일과 출처를 함께 적는 정적 정보 블로그입니다.

- 운영 주소: https://prize7777777.github.io/Blog/
- 상위 허브(통합 관제): https://prize7777777.github.io/
- 기출이음 (공인중개사 기출 CBT): https://prize7777777.github.io/Prize/
- 유튜브 '피치' 쇼츠: https://www.youtube.com/channel/UCwHVXyWldxmwQq6mH-HA8TQ

## 구조

```
index.html            홈 (최신 글·카테고리·쇼츠 연계 주제)
category/{tax,realestate,cert,money}.html
posts/<슬러그>.html    개별 글 11편
about.html  editorial.html  contact.html  privacy.html  terms.html
search.html  search-index.json      클라이언트 검색
sitemap.xml  rss.xml  robots.txt  ads.txt  site.webmanifest  404.html
assets/(css, js, img)  .nojekyll
```

이 저장소에는 **빌드 산출물만** 둡니다. 원본 마크다운(`content/`)과 생성기(`build.py`, `verify.py`)는
Pickle 작업 공간의 `sites/info-blog/`에서 관리하고, 수정 후 다시 빌드해 이 저장소에 반영합니다.

## 연결 구조

- 상위 허브(`Prize7777777.github.io`)가 `/Blog/`, `/Prize/`, 유튜브 채널을 한 화면에서 연결합니다.
- 블로그 글에는 '피치 쇼츠' 안내 블록이, 홈에는 쇼츠에서 이어지는 주제 목록이 있습니다.
  주제를 글로 옮기면 `build.py`의 `SHORTS_TOPICS`에 슬러그를 넣어 링크를 켭니다.

## 배포

GitHub Pages — `Deploy from a branch` · `main` / `/(root)`.
빌드: `python3 build.py` (기본 base `https://prize7777777.github.io/Blog`) → `python3 verify.py`.

## 광고

`assets/js/ads.js`의 CONFIG에 AdSense / 카카오 애드핏 / 쿠팡 파트너스 식별자를 넣으면 슬롯이 켜집니다.
`ads.txt`는 호스트 루트(`https://prize7777777.github.io/ads.txt`)에서도 읽히므로 상위 허브 저장소가 기준입니다.
