#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
기준이음 — 정적 정보 블로그 생성기

content/*.md  ->  posts/<slug>.html, category/<cat>.html, index.html, rss.xml, sitemap.xml ...
사용법:  python3 build.py [--base https://도메인/경로]
"""
import os
import re
import sys
import json
import html
import hashlib
import datetime
import argparse
from urllib.parse import quote, urlsplit

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")

BASE_URL = "https://eum-studio.github.io/Blog"
SITE = "기준이음"
TAGLINE = "세금·부동산·자격증 제도를 공식 원문으로 확인하는 정보 블로그"
DESC = ("양도소득세·증여세·취득세, 전세 계약과 갱신요구권, 청약통장, 공인중개사·공인회계사 시험, "
        "예금자보호와 국민연금까지. 정부·공공기관 공식 원문을 직접 확인해 기준일과 출처를 함께 적는 생활 제도 정보 블로그입니다.")
AUTHOR = "기준이음 편집팀"
GITHUB = "https://github.com/Eum-Studio"
REPO_ISSUES = "https://github.com/Eum-Studio/eum-studio.github.io/issues"
CBT_URL = "https://eum-studio.github.io/Prize/"
CBT_NAME = "기출이음"
GAMES_URL = "https://eum-studio.github.io/Games/"
GAMES_NAME = "하루이음"
YOUTUBE_URL = "https://www.youtube.com/channel/UCwHVXyWldxmwQq6mH-HA8TQ"
YOUTUBE_NAME = "피치"
TODAY = datetime.date(2026, 12, 31)

# Google Analytics 4 — 계정 '이음' · 속성 '이음 통합 웹' · 웹 스트림 '이음 통합' (2026-12-14 개설)
GA_MEASUREMENT_ID = "G-CE0N0MQ63E"
GTAG_HEAD = ("<!-- Google tag (gtag.js) -->\n"
             f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
             "<script>\n  window.dataLayer = window.dataLayer || [];\n"
             "  function gtag(){dataLayer.push(arguments);}\n"
             "  gtag('js', new Date());\n"
             f"  gtag('config', '{GA_MEASUREMENT_ID}');\n</script>")

# 검색엔진·포털 노출용 기본 키워드 (브랜드명 포함)
KEYWORDS = "기준이음, 기출이음, 생활 제도 정보, 세금, 부동산, 자격증, 생활금융"

# Google AdSense 퍼블리셔 ID (2026-12-13 사이트 등록)
ADSENSE_CLIENT = "ca-pub-4659740942773066"
PUBLISHED = "2026-12-13"

CATEGORIES = [
    {"slug": "tax", "name": "세금·신고", "short": "세금",
     "desc": "양도소득세·증여세·취득세처럼 금액이 바로 갈리는 세금 제도를 법 조문과 국세청 안내로 확인합니다."},
    {"slug": "realestate", "name": "부동산·전세", "short": "부동산",
     "desc": "전세 계약, 갱신요구권, 대항력과 우선변제, 청약통장까지 계약 전에 확인해야 할 기준을 정리합니다."},
    {"slug": "cert", "name": "자격증·시험", "short": "자격증",
     "desc": "공인중개사·공인회계사 등 국가자격 시험의 일정, 과목, 합격 기준을 주관기관 공고로 확인합니다."},
    {"slug": "money", "name": "생활금융·지원금", "short": "생활금융",
     "desc": "예금자보호, 국민연금, 근로장려금처럼 매달 통장에 영향을 주는 제도를 숫자로 정리합니다."},
]
CAT_BY_SLUG = {c["slug"]: c for c in CATEGORIES}

def wordmark():
    """브랜드 워드마크 — '이음'에 포인트 컬러·굵기·밑줄 강조(기출이음과 같은 규칙)."""
    return '<span class="wm-a">기준</span><span class="wm-em">이음</span>'



# 유튜브 '피치' 쇼츠와 잇는 주제 목록.
# slug 가 있으면 해당 블로그 글로, 없으면 "곧 정리"로 표시한다(없는 글에 링크하지 않는다).
SHORTS_TOPICS = [
    {"label": "연말정산 환급", "slug": None, "note": "13월의 월급, 공제 항목부터"},
    {"label": "근로장려금 신청", "slug": "근로장려금-2026-신청자격-지급액"},
    {"label": "전세보증금 지키기", "slug": "전입신고-확정일자-대항력-우선변제"},
    {"label": "청약통장 1순위", "slug": "청약통장-1순위-소득공제"},
    {"label": "예금자보호 한도", "slug": "예금자보호-1억-별도한도"},
    {"label": "소비자 권리·환불", "slug": "온라인-쇼핑-청약철회-7일-제한사유"},
]


# ------------------------------------------------------------------ utilities
def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def asset_ver(path):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        return "1"
    with open(full, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    return len(text)


def kdate(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일"


def kdate_short(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.year}.{d.month:02d}.{d.day:02d}"


def reading_time(html_text):
    text = re.sub(r"<[^>]+>", "", html_text)
    text = re.sub(r"\s+", "", text)
    return max(3, round(len(text) / 480))


def plain(text, limit=0):
    t = re.sub(r"<[^>]+>", "", text)
    t = html.unescape(t)
    return t[:limit] if limit else t


# ------------------------------------------------------------------ markdown
def inline(text):
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return "\x00C%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`\n]+)`", keep_code, text)
    text = html.escape(text, quote=False)

    def link(m):
        label, url = m.group(1), m.group(2).replace("&amp;", "&")
        ext = bool(re.match(r"^https?://", url))
        attrs = ' target="_blank" rel="noopener"' if ext else ""
        return '<a href="%s"%s>%s</a>' % (html.escape(url, quote=True), attrs, label)

    text = re.sub(r"\[([^\]\n]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*<])\*([^*\n<>]+)\*(?![\w*])", r"<em>\1</em>", text)

    for i, c in enumerate(codes):
        text = text.replace("\x00C%d\x00" % i, "<code>%s</code>" % html.escape(c, quote=False))
    return text


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def is_sep(line):
    return bool(re.match(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$", line.strip()))


def markdown(text):
    """Dependency-free markdown subset: headings, tables, lists, callouts, quotes, code."""
    lines = text.replace("\r\n", "\n").split("\n")
    out, toc = [], []
    i, n = 0, len(lines)
    sec = [0, 0]

    def flush_para(buf):
        if buf:
            out.append("<p>" + inline(" ".join(x.strip() for x in buf)) + "</p>")
            del buf[:]

    para = []
    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            flush_para(para)
            i += 1
            continue

        if s.startswith("```"):
            flush_para(para)
            lang = s[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append('<pre class="code" data-lang="%s"><code>%s</code></pre>'
                       % (esc(lang), html.escape("\n".join(buf), quote=False)))
            continue

        m = re.match(r"^:::calc\s+([a-z0-9\-]+)\s*$", s)
        if m:
            flush_para(para)
            out.append(calc_widget(m.group(1)))
            i += 1
            continue

        m = re.match(r"^:::(summary|check|warn|info|law)\s*(.*)$", s)
        if m:
            flush_para(para)
            kind, title = m.group(1), m.group(2).strip()
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith(":::"):
                buf.append(lines[i])
                i += 1
            i += 1
            inner = markdown("\n".join(buf))[0]
            head = '<p class="callout-title">%s</p>' % inline(title) if title else ""
            out.append('<div class="callout callout-%s">%s%s</div>' % (kind, head, inner))
            continue

        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            flush_para(para)
            level = len(m.group(1))
            raw = m.group(2).strip()
            anchor = None
            am = re.search(r"\s*\{#([a-zA-Z0-9\-_]+)\}$", raw)
            if am:
                anchor = am.group(1)
                raw = raw[: am.start()].strip()
            if level == 2:
                sec[0] += 1
                sec[1] = 0
                hid = anchor or "sec-%d" % sec[0]
            else:
                sec[1] += 1
                hid = anchor or "sec-%d-%d" % (sec[0], sec[1])
            if level <= 3:
                toc.append({"level": level, "id": hid, "text": re.sub(r"[*`]", "", raw)})
            out.append('<h%d id="%s">%s</h%d>' % (level, hid, inline(raw), level))
            i += 1
            continue

        if re.match(r"^(-{3,}|\*{3,})$", s):
            flush_para(para)
            out.append("<hr>")
            i += 1
            continue

        if s.startswith("|") and i + 1 < n and is_sep(lines[i + 1]):
            flush_para(para)
            head = split_row(s)
            align = []
            for c in split_row(lines[i + 1]):
                if c.startswith(":") and c.endswith(":"):
                    align.append("center")
                elif c.endswith(":"):
                    align.append("right")
                else:
                    align.append("left")
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            th = "".join('<th style="text-align:%s">%s</th>'
                         % (align[k] if k < len(align) else "left", inline(c)) for k, c in enumerate(head))
            trs = []
            for r in rows:
                cells = []
                for k, c in enumerate(r):
                    a = align[k] if k < len(align) else "left"
                    cells.append('<td style="text-align:%s">%s</td>' % (a, inline(c)))
                trs.append("<tr>" + "".join(cells) + "</tr>")
            out.append('<div class="table-wrap" role="region" tabindex="0" aria-label="표"><table class="cols-%d"><thead><tr>'
                       % len(head) + th + "</tr></thead><tbody>" + "".join(trs) + "</tbody></table></div>")
            continue

        if s.startswith(">"):
            flush_para(para)
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + markdown("\n".join(buf))[0] + "</blockquote>")
            continue

        if re.match(r"^([-*]|\d+\.)\s+", s):
            flush_para(para)
            ordered = bool(re.match(r"^\d+\.", s))
            tag = "ol" if ordered else "ul"
            items = []
            base_indent = len(line) - len(line.lstrip())
            while i < n:
                cur = lines[i]
                cs = cur.strip()
                if not cs:
                    break
                indent = len(cur) - len(cur.lstrip())
                m = re.match(r"^([-*]|\d+\.)\s+(.*)$", cs)
                if m and indent <= base_indent + 1:
                    body = m.group(2)
                    cm = re.match(r"^\[( |x|X)\]\s+(.*)$", body)
                    if cm and not ordered:
                        done = cm.group(1).lower() == "x"
                        items.append('<li class="task%s"><span class="task-box" aria-hidden="true">%s</span><span>%s</span></li>'
                                     % (" done" if done else "", "✓" if done else "", inline(cm.group(2))))
                    else:
                        items.append("<li>" + inline(body) + "</li>")
                    i += 1
                elif m and indent > base_indent + 1 and items:
                    sub = []
                    while i < n:
                        c2 = lines[i]
                        s2 = c2.strip()
                        if not s2:
                            break
                        if len(c2) - len(c2.lstrip()) <= base_indent + 1:
                            break
                        sub.append(re.sub(r"^[-*]\s+", "", s2))
                        i += 1
                    sub_html = markdown("\n".join("- " + x for x in sub))[0]
                    items[-1] = items[-1][:-5] + sub_html + "</li>"
                else:
                    break
            out.append("<%s>" % tag + "".join(items) + "</%s>" % tag)
            continue

        para.append(line)
        i += 1

    flush_para(para)
    return "\n".join(out), toc


# ------------------------------------------------------------------ 계산 위젯
# 본문에 `:::calc <id>` 한 줄을 두면 그 자리에 아래 정의가 그려진다(2026-12-16 유입 대응).
# 숫자는 assets/js/calc.js 가 입력값에 따라 다시 계산하고, 여기서 만드는 초기값은
# 자바스크립트가 없어도 같은 값이 보이도록 파이썬에서 한 번 계산해 둔 것이다.
# 계산식을 바꿀 때는 build.py 와 calc.js 를 함께 고친다(둘 다 원 단위 반올림).
def _won(n):
    return "{:,}원".format(int(round(n)))


def _num(n):
    """1,234.5 처럼 소수 한 자리까지만 남긴다."""
    r = round(float(n), 1)
    return "{:,}".format(int(r)) if abs(r - int(r)) < 0.05 else "{:,.1f}".format(r)


def _calc_field(label, key, value, unit="", step="1", options=None):
    if options:
        inner = ('<select data-k="%s" aria-label="%s">%s</select>'
                 % (key, esc(label), "".join(
                     '<option value="%s"%s>%s</option>'
                     % (v, " selected" if str(v) == str(value) else "", esc(t)) for v, t in options)))
    else:
        inner = ('<input type="number" inputmode="numeric" min="0" step="%s" value="%s" '
                 'data-k="%s" aria-label="%s">' % (step, value, key, esc(label)))
    unit_html = '<span class="calc-unit">%s</span>' % esc(unit) if unit else ""
    return ('<label class="calc-field"><span class="calc-label">%s</span>'
            '<span class="calc-box">%s%s</span></label>' % (esc(label), inner, unit_html))


def _calc_row(label_html, value_html, total=False):
    return ('<li class="calc-row%s"><span class="calc-key">%s</span>'
            '<span class="calc-val">%s</span></li>' % (" is-total" if total else "", label_html, value_html))


def _calc_shell(wid, desc, fields, rows, note):
    title = CALC_META[wid]["title"]
    return ('<section class="calc" data-calc="%s" aria-labelledby="calc-h-%s">'
            '<div class="calc-head"><p class="calc-kicker">바로 계산</p>'
            '<h3 class="calc-title" id="calc-h-%s">%s</h3>'
            '<p class="calc-desc">%s</p></div>'
            '<div class="calc-fields%s">%s</div>'
            '<ul class="calc-out" aria-live="polite">%s</ul>'
            '<p class="calc-note">%s</p></section>'
            % (wid, wid, wid, esc(title), esc(desc), " cols-3" if len(fields) >= 3 else "", "".join(fields),
               "".join(rows), esc(note)))


# 위젯 별 정보 — 본문 제목과 JSON-LD(WebApplication)가 같은 값을 쓴다.
def _r(x):
    """원 단위 반올림(.5는 올림) — calc.js 의 r() 과 같은 규칙을 쓴다."""
    import math
    return int(math.floor(float(x) + 0.5))


CALC_META = {
    "annual-leave": {
        "title": "퇴사 연차수당 계산",
        "app": "퇴사 연차수당 계산기",
        "category": "FinanceApplication",
        "desc": "월 통상임금과 남은 연차 일수로 1일 연차수당과 정산액을 계산하는 무료 웹 도구입니다.",
    },
    "selective-25": {
        "title": "선택약정 25% 할인액 계산",
        "app": "선택약정 25% 할인액 계산기",
        "category": "UtilitiesApplication",
        "desc": "요금제 월정액과 약정 기간으로 월 할인액과 약정 총 할인액을 계산하는 무료 웹 도구입니다.",
    },
    "weekly-holiday": {
        "title": "주휴수당 계산",
        "app": "주휴수당 계산기",
        "category": "FinanceApplication",
        "desc": "시급과 1일 소정근로시간·주 소정근로일수로 15시간 요건과 1주 주휴수당을 계산하는 무료 웹 도구입니다.",
    },
    "severance-pay": {
        "title": "퇴직금·퇴직소득세 계산",
        "app": "퇴직금 실수령액 계산기",
        "category": "FinanceApplication",
        "desc": "월 급여와 근속 연수로 법정 퇴직금과 퇴직소득세·지방소득세, 세후 실수령액을 계산하는 무료 웹 도구입니다.",
    },
    "car-tax-2nd": {
        "title": "자동차세 2기분 계산",
        "app": "자동차세 2기분 계산기",
        "category": "FinanceApplication",
        "desc": "배기량과 차령으로 비영업용 승용자동차의 연세액·2기분 자동차세와 지방교육세를 계산하는 무료 웹 도구입니다.",
    },
    "basic-pension": {
        "title": "기초연금 감액 계산(2026)",
        "app": "기초연금 지급액 계산기",
        "category": "FinanceApplication",
        "desc": "월 소득인정액으로 2026년 기초연금 단독·부부가구의 지급액과 감액 여부를 계산하는 무료 웹 도구입니다.",
    },
    "severance-average": {
        "title": "평균임금·퇴직금 계산(상여 3/12)",
        "app": "평균임금 퇴직금 계산기",
        "category": "FinanceApplication",
        "desc": "월 급여와 상여금·연차수당으로 1일 평균임금과 상여 반영 퇴직금 차이를 계산하는 무료 웹 도구입니다.",
    },
    "health-insurance-2027": {
        "title": "2027년 건강보험료·장기요양보험료 계산",
        "app": "2027 건강보험료 계산기",
        "category": "FinanceApplication",
        "desc": "월 보수월액으로 2027년 건강보험료와 장기요양보험료 본인 부담분, 2026년 대비 증가액을 계산하는 무료 웹 도구입니다.",
    },
    "rent-tax-credit": {
        "title": "월세 세액공제 계산(2027 한도 1,400만)",
        "app": "월세 세액공제 계산기",
        "category": "FinanceApplication",
        "desc": "연간 월세와 공제율로 2026년(한도 1,000만 원)과 2027년(한도 1,400만 원) 월세 세액공제액을 비교하는 무료 웹 도구입니다.",
    },
    "national-pension-2027": {
        "title": "2027년 국민연금 보험료 계산",
        "app": "2027 국민연금 보험료 계산기",
        "category": "FinanceApplication",
        "desc": "월 소득으로 2027년 국민연금 보험료(직장가입자 본인 5.0%·사업주 포함 10.0%·지역가입자 10.0%)와 2026년 대비 증가액을 계산하는 무료 웹 도구입니다.",
    },
    "marriage-tax-credit": {
        "title": "결혼세액공제 계산(2026년 혼인신고)",
        "app": "결혼세액공제 계산기",
        "category": "FinanceApplication",
        "desc": "나와 배우자의 종합소득산출세액으로 2026년 혼인신고 시 국세 50만 원(1인)과 지방소득세 10% 감소분을 계산하는 무료 웹 도구입니다.",
    },
    "jeonse-guarantee-ratio": {
        "title": "전세대출 보증비율 책임액 비교(2027)",
        "app": "전세대출 보증비율 계산기",
        "category": "FinanceApplication",
        "desc": "전세대출 금액과 대상·지역으로 2026년과 2027년 보증기관 책임액 및 은행 부담액을 비교하는 무료 웹 도구입니다.",
    },
    "fuel-tax-cut": {
        "title": "유류세 인하 절감액 계산(2027년 1월 31일까지)",
        "app": "유류세 인하 절감액 계산기",
        "category": "FinanceApplication",
        "desc": "유종과 주유량으로 2027년 1월 31일까지 유지되는 유류세 인하 리터당 인하액과 주유 절감액을 계산하는 무료 웹 도구입니다.",
    },
    "card-income-deduction": {
        "title": "신용카드 소득공제 계산(자녀 수 한도)",
        "app": "신용카드 소득공제 계산기",
        "category": "FinanceApplication",
        "desc": "총급여·자녀 수·결제수단별 사용액으로 2026년 귀속 신용카드 등 사용금액 소득공제액(기본한도·추가공제)을 계산하는 무료 웹 도구입니다.",
    },
    "net-pay-2027": {
        "title": "2027년 연봉 실수령액 계산(4대보험·간이세액표 1인)",
        "app": "2027 연봉 실수령액 계산기",
        "category": "FinanceApplication",
        "desc": "연봉과 월 비과세 식대를 넣으면 2027년 1월 4대보험 요율(국민연금 5.0%·건강보험 3.595%·장기요양 13.90%·고용보험 0.9%)과 근로소득 간이세액표 1인 기준으로 월 실수령액을 계산하는 무료 웹 도구입니다.",
    },
    "electric-mat-bill": {
        "title": "전기장판 전기세 계산(주택용 저압 누진 1~3단계)",
        "app": "전기장판 전기세 계산기",
        "category": "UtilitiesApplication",
        "desc": "소비전력과 하루 사용 시간, 기존 월 사용량을 넣으면 2026년 4분기 주택용 전력(저압) 누진요금과 기후환경요금·연료비조정요금·부가가치세·전력산업기반기금을 반영해 전기장판의 추가 월 요금을 계산하는 무료 웹 도구입니다.",
    },
    "gym-refund": {
        "title": "헬스장 중도해지 환불액 계산(10% 위약금)",
        "app": "헬스장 중도해지 환불 계산기",
        "category": "FinanceApplication",
        "desc": "총 계약금액과 계약 일수, 이용 일수를 넣으면 소비자분쟁해결기준(체육시설업)과 방문판매법의 이용일수 비례 공제와 총 계약금액 10% 위약금으로 법정 환불액을 계산하는 무료 웹 도구입니다.",
    },
    "pension-tax-credit": {
        "title": "연금저축·IRP 세액공제 계산(900만 원 한도)",
        "app": "연금저축·IRP 세액공제 계산기",
        "category": "FinanceApplication",
        "desc": "연금저축·IRP 납입액과 총급여를 넣으면 2026년 귀속 연금계좌 세액공제(연금저축 600만·합산 900만 원 한도, 15%·12%와 지방소득세 10%)의 공제 대상 납입액과 절감액을 계산하는 무료 웹 도구입니다.",
    },
    "unemployment-2027": {
        "title": "2027년 실업급여 하한·상한 계산(이직일 기준)",
        "app": "2027 실업급여 하한·상한 계산기",
        "category": "FinanceApplication",
        "desc": "이직일과 1일 소정근로시간, 피보험기간, 연령을 넣으면 고용보험법 제45·46·50조와 별표 1의 하한액·현행 상한액·개정안 상한액(안)·소정급여일수와 총액을 계산하는 무료 웹 도구입니다.",
    },
    "car-tax-prepay": {
        "title": "2027년 자동차세 연납 공제액 계산",
        "app": "2027 자동차세 연납 공제 계산기",
        "category": "FinanceApplication",
        "desc": "연납 시기(1·3·6·9월)와 배기량·차령(또는 전기·수소차)을 넣으면 지방세법 제128조 제3항 계산식으로 2027년 자동차세 연납 공제액과 지방교육세를 반영한 납부액·절감액을 계산하는 무료 웹 도구입니다.",
    },
    "min-wage-2027": {
        "title": "2027년 최저임금 월급·실수령액 계산",
        "app": "2027 최저임금 월급 실수령액 계산기",
        "category": "FinanceApplication",
        "desc": "주 소정근로시간(15~40시간)과 공제대상 가족 수를 넣으면 2027년 최저임금 10,700원·주휴수당 포함 월 환산시간(209시간 방식), 세전 월급, 4대보험과 간이세액표 소득세를 뺀 월 실수령 추정액을 계산하는 무료 웹 도구입니다.",
    },
    "eitc-2027": {
        "title": "2027년 근로장려금 예상액 계산(2026년 소득분 비교)",
        "app": "2027 근로장려금 계산기",
        "category": "FinanceApplication",
        "desc": "가구 유형과 연간 총급여액 등, 재산 규모를 넣으면 조세특례제한법 제100조의5 제1항 법정 산식으로 2026년 소득분(2027년 5월 신청)과 2027년 소득분(2027년 9월 반기 신청부터)의 근로장려금 예상액과 차이를 계산하는 무료 웹 도구입니다.",
    },
    "four-insurance": {
        "title": "수습·알바 4대보험 가입 판정(1개월·월 60시간)",
        "app": "수습·알바 4대보험 가입 판정기",
        "category": "FinanceApplication",
        "desc": "1개월 소정근로시간과 근무 기간을 넣으면 국민연금법 시행령 제2조·국민건강보험법 시행령 제9조·고용보험법 시행령 제3조·산업재해보상보험법 제6조 기준으로 국민연금·건강보험·고용보험·산재보험 가입 대상 여부를 판정하는 무료 웹 도구입니다.",
    },
    "kakao-photo-send": {
        "title": "카톡 사진 묶어보내기·용량 계산(120개·30장·300MB)",
        "app": "카톡 사진 묶어보내기 계산기",
        "category": "UtilitiesApplication",
        "desc": "사진 장수와 1장 평균 용량을 넣으면 카카오 고객센터 기준으로 120개 선택 한도, 30장 묶음 수, 20MB 이상 파일 말풍선 전환, 300MB(톡클라우드 구독 시 1GB) 기준 필요 전송 횟수를 계산하는 무료 웹 도구입니다.",
    },
    "freelancer-withholding": {
        "title": "프리랜서 원천징수 3.3% → 2.2% 계산(2027년 1월 1일 지급분)",
        "app": "프리랜서 원천징수세액 계산기",
        "category": "FinanceApplication",
        "desc": "지급액과 업종 구분을 넣으면 2027년 1월 1일 지급분부터 적용되는 소득세법 제129조 제1항 제3호 원천징수세율(일반 인적용역 소득세 2%·지방소득세 0.2% 합계 2.2%, 3% 유지 업종 3.3%)로 원천징수세액과 실수령액, 2026년 대비 덜 떼는 금액을 계산하는 무료 웹 도구입니다.",
    },
    "durunuri-pension": {
        "title": "2027년 두루누리 연금보험료 지원 계산(60%·월 최대 138,000원)",
        "app": "두루누리 연금보험료 지원 계산기",
        "category": "FinanceApplication",
        "desc": "월 보수를 넣으면 2027년 국민연금 보험료율 10%(노사 각 5%)와 국민연금공단이 2026년 12월 22일 안내한 두루누리 연금보험료 지원율 60%·월 최대 138,000원(각 69,000원) 기준으로 지원금과 근로자 실부담, 2026년 대비 늘어난 부담을 계산하는 무료 웹 도구입니다.",
    },
}


def calc_annual_leave():
    """연차수당: 월 통상임금 ÷ 209 × 8 = 1일 수당, × 남은 연차 일수."""
    wage, days = 2500000, 10
    daily = wage * 8 / 209.0
    return _calc_shell(
        "annual-leave",
        "월 통상임금과 남은 연차 일수만 넣으면 1일 수당과 정산액이 나옵니다.",
        [_calc_field("월 통상임금", "wage", wage, "원", "10000"),
         _calc_field("남은 연차", "days", days, "일", "0.5")],
        [_calc_row("시간급 통상임금", '<span data-out="hourly">%s</span>' % _won(wage / 209.0)),
         _calc_row("1일 연차수당", '<span data-out="daily">%s</span>' % _won(daily)),
         _calc_row('연차 <b data-out="days">%s</b>일치 정산액' % _num(days),
                   '<span data-out="total">%s</span>' % _won(daily * days), total=True)],
        "월 통상임금 ÷ 209시간 × 8시간 기준입니다. 취업규칙이 평균임금 기준이면 금액이 달라집니다.")


def calc_selective_25():
    """선택약정 25%: 월정액 × 25% = 월 할인액, × 약정 개월 = 총 할인액."""
    fee, term = 69000, 24
    disc = fee * 0.25
    return _calc_shell(
        "selective-25",
        "요금제 월정액만 넣으면 약정 기간 동안 아끼는 금액이 나옵니다.",
        [_calc_field("월정액", "fee", fee, "원", "1000"),
         _calc_field("약정 기간", "term", 24, options=[("12", "12개월"), ("24", "24개월")])],
        [_calc_row("월 할인액(25%)", '<span data-out="monthly">%s</span>' % _won(disc)),
         _calc_row('약정 <b data-out="termLabel">24개월</b> 총 할인액',
                   '<span data-out="total">%s</span>' % _won(disc * term), total=True),
         _calc_row("월 실제 납부액", '<span data-out="pay">%s</span>' % _won(fee - disc))],
        "부가세를 포함한 월정액에 25%를 곱합니다. 12개월·24개월의 할인율은 같고, 원 단위 반올림은 통신사별로 다를 수 있습니다.")


def calc_weekly_holiday():
    """주휴수당: 1주 소정근로시간 ÷ 5(통상 근로자 1일) × 시급."""
    hourly, hours, days = 10000, 3, 5
    week = hours * days
    pay = week / 5.0 * hourly
    return _calc_shell(
        "weekly-holiday",
        "시급과 근무 시간을 넣으면 15시간 요건과 1주 주휴수당이 함께 나옵니다.",
        [_calc_field("시급", "hourly", hourly, "원", "10"),
         _calc_field("1일 소정근로시간", "hours", hours, "시간", "0.5"),
         _calc_field("주 소정근로일수", "days", days, "일", "1")],
        [_calc_row("주 소정근로시간",
                   '<span data-out="week">%s시간</span> <span class="calc-flag" data-out="flag">대상</span>' % _num(week)),
         _calc_row("주휴수당(1주)", '<span data-out="pay">%s</span>' % _won(pay)),
         _calc_row("4주치 합계", '<span data-out="month">%s</span>' % _won(pay * 4), total=True)],
        "주 40시간·주 5일 근로자 기준으로 1주 소정근로시간 ÷ 5만큼 계산합니다(고용노동부 계산식). 4주 평균 15시간 미만이면 발생하지 않습니다.")


def _severance_tax(pay, years):
    """소득세법 제48조·제55조② + 지방소득세 10% — 국세·지방세를 각각 원 단위 반올림."""
    if years <= 5:
        ded = 1000000 * years
    elif years <= 10:
        ded = 5000000 + 2000000 * (years - 5)
    elif years <= 20:
        ded = 15000000 + 2500000 * (years - 10)
    else:
        ded = 40000000 + 3000000 * (years - 20)
    ded = min(ded, pay)
    conv = (pay - ded) / float(years) * 12.0
    if conv <= 8000000:
        conv_ded = conv
    elif conv <= 70000000:
        conv_ded = 8000000 + (conv - 8000000) * 0.6
    elif conv <= 100000000:
        conv_ded = 45200000 + (conv - 70000000) * 0.55
    elif conv <= 300000000:
        conv_ded = 61700000 + (conv - 100000000) * 0.45
    else:
        conv_ded = 151700000 + (conv - 300000000) * 0.35
    base = max(conv - conv_ded, 0.0)
    brackets = [(14000000, 0.06, 0), (50000000, 0.15, 1260000), (88000000, 0.24, 5760000),
                (150000000, 0.35, 15440000), (300000000, 0.38, 19940000),
                (500000000, 0.40, 25940000), (1000000000, 0.42, 35940000), (1e18, 0.45, 65940000)]
    tax = 0.0
    for limit, rate, prog in brackets:
        if base <= limit:
            tax = max(base * rate - prog, 0.0)
            break
    nat = tax / 12.0 * years
    return _r(nat) + _r(nat * 0.1)


def calc_severance_pay():
    """퇴직금 = 1일 평균임금(3개월 임금총액 ÷ 92일) × 30일 × (재직일수 ÷ 365)."""
    wage, years = 3000000, 3
    day = _r(wage * 3 / 92.0)
    pay = _r((wage * 3 / 92.0) * 30 * years) if years >= 1 else 0
    tax = _severance_tax(pay, int(years)) if pay else 0
    return _calc_shell(
        "severance-pay",
        "월 급여와 근속 연수만 넣으면 법정 퇴직금과 세후 실수령액이 나옵니다.",
        [_calc_field("월 급여(세전)", "wage", wage, "원", "100000"),
         _calc_field("근속 연수", "years", years, "년", "1")],
        [_calc_row("1일 평균임금", '<span data-out="day">%s</span>' % _won(wage * 3 / 92.0)),
         _calc_row('근속 <b data-out="yearsLabel">3</b>년 법정 퇴직금',
                   '<span data-out="pay">%s</span>' % _won(pay)),
         _calc_row("퇴직소득세+지방소득세", '<span data-out="tax">%s</span>' % _won(tax)),
         _calc_row("세후 실수령액", '<span data-out="net">%s</span>' % _won(pay - tax), total=True)],
        "3개월 임금총액 ÷ 92일 = 1일 평균임금, × 30일 × (재직일수 ÷ 365)로 계산합니다(수당·상여 없는 월 고정급 가정). "
        "퇴직소득세는 근속연수공제 → 환산급여 → 환산급여공제 → 기본세율 ÷ 12 × 근속연수 + 지방소득세 10% 순서로 계산하고, "
        "국세·지방세를 각각 원 단위로 반올림합니다. 1년 미만 근속은 퇴직금이 발생하지 않습니다(퇴직급여법 제4조).")


def calc_car_tax_2nd():
    """자동차세 2기분 = 연세액의 1/2에서 차령 경감, 지방교육세는 자동차세의 30%."""
    cc, age = 1999, 5
    rate = 80 if cc <= 1000 else (140 if cc <= 1600 else 200)
    year = cc * rate
    n = min(age, 12)
    term = year / 2.0 if n < 3 else year / 2.0 - (year / 2.0 * 0.05) * (n - 2)
    term_r = _r(term)
    edu = _r(term_r * 0.3)
    return _calc_shell(
        "car-tax-2nd",
        "배기량과 차령만 넣으면 12월에 낼 자동차세와 지방교육세가 나옵니다.",
        [_calc_field("배기량", "cc", cc, "cc", "100"),
         _calc_field("차령", "age", age, "년", "1")],
        [_calc_row("연세액(표준세율)", '<span data-out="year">%s</span>' % _won(year)),
         _calc_row("2기분 자동차세", '<span data-out="term">%s</span>' % _won(term_r)),
         _calc_row("지방교육세(자동차세의 30%)", '<span data-out="edu">%s</span>' % _won(edu)),
         _calc_row("2기분 합계", '<span data-out="total">%s</span>' % _won(term_r + edu), total=True)],
        "비영업용 승용자동차 표준세율(1,000cc 이하 80원·1,600cc 이하 140원·1,600cc 초과 200원) 기준입니다. "
        "차령 3년 이상은 각 기분에서 5%×(차령−2)를 빼고 12년이 한도이며, 지방교육세는 자동차세의 30%입니다. "
        "원 단위로 반올림해 고지서와 몇 원 다를 수 있고, 지방자치단체 조례 탄력세율·감면은 반영하지 않았습니다.")


def _bp_single(s):
    """기초연금 단독가구 — 2026년 선정기준액 2,470,000원·기준연금액 349,700원."""
    limit, base = 2470000, 349700
    if s > limit:
        return 0, "대상 아님"
    diff = limit - s
    if diff >= base:
        return base, "전액"
    if diff <= base * 0.1:
        return 34970, "하한"
    return _r(diff), "감액"


def _bp_couple(s):
    """기초연금 부부가구 — 선정기준액 3,952,000원, 각자 기준연금액의 20% 감액(279,760원)."""
    limit, each_cap = 3952000, 279760
    total_cap = each_cap * 2
    if s > limit:
        return 0, 0, "대상 아님"
    diff = limit - s
    if diff >= total_cap:
        total, status = total_cap, "전액"
    elif diff <= 69940:
        total, status = 69940, "하한"
    else:
        total, status = _r(diff), "감액"
    per = _r(total / 2.0)
    if per < 34970:
        per = 34970
    return per, per * 2, status


def calc_basic_pension():
    """소득인정액 → 2026년 기초연금 단독·부부가구 지급액(시행령 제11조 감액 구조)."""
    s = 2300000
    a1, f1 = _bp_single(s)
    a2, t2, f2 = _bp_couple(s)
    return _calc_shell(
        "basic-pension",
        "월 소득인정액만 넣으면 단독가구와 부부가구의 2026년 지급액이 나옵니다.",
        [_calc_field("월 소득인정액", "s", s, "원", "10000")],
        [_calc_row("단독가구 1인 지급액",
                   '<span data-out="single">%s</span> <span class="calc-flag" data-out="singleFlag">%s</span>'
                   % (_won(a1), esc(f1))),
         _calc_row("부부가구 1인당",
                   '<span data-out="couple">%s</span> <span class="calc-flag" data-out="coupleFlag">%s</span>'
                   % (_won(a2), esc(f2))),
         _calc_row("부부가구 합계", '<span data-out="coupleTotal">%s</span>' % _won(t2), total=True)],
        "2026년 선정기준액(단독 2,470,000원·부부 3,952,000원)과 기준연금액 349,700원(보건복지부고시 제2026-156호)으로 계산합니다. "
        "선정기준액에서 소득인정액을 뺀 금액이 기준연금액보다 적으면 그 차액을, 차액이 기준연금액의 10%(34,970원) 이하면 34,970원을 지급합니다(기초연금법 시행령 제11조①). "
        "부부가구는 각자 기준연금액의 20%를 먼저 감액한 279,760원이 출발점이고, 합산 하한은 69,940원입니다(법 제8조①·시행령 제11조②⑤). "
        "소득인정액이 선정기준액을 넘으면 수급 대상에서 제외되며(법 제3조①), 국민연금 수급자는 국민연금 급여액에 따라 금액이 달라집니다(법 제5조⑤).")


def calc_severance_average():
    """평균임금 = (3개월 급여 + (상여+연차수당)×3/12) ÷ 92일, 퇴직금 = 1일 평균임금 × 30 × 근속."""
    wage, bonus, leave, years = 3000000, 3000000, 0, 10
    total3 = wage * 3 + (bonus + leave) * 3 / 12.0
    day = total3 / 92.0
    pay = _r(day * 30 * years)
    base = _r((wage * 3 / 92.0) * 30 * years)
    return _calc_shell(
        "severance-average",
        "마지막 3개월 월급과 연간 상여·연차수당을 넣으면 평균임금과 퇴직금이 얼마나 달라지는지 나옵니다.",
        [_calc_field("월 급여(세전)", "wage", wage, "원", "100000"),
         _calc_field("연간 상여금", "bonus", bonus, "원", "100000"),
         _calc_field("연간 연차수당", "leave", leave, "원", "100000"),
         _calc_field("근속 연수", "years", years, "년", "1")],
        [_calc_row("1일 평균임금", '<span data-out="day">%s</span>' % _won(day)),
         _calc_row("퇴직금(상여·연차수당 포함)", '<span data-out="pay">%s</span>' % _won(pay)),
         _calc_row("퇴직금(상여·연차수당 없음)", '<span data-out="base">%s</span>' % _won(base)),
         _calc_row("차이", '<span data-out="diff">%s</span>' % _won(pay - base), total=True)],
        "퇴직 전 3개월 임금총액 ÷ 92일 = 1일 평균임금, × 30일 × (재직일수 ÷ 365)입니다. "
        "상여금과 퇴직 전에 이미 발생한 연차수당은 연간 총액의 3/12만 임금총액에 넣습니다(고용노동부 예규 제96호·행정해석, 근로기준법 제2조 제1항 제6호). "
        "3개월을 92일로 고정해 계산하므로 실제 총일수(89~92일)에 따라 몇만 원 차이가 날 수 있고, 1년 미만 근속은 퇴직금이 발생하지 않습니다.")


def _round_div(n, d):
    """정수 나눗셈의 원 단위 반올림(.5는 올림) — 부동소수 오차 없이 계산한다."""
    q, rem = divmod(int(n), int(d))
    if rem * 2 >= d:
        q += 1
    return q


def calc_health_insurance_2027():
    """2027 건강보험료 = 보수월액 × 3.595%(7.19% ÷ 2), 장기요양보험료 = 건강보험료 × 13.90%(0.9994 ÷ 7.19)."""
    wage = 3000000
    health = _r(wage * 0.03595)
    ltc = _round_div(health * 9994, 71900)      # 0.9994% ÷ 7.19% = 13.90%
    ltc26 = _round_div(health * 9448, 71900)    # 0.9448% ÷ 7.19% = 13.14%
    total = health + ltc
    total26 = health + ltc26
    return _calc_shell(
        "health-insurance-2027",
        "월 보수월액만 넣으면 2027년 건강보험료·장기요양보험료 본인 부담분과 2026년 대비 증가액이 나옵니다.",
        [_calc_field("월 보수월액", "wage", wage, "원", "100000")],
        [_calc_row("건강보험료(본인 3.595%)", '<span data-out="health">%s</span>' % _won(health)),
         _calc_row("장기요양보험료(건강보험료의 13.90%)", '<span data-out="ltc">%s</span>' % _won(ltc)),
         _calc_row("2026년 합계(장기요양 13.14%)", '<span data-out="total2026">%s</span>' % _won(total26)),
         _calc_row("2027년 합계(본인 부담)", '<span data-out="total">%s</span>' % _won(total), total=True),
         _calc_row("2026년 대비 증가", '<span data-out="diff">+%s</span>' % _won(total - total26))],
        "월 보수월액 × 7.19% ÷ 2 = 건강보험료(본인 3.595%)이고, 장기요양보험료는 건강보험료 × 13.90%(2026년 13.14%)입니다(노인장기요양보험법 제9조). "
        "건강보험료율 7.19%는 2027년 동결(국민건강보험법 시행령 제44조), 장기요양보험료율은 2026년 10월 30일 장기요양위원회 의결로 소득 대비 0.9994%(건강보험료 대비 13.90%)가 적용됩니다. "
        "세전 보수월액 기준이며, 보수 외 소득·정산·경감·요양기관 단위 절사에 따라 고지서 금액은 몇 원 다를 수 있습니다.")


def calc_rent_tax_credit():
    """월세 세액공제 = min(연간 월세, 한도) × 공제율 — 2026 한도 1,000만 vs 2027 한도 1,400만."""
    rent, rate = 12000000, 17
    cap26 = min(rent, 10000000)
    cap27 = min(rent, 14000000)
    credit26 = _round_div(cap26 * rate, 100)
    credit27 = _round_div(cap27 * rate, 100)
    diff = credit27 - credit26
    return _calc_shell(
        "rent-tax-credit",
        "연간 월세와 적용 공제율을 넣으면 2026년 한도(1,000만 원)와 2027년 한도(1,400만 원)의 세액공제액을 비교합니다.",
        [_calc_field("연간 월세", "rent", rent, "원", "100000"),
         _calc_field("적용 공제율", "rate", "17", options=[
             ("17", "17% (총급여 5,500만 이하·청년)"),
             ("15", "15% (총급여 5,500만 초과)")])],
        [_calc_row("2026년 공제대상 월세(한도 1,000만 원)", '<span data-out="cap2026">%s</span>' % _won(cap26)),
         _calc_row("2026년 세액공제", '<span data-out="credit2026">%s</span>' % _won(credit26)),
         _calc_row("2027년 공제대상 월세(한도 1,400만 원)", '<span data-out="cap2027">%s</span>' % _won(cap27)),
         _calc_row("2027년 세액공제", '<span data-out="credit2027">%s</span>' % _won(credit27)),
         _calc_row("2027년 증가액", '<span data-out="diff">%s%s</span>'
                   % ("+" if diff >= 0 else "", _won(diff)), total=True)],
        "공제대상 월세 = 연간 지급한 월세 중 한도(2026년 1,000만 원·2027년 1,400만 원) 이내 금액이고, 세액공제액 = 공제대상 월세 × 공제율(15% 또는 17%)입니다. "
        "2027년 1월 1일 이후 지급하는 월세분부터 새 한도가 적용됩니다(2026년에 낸 월세는 종전 1,000만 원 한도, 조세특례제한법 부칙). "
        "청년(대통령령으로 정하는 15~34세)은 2027~2029년 지급분에 소득구간과 관계없이 17%가 적용됩니다. "
        "총급여 8,000만 원(종합소득금액 7,000만 원) 이하·무주택 세대주 등 요건을 모두 갖춘 경우가 대상이며, 실제 공제액은 결정세액 한도 내에서 정해집니다.")


def calc_national_pension_2027():
    """국민연금 = 기준소득월액(천 원 미만 절사, 상·하한 410만~659만) × 2027년 5.0% / 2026년 4.75%."""
    income = 3000000
    base = min(max((int(income) // 1000) * 1000, 410000), 6590000)
    emp26 = _round_div(base * 475, 10000)
    emp27 = _round_div(base * 5, 100)
    total = emp27 * 2
    local = _round_div(base * 10, 100)
    return _calc_shell(
        "national-pension-2027",
        "월 소득만 넣으면 2027년 국민연금 보험료와 2026년 대비 증가액이 나옵니다.",
        [_calc_field("월 소득(기준소득월액 전)", "income", income, "원", "100000")],
        [_calc_row("기준소득월액(상·하한 410만~659만 적용)", '<span data-out="base">%s</span>' % _won(base)),
         _calc_row("2026년 직장가입자 본인(4.75%)", '<span data-out="employee2026">%s</span>' % _won(emp26)),
         _calc_row("2027년 직장가입자 본인(5.0%)", '<span data-out="employee">%s</span>' % _won(emp27)),
         _calc_row("2026년 대비 증가", '<span data-out="diff">+%s</span>' % _won(emp27 - emp26)),
         _calc_row("2027년 사업주 포함 합계(10.0%)", '<span data-out="total">%s</span>' % _won(total), total=True),
         _calc_row("2027년 지역가입자 본인(10.0%)", '<span data-out="local">%s</span>' % _won(local))],
        "기준소득월액 = 신고한 소득월액에서 천 원 미만을 절사한 금액이며, 2026년 7월~2027년 6월 적용 하한 41만 원·상한 659만 원(보건복지부고시 제2026-31호)을 적용했습니다. "
        "2027년 국민연금 보험료율은 10.0%로 직장가입자는 근로자·사업주가 각각 5.0%를 부담하고, 지역가입자는 본인이 10.0%를 부담합니다(국민연금법 제88조·부칙 제4조, 법률 제20903호). "
        "2027년 1월분 보험료부터 적용되고, 1년에 한 번 7월 정기결정된 기준소득월액을 쓰므로 실제 급여명세서 공제액은 다를 수 있습니다.")


def calc_marriage_tax_credit():
    """혼인세액공제 = 1인 min(종합소득산출세액, 50만 원) + 지방소득세 10%."""
    mine, spouse = 800000, 600000
    mc = min(500000, mine)
    sc = min(500000, spouse)
    local = _round_div(mc + sc, 10)
    total = mc + sc + local
    return _calc_shell(
        "marriage-tax-credit",
        "나와 배우자의 종합소득산출세액을 넣으면 2026년 혼인신고 때 줄어드는 국세·지방세를 계산합니다.",
        [_calc_field("내 종합소득산출세액", "mine", mine, "원", "100000"),
         _calc_field("배우자 종합소득산출세액", "spouse", spouse, "원", "100000")],
        [_calc_row("내 국세 세액공제(1인 최대 50만 원)", '<span data-out="mineCredit">%s</span>' % _won(mc)),
         _calc_row("배우자 국세 세액공제(1인 최대 50만 원)", '<span data-out="spouseCredit">%s</span>' % _won(sc)),
         _calc_row("지방소득세 감소(국세 공제액의 10%)", '<span data-out="local">%s</span>' % _won(local)),
         _calc_row("합계 절감(국세+지방세)", '<span data-out="total">%s</span>' % _won(total), total=True)],
        "혼인세액공제 = 1인당 종합소득산출세액에서 50만 원(조세특례제한법 제92조 제1항)이고, 낼 세금이 50만 원보다 적으면 그 세금까지만 공제합니다(이월 없음). "
        "지방소득세 감소는 소득세 세액공제액의 10%를 개인지방소득세에서 공제·감면하는 지방세특례제한법 제167조의2를 적용한 값입니다. "
        "다른 세액공제·감면, 결정세액, 지방세 과세표준에 따라 실제 감소액은 달라질 수 있으며, 배우자에게 소득이 없으면 배우자 몫은 0원입니다.")


def calc_jeonse_guarantee_ratio():
    """전세대출 보증기관 책임액 = 대출금 × 보증비율 — 2026년 비율과 2027년 1월 1일 비율 비교."""
    loan, kind = 200000000, 1
    ratios = {1: (80, 70), 2: (90, 80), 3: (80, 80), 4: (90, 90)}
    r26, r27 = ratios[int(kind)]
    g26 = _round_div(loan * r26, 100)
    g27 = _round_div(loan * r27, 100)
    b26 = loan - g26
    b27 = loan - g27
    diff = g27 - g26
    return _calc_shell(
        "jeonse-guarantee-ratio",
        "전세대출 금액과 대상·지역을 고르면 2026년과 2027년 보증비율에 따른 책임액 차이를 보여 줍니다.",
        [_calc_field("전세대출 금액", "loan", loan, "원", "1000000"),
         _calc_field("대상·지역", "type", "1", options=[
             ("1", "1주택자·수도권/규제지역"),
             ("2", "1주택자·그 외 지역"),
             ("3", "무주택자·수도권/규제지역"),
             ("4", "무주택자·그 외 지역")])],
        [_calc_row("2026년 보증비율", '<span data-out="r26">%d</span>%%' % r26),
         _calc_row("2027년 보증비율", '<span data-out="r27">%d</span>%%' % r27),
         _calc_row("2026년 보증기관 책임액", '<span data-out="g26">%s</span>' % _won(g26)),
         _calc_row("2027년 보증기관 책임액", '<span data-out="g27">%s</span>' % _won(g27)),
         _calc_row("은행 부담(2026 → 2027)", '<span data-out="b26">%s</span> → <span data-out="b27">%s</span>'
                   % (_won(b26), _won(b27))),
         _calc_row("보증기관 책임액 변화", '<span data-out="diff">%s</span>' % _won(diff), total=True)],
        "보증비율은 대출금 가운데 보증기관(HF·HUG·SGI)이 책임지는 비율입니다. 2026년(수도권·규제지역 80%·그 외 90%)과 2027년 1월 1일부터 바뀌는 비율(1주택자 수도권·규제지역 70%·그 외 80%, 무주택자 현행 유지)을 적용했습니다. "
        "비율이 낮아져도 대출 한도가 같은 비율로 줄어드는 것은 아니며, 실제 보증한도·대출 한도·금리는 보증기관 상품 한도, 소득 심사, 차주단위 DSR과 은행 심사에 따라 정해집니다. "
        "2027년 비율은 금융위원회 「부동산 시장 안정을 위한 금융 종합대책」(2026.8.13) 기준이고, 보증기관 내규 개정에 따라 세부 적용 시점은 달라질 수 있습니다.")


def calc_fuel_tax_cut():
    """유류세 인하 절감액 = 주유량 × 리터당 인하액(부가가치세 포함) — 재정경제부 2026.11.11 기준."""
    fuel, liters = 1, 50
    # 1 휘발유: 820→698원(15%), 2 경유: 581→436원(25%), 3 LPG 부탄: 203→152원(25%)
    table = {1: (820, 698, 15), 2: (581, 436, 25), 3: (203, 152, 25)}
    before, after, rate = table[int(fuel)]
    cut = before - after
    save = int(liters) * cut
    return _calc_shell(
        "fuel-tax-cut",
        "유종과 주유량을 넣으면 리터당 유류세 인하액과 2027년 1월 31일까지 아끼는 금액이 나옵니다.",
        [_calc_field("유종", "fuel", "1", options=[
            ("1", "휘발유 (15% 인하)"),
            ("2", "경유 (25% 인하)"),
            ("3", "LPG 부탄 (25% 인하)")]),
         _calc_field("주유량", "liters", liters, "L", "1")],
        [_calc_row("리터당 유류세(부가세 포함·인하 전 → 인하 후)",
                   '<span data-out="before">%s</span> → <span data-out="after">%s</span>'
                   % (_won(before), _won(after))),
         _calc_row('리터당 인하액(<b data-out="rate">%d</b>%% 인하)' % rate,
                   '<span data-out="cut">%s</span>' % _won(cut)),
         _calc_row('주유 <b data-out="literslabel">%s</b>L 절감액' % _num(liters),
                   '<span data-out="save">%s</span>' % _won(save)),
         _calc_row("2027년 2월 1일 인하 종료 시 부담 증가(같은 주유량)",
                   '<span data-out="revert">+%s</span>' % _won(save), total=True)],
        "부가가치세 10%를 포함한 리터당 유류세 기준입니다(재정경제부 「12월 이후 유류세 운용방안」 2026.11.11). "
        "휘발유 820원 → 698원, 경유 581원 → 436원, LPG 부탄 203원 → 152원이며 2026년 12월 1일~2027년 1월 31일 적용됩니다(LPG 부탄의 법령상 탄력세율은 kg당 275원 → 206원). "
        "2027년 2월 1일 이후에도 인하를 연장하지 않으면 법정 세율로 돌아가 같은 주유량만큼 부담이 늘어납니다. "
        "실제 주유 가격은 국제유가·정유사·주유소 마진에 따라 달라지며, 이 계산은 세금 차이만 보여 줍니다.")


def _card_income_deduction(salary, kids, card, debit, market, culture):
    """조세특례제한법 제126조의2 — 최저사용금액 25%, 공제율, 자녀 수 기본한도(제10항), 추가공제(제11항)."""
    salary, card, debit, market, culture = int(salary), int(card), int(debit), int(market), int(culture)
    kids = max(0, min(int(kids), 2))
    over70 = salary > 70000000
    th = _round_div(salary * 25, 100)
    if over70:
        culture = 0   # 총급여 7천만 원 초과자는 문화체육 사용분 우대(30%) 미적용
    total_use = card + debit + market + culture
    if over70:
        base_cap = (2500000, 2750000, 3000000)[kids]
        extra_cap = 2000000
    else:
        base_cap = (3000000, 3500000, 4000000)[kids]
        extra_cap = 3000000
    raw = 0
    if total_use > th:
        if th <= card:
            th_ded = _round_div(th * 15, 100)
        elif th <= card + debit + culture:
            th_ded = _round_div(card * 15, 100) + _round_div((th - card) * 30, 100)
        else:
            th_ded = (_round_div(card * 15, 100) + _round_div((debit + culture) * 30, 100)
                      + _round_div((th - card - debit - culture) * 40, 100))
        gross = (_round_div(market * 40, 100) + _round_div(culture * 30, 100)
                 + _round_div(debit * 30, 100) + _round_div(card * 15, 100))
        raw = max(gross - th_ded, 0)
    base = min(raw, base_cap)
    extra = 0
    if raw > base_cap:
        extra_src = min(_round_div(market * 40, 100) + _round_div(culture * 30, 100), extra_cap)
        extra = min(raw - base_cap, extra_src)
    return {"over70": over70, "kids": kids, "threshold": th, "basecap": base_cap, "raw": raw,
            "extra": extra, "total": base + extra}


def calc_card_income_deduction():
    """신용카드 등 사용금액 소득공제 — 2026년 귀속 자녀 수별 기본한도(350만·400만 원) 포함."""
    salary, kids, card, debit, market, culture = 50000000, 2, 20000000, 5000000, 0, 0
    r = _card_income_deduction(salary, kids, card, debit, market, culture)
    kids_label = ("없음", "1명", "2명 이상")[r["kids"]]
    flag = "한도 이내" if r["raw"] < r["basecap"] else "한도 적용"
    return _calc_shell(
        "card-income-deduction",
        "총급여·자녀 수와 결제수단별 사용액을 넣으면 2026년 귀속 신용카드 등 소득공제액이 나옵니다. 문화체육 사용분은 총급여 7천만 원 이하만 반영합니다.",
        [_calc_field("총급여", "salary", salary, "원", "100000"),
         _calc_field("자녀등 수", "kids", "2", options=[
             ("0", "없음"), ("1", "1명"), ("2", "2명 이상")]),
         _calc_field("신용카드", "card", card, "원", "100000"),
         _calc_field("직불·현금영수증", "debit", debit, "원", "100000"),
         _calc_field("전통시장·대중교통", "market", market, "원", "100000"),
         _calc_field("문화체육", "culture", culture, "원", "100000")],
        [_calc_row("최저사용금액(총급여의 25%)", '<span data-out="threshold">%s</span>' % _won(r["threshold"])),
         _calc_row('기본한도(자녀등 <b data-out="kidlabel">%s</b>)' % kids_label,
                   '<span data-out="basecap">%s</span>' % _won(r["basecap"])),
         _calc_row("한도 적용 전 공제액", '<span data-out="raw">%s</span>' % _won(r["raw"])),
         _calc_row("한도 초과 추가공제(전통시장·대중교통 등)", '<span data-out="extra">%s</span>' % _won(r["extra"])),
         _calc_row("최종 소득공제액",
                   '<span data-out="total">%s</span> <span class="calc-flag" data-out="capflag">%s</span>'
                   % (_won(r["total"]), esc(flag)), total=True)],
        "최저사용금액 = 총급여 × 25%이고, 이를 넘는 사용액에 공제율(신용카드 15%, 직불·현금영수증 30%, 전통시장·대중교통 40%, 문화체육 30%)을 곱한 뒤 최저사용금액에 해당하는 부분(같은 비율)을 빼 계산합니다(조세특례제한법 제126조의2 제2항). "
        "기본한도는 총급여 7천만 원 이하일 때 자녀등이 없으면 300만 원, 1명 350만 원, 2명 이상 400만 원이고(제10항), 7천만 원을 넘으면 250만·275만·300만 원입니다. "
        "기본한도를 넘는 공제액은 전통시장·대중교통(+7천만 원 이하 문화체육) 공제액을 한도로 추가 공제합니다(제11항, 7천만 원 이하 300만 원·초과 200만 원). "
        "총급여 7천만 원 초과 시 문화체육 사용분은 이 계산에서 반영하지 않으며(결제수단별 사용액에 합산), 원 단위 반올림으로 실제 연말정산·국세청 간소화 자료와 1원 차이가 날 수 있습니다.")


# 2026.2.27 개정 근로소득 간이세액표(소득세법 시행령 별표 2) 1인·자녀 0명 —
# 비과세 제외 월급여 770천원~10,000천원 구간. 770~1,500천원 5천원, 1,500~3,000천원 10천원,
# 3,000~10,000천원 20천원 간격이고, '-'는 0원이다.
TAX_TABLE_1 = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1040, 1110,
    1180, 1250, 1320, 1390, 1460, 1530, 1600, 1670, 1740, 1810, 1880, 1950, 2020, 2090, 2160, 2230, 2300, 2370, 2440, 2500,
    2570, 2640, 2710, 2780, 2850, 2920, 2990, 3060, 3130, 3200, 3270, 3340, 3410, 3480, 3550, 3620, 3700, 3810, 3910, 4010,
    4120, 4220, 4320, 4430, 4530, 4630, 4740, 4840, 4940, 5050, 5150, 5250, 5360, 5460, 5560, 5670, 5770, 5870, 5980, 6080,
    6180, 6290, 6390, 6490, 6600, 6700, 6800, 6910, 7010, 7110, 7210, 7320, 7420, 7520, 7630, 7730, 7830, 7940, 8040, 8140,
    8250, 8350, 8450, 8560, 8660, 8760, 8920, 9120, 9330, 9540, 9740, 9950, 10160, 10360, 10570, 10780, 10980, 11190, 11400, 11600,
    11810, 12020, 12220, 12430, 12640, 12840, 13050, 13260, 13460, 13670, 13880, 14080, 14290, 14500, 14700, 14910, 15110, 15320, 15530, 15730,
    15940, 16150, 16350, 16560, 16770, 16970, 17180, 17390, 17590, 17800, 18010, 18210, 18420, 18630, 18880, 19200, 19520, 19850, 20170, 20490,
    20810, 21130, 21450, 21770, 22090, 22420, 22740, 23060, 23380, 23700, 24020, 24340, 24660, 24990, 25310, 25630, 25950, 26270, 26590, 26910,
    27240, 27560, 27880, 28200, 28520, 28840, 29160, 29480, 29810, 30130, 30450, 30770, 31090, 31410, 31730, 32050, 32380, 32700, 33020, 33340,
    33660, 33980, 34300, 34630, 34950, 35270, 35600, 35940, 36280, 36630, 36970, 37310, 37650, 38000, 38340, 38830, 39690, 40540, 41400, 42260,
    43110, 43970, 44820, 45680, 46540, 47390, 48250, 49100, 49960, 50810, 51670, 52530, 53380, 54240, 55090, 55950, 56800, 57660, 58520, 59370,
    60230, 61080, 61940, 62790, 63650, 64510, 65360, 66220, 67070, 67930, 68780, 69640, 70500, 71350, 72210, 73060, 74350, 76060, 77770, 79480,
    81190, 82900, 84620, 86330, 88040, 89750, 91460, 93170, 95430, 97880, 100320, 102770, 105210, 107660, 110100, 112550, 114990, 117440, 119880, 122330,
    124770, 127220, 129660, 132110, 134550, 137000, 139440, 141890, 144330, 146780, 149220, 151670, 154110, 156560, 163920, 166590, 169260, 171930, 174600, 177270,
    179940, 182610, 185280, 187950, 190620, 193290, 195960, 198630, 201300, 203970, 206640, 209310, 211980, 214650, 217320, 219990, 222660, 225330, 228000, 230670,
    233340, 236010, 238680, 241350, 244020, 246690, 249360, 252030, 254700, 257370, 260040, 262840, 265650, 268450, 271260, 276560, 279370, 282170, 284980, 287780,
    290590, 293390, 296200, 299000, 301810, 304610, 307420, 310220, 313030, 315830, 318640, 321440, 324250, 327050, 329860, 332660, 335470, 338270, 341080, 343880,
    346690, 349490, 352300, 355100, 357910, 360710, 363520, 366320, 369130, 371930, 374740, 377540, 380350, 383150, 385960, 388760, 391570, 394370, 397180, 399980,
    402790, 405590, 408400, 411200, 414010, 416810, 419620, 422420, 425230, 428030, 430840, 433640, 436450, 439250, 442060, 444860, 447670, 450470, 470380, 475720,
    478690, 483220, 487760, 492300, 496830, 501370, 505900, 510440, 514980, 519510, 524050, 528580, 533120, 537660, 542190, 546730, 551260, 555800, 560340, 564870,
    569410, 573940, 578480, 583020, 587550, 592090, 596620, 601160, 605700, 610230, 614770, 619300, 623840, 628380, 632910, 637450, 641980, 646520, 651060, 655590,
    660130, 664660, 669200, 673740, 678270, 682810, 687340, 691880, 696420, 700950, 705490, 710020, 714560, 719100, 723630, 728170, 732700, 737240, 741780, 746310,
    750850, 755380, 759920, 764460, 768990, 773530, 778060, 782600, 787140, 791670, 796210, 800740, 805280, 809820, 814350, 818890, 823420, 827960, 832500, 837030,
    841570, 846100, 850640, 855180, 859710, 864250, 868780, 873320, 877860, 882390, 886930, 891460, 896000, 900540, 905070, 909610, 914140, 918680, 923220, 927750,
    932290, 936820, 941360, 945900, 950430, 954970, 959500, 964040, 968580, 973110, 977650, 982180, 986720, 991260, 995790, 1000330, 1004860, 1009400, 1013940, 1018470,
    1023010, 1027540, 1032080, 1036740, 1041420, 1046100, 1050780, 1055460, 1060140, 1064820, 1069500, 1074180, 1078860, 1083540, 1088220, 1092900, 1097580, 1102260, 1106940, 1111620,
    1116300, 1120980, 1125660, 1130340, 1135020, 1139700, 1144380, 1149060, 1153740, 1158420, 1163100, 1167780, 1172460, 1177140, 1181820, 1186500, 1191180, 1195860, 1200540, 1205220,
    1209900, 1214580, 1219260, 1223940, 1228620, 1233300, 1237980, 1244640, 1251470, 1258290, 1265120, 1271940, 1278770, 1285590, 1292420, 1299240, 1306070, 1312890, 1319720, 1326540,
    1333370, 1340190, 1347020, 1353840, 1360670, 1367490, 1374320, 1381140, 1387970, 1394790, 1401620, 1408440, 1415270, 1422090, 1428920, 1435740, 1442570, 1449390, 1456220, 1463040,
    1469870, 1476690, 1483520, 1490340, 1497170, 1503990,
]

# 2026.2.27 개정 근로소득 간이세액표(소득세법 시행령 별표 2) 공제대상가족 2명·3명 열 —
# 770천 원~2,300천 원 구간을 TAX_TABLE_1 과 같은 인덱스로 담았다. min-wage-2027 계산기에만 쓴다.
TAX_TABLE_2 = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1060, 1170, 1270, 1370, 1480, 1580,
    1680, 1790, 1890, 1990, 2100, 2200, 2300, 2410, 2510, 2610, 2710, 2820, 2920, 3020, 3130, 3230, 3330, 3440, 3540, 3640,
    3750, 3850, 3950, 4060, 4160, 4260, 4420, 4620, 4830, 5040, 5240, 5450, 5660, 5860, 6070, 6280, 6480, 6690, 6900, 7100,
    7310, 7520, 7720, 7930, 8140, 8340, 8550, 8760, 8960, 9170, 9380, 9580, 9790, 10000, 10200, 10410, 10610, 10820, 11030, 11230,
    11440, 11650, 11850, 12060, 12270, 12470, 12680, 12890, 13090, 13300, 13510, 13710, 13920, 14130, 14330, 14540, 14750, 14950, 15160, 15370,
    15570, 15780, 15990, 16190, 16400, 16600, 16810, 17020, 17220, 17430, 17640, 17840, 18050, 18260, 18460, 18670, 18950, 19270, 19590, 19910,
    20240, 20560, 20880, 21200, 21520, 21840, 22160,
]

TAX_TABLE_3 = [
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 1040, 1240, 1440, 1640, 1830, 2030, 2230, 2430, 2630, 2830, 3020, 3220,
    3420, 3620, 3820, 4020, 4220, 4410, 4610, 4810, 5010, 5210, 5410, 5600, 5800, 6000, 6200, 6400, 6600, 6800, 6990, 7190,
    7390, 7590, 7790, 7990, 8180, 8380, 8580, 8780, 8980, 9180, 9380, 9570, 9770, 9970, 10170, 10370, 10570, 10760, 10960, 11160,
    11360, 11560, 11760, 11960, 12150, 12350, 12550,
]


def _tax_table_family(taxable, family):
    """2026.2.27 개정 간이세액표 — 비과세 제외 월급여(원) 구간의 소득세(공제대상가족 1·2·3명)."""
    if taxable < 770000:
        return 0
    if taxable < 1500000:
        idx = (taxable - 770000) // 5000
    elif taxable < 3000000:
        idx = 146 + (taxable - 1500000) // 10000
    else:
        idx = 296 + (taxable - 3000000) // 20000
    family = int(family)
    table = TAX_TABLE_1 if family <= 1 else (TAX_TABLE_2 if family == 2 else TAX_TABLE_3)
    if idx >= len(table):
        idx = len(table) - 1
    return table[idx]


def _tax_table_1(taxable):
    """2026.2.27 개정 간이세액표 1인·자녀 0명 — 비과세 제외 월급여(원) 구간의 소득세."""
    if taxable < 770000:
        return 0
    if taxable < 1500000:
        idx = (taxable - 770000) // 5000
    elif taxable < 3000000:
        idx = 146 + (taxable - 1500000) // 10000
    else:
        idx = 296 + (taxable - 3000000) // 20000
    if idx >= len(TAX_TABLE_1):
        idx = len(TAX_TABLE_1) - 1
    return TAX_TABLE_1[idx]


def _net_pay_2027(annual, meal):
    """연봉·월 비과세 식대 → 2027년 1월 근로자 부담 공제와 월 실수령액(10원 미만 절사)."""
    annual, meal = int(annual), int(meal)
    if annual > 120000000:
        annual = 120000000
    if meal < 0:
        meal = 0
    month = _r(annual / 12.0)
    taxable = max(month - meal, 0)
    base = min(max((taxable // 1000) * 1000, 410000), 6590000)   # 기준소득월액(천원 미만 절사·상하한)
    pension = (base * 5 // 1000) * 10             # 기준소득월액 × 5.0%, 10원 미만 절사
    health = (taxable * 3595 // 1000000) * 10     # 보수월액 × 3.595%, 10원 미만 절사
    ltc = (health * 1390 // 100000) * 10          # 건강보험료 × 13.90%, 10원 미만 절사
    employ = (taxable * 9 // 10000) * 10          # 보수월액 × 0.9%, 10원 미만 절사
    insurance = pension + health + ltc + employ
    tax = _tax_table_1(taxable)                   # 간이세액표 1인·자녀 0명
    local = (tax * 10 // 1000) * 10               # 지방소득세 10%, 10원 미만 절사
    net = month - insurance - tax - local
    return {"month": month, "taxable": taxable, "pension": pension, "health": health, "ltc": ltc,
            "employ": employ, "insurance": insurance, "tax": tax, "local": local, "net": net,
            "annualNet": net * 12}


def calc_net_pay_2027():
    """2027년 연봉 실수령액 — 국민연금 5.0%·건강보험 3.595%·장기요양 13.90%·고용보험 0.9% + 간이세액표 1인."""
    annual, meal = 36000000, 0
    a = _net_pay_2027(annual, meal)
    b = _net_pay_2027(annual, 200000)
    diff = b["net"] - a["net"]
    return _calc_shell(
        "net-pay-2027",
        "연봉과 비과세 식대를 넣으면 2027년 1월 4대보험·간이세액표 1인 기준으로 월 실수령액이 나옵니다. 식대 20만 원 비과세 포함 시 금액도 함께 보여 줍니다.",
        [_calc_field("연봉(세전)", "annual", annual, "원", "1000000"),
         _calc_field("월 비과세 식대", "meal", "0", options=[
             ("0", "없음 (0원)"), ("100000", "10만 원"), ("200000", "20만 원")])],
        [_calc_row("월 세전 급여(연봉 ÷ 12)", '<span data-out="month">%s</span>' % _won(a["month"])),
         _calc_row("과세 월급여(비과세 식대 제외)", '<span data-out="taxable">%s</span>' % _won(a["taxable"])),
         _calc_row("국민연금(기준소득월액의 5.0%)", '<span data-out="pension">%s</span>' % _won(a["pension"])),
         _calc_row("건강보험(보수월액의 3.595%)", '<span data-out="health">%s</span>' % _won(a["health"])),
         _calc_row("장기요양보험(건강보험의 13.90%)", '<span data-out="ltc">%s</span>' % _won(a["ltc"])),
         _calc_row("고용보험(0.9%·실업급여)", '<span data-out="employ">%s</span>' % _won(a["employ"])),
         _calc_row("4대보험 합계(근로자 부담)", '<span data-out="insurance">%s</span>' % _won(a["insurance"])),
         _calc_row("소득세(간이세액표 1인·자녀 0명)", '<span data-out="tax">%s</span>' % _won(a["tax"])),
         _calc_row("지방소득세(소득세의 10%)", '<span data-out="local">%s</span>' % _won(a["local"])),
         _calc_row("월 실수령액", '<span data-out="net">%s</span>' % _won(a["net"]), total=True),
         _calc_row("연 실수령액(월 실수령액 × 12)", '<span data-out="annualNet">%s</span>' % _won(a["annualNet"])),
         _calc_row("식대 20만 원 비과세 포함 시 월 실수령액", '<span data-out="net20">%s</span>' % _won(b["net"])),
         _calc_row("식대 20만 원 반영 차이", '<span data-out="diff20">%s%s</span>'
                   % ("+" if diff > 0 else "", _won(diff)))],
        "연봉 ÷ 12를 원 단위로 반올림한 월급여에서 비과세 식대를 뺀 금액으로 계산합니다. 국민연금은 기준소득월액(천 원 미만 절사, 2026.7~2027.6 하한 410만·상한 659만) × 5.0%, 건강보험은 보수월액 × 3.595%, 장기요양은 건강보험료 × 13.90%, 고용보험은 보수월액 × 0.9%이고, 법령(국민연금법 제117조·국민건강보험법 제107조·국고금관리법 제47조)에 따라 보험료와 지방소득세의 10원 미만 끝수는 버립니다. "
        "소득세는 소득세법 시행령 별표 2 간이세액표(2026.2.27 개정) 1인·자녀 0명 기준으로 비과세 제외 월급여 구간을 찾습니다. "
        "장기요양 13.90%는 2026.10.30 장기요양위원회 의결·2027.1.1 시행 예정(시행령 공포 전)이고, 고용보험 0.9%는 현행 시행령 기준(1.0% 인상안 공포 전)입니다. "
        "연봉 1억 2,000만 원(월 1,000만 원)까지 계산하며, 상여·연말정산·부양가족 수·80%·120% 선택에 따라 실제 급여명세서와 달라질 수 있습니다.")


# 전기장판 전기세 위젯 — 한전 주택용 전력(저압, 기타계절) 2026년 4분기 기준.
# 사용량을 0.1kWh 단위(tenths)로 두고 정수로 계산한다(calc.js 와 같은 식·같은 끝수 처리).
def _round_div(n, d):
    """0 이상 정수의 원 단위 반올림(.5는 올림) — calc.js 의 roundDiv() 와 같다."""
    return (2 * n + d) // (2 * d)


def _kepco_bill(tenths):
    """월 사용량(0.1kWh 단위) → 주택용 전력(저압) 청구액(원). 기본요금·전력량요금·기후환경·연료비조정 → 부가세 10% → 기금 2.7% → 10원 미만 절사."""
    if tenths <= 0:
        return {"base": 0, "total": 0}
    base = 910 if tenths <= 2000 else (1600 if tenths <= 4000 else 7300)
    b1 = min(tenths, 2000)
    b2 = max(0, min(tenths, 4000) - 2000)
    b3 = max(0, min(tenths, 10000) - 4000)
    b4 = max(0, tenths - 10000)
    # 0.1kWh × 단가(원/kWh×10) ÷ 100 = 원 (전력량요금은 원 미만 절사)
    energy = (b1 * 1200 + b2 * 2146 + b3 * 3073 + b4 * 7362) // 100
    climate = (tenths * 9) // 10          # 기후환경요금 9.0원/kWh, 원 미만 절사
    fuel = (tenths * 5) // 10             # 연료비조정요금 +5.0원/kWh(2026년 4분기), 원 미만 절사
    subtotal = base + energy + climate + fuel
    vat = (subtotal * 10 + 50) // 100            # 부가가치세 10%, 원 미만 4사5입
    fund = (subtotal * 27 // 10000) * 10         # 전력산업기반기금 2.7%, 10원 미만 절사
    total = ((subtotal + vat + fund) // 10) * 10  # 청구금액 10원 미만 절사
    return {"base": base, "total": total}


def _electric_mat_calc(watts, hours, base_kwh):
    """소비전력·하루 시간·기존 월 사용량 → 추가 사용량(0.1kWh), 월 합계, 1kWh당 부담, 기본요금, 추가 월 요금."""
    watts = min(max(watts, 0.0), 10000.0)
    hours = min(max(hours, 0.0), 24.0)
    base_kwh = min(max(base_kwh, 0.0), 5000.0)
    add_t = _r(watts * hours * 30 / 100.0)      # W × 시간 × 30일 ÷ 100 = 0.1kWh 단위
    base_t = _r(base_kwh * 10)
    total_t = base_t + add_t
    before = _kepco_bill(base_t)
    after = _kepco_bill(total_t)
    if total_t <= 2000:
        tier_t = 1340
    elif total_t <= 4000:
        tier_t = 2286
    else:
        tier_t = 3213
    # (전력량요금 + 기후환경 9.0 + 연료비조정 5.0) × 1.10 × 1.027, 원 단위 반올림
    rate = (tier_t * 11297 + 50000) // 100000
    return {"add_t": add_t, "total_t": total_t, "rate": rate,
            "extra": after["total"] - before["total"],
            "base_before": before["base"], "base_after": after["base"]}


def calc_electric_mat_bill():
    """전기장판 전기세 — 한전 주택용 전력(저압) 누진 1~3단계 + 기후환경·연료비조정·부가세·기금."""
    watts, hours, base_kwh = 100, 8, 100
    c = _electric_mat_calc(watts, hours, base_kwh)
    if c["base_before"] == 0:
        basefee = "0원 → %s" % _won(c["base_after"])
    elif c["base_before"] == c["base_after"]:
        basefee = "%s 유지" % _won(c["base_before"])
    else:
        basefee = "%s → %s" % (_won(c["base_before"]), _won(c["base_after"]))
    return _calc_shell(
        "electric-mat-bill",
        "소비전력과 하루 사용 시간, 기존 월 사용량을 넣으면 2026년 4분기 주택용 전력(저압) 누진요금으로 전기장판이 더하는 월 요금이 나옵니다. 한 달 30일 기준입니다.",
        [_calc_field("소비전력", "watts", watts, "W", "10"),
         _calc_field("하루 사용 시간", "hours", hours, "시간", "1"),
         _calc_field("기존 월 사용량", "basekwh", base_kwh, "kWh", "10")],
        [_calc_row("추가 사용량(30일)", '<span data-out="add">%s kWh</span>' % _num(c["add_t"] / 10.0)),
         _calc_row("월 합계 사용량", '<span data-out="total">%s kWh</span>' % _num(c["total_t"] / 10.0)),
         _calc_row("1kWh당 부담(합산 구간 기준)", '<span data-out="rate">%s</span>' % _won(c["rate"])),
         _calc_row("기본요금", '<span data-out="basefee">%s</span>' % basefee),
         _calc_row("추가 월 요금", '<span data-out="extra">%s%s</span>'
                   % ("+" if c["extra"] > 0 else "", _won(c["extra"])), total=True)],
        "한 달 30일 기준으로 소비전력(W) × 하루 사용 시간 × 30일 ÷ 1,000의 추가 사용량을 계산하고, 기존 월 사용량과 합친 사용량의 한전 주택용 전력(저압) 청구액에서 기존 청구액을 뺍니다. "
        "기본요금은 합산 사용량이 속한 구간의 금액(200kWh 이하 910원·201~400kWh 1,600원·400kWh 초과 7,300원) 하나만 부과하며, 구간 경계를 넘으면 차액이 함께 반영됩니다. "
        "전력량요금은 200kWh까지 120.0원, 201~400kWh 214.6원, 400kWh 초과 307.3원/kWh(7~8월 하계는 300·450kWh 경계, 12~2월·7~8월 1,000kWh 초과분은 736.2원/kWh)이고, "
        "여기에 기후환경요금 9.0원/kWh와 2026년 4분기 연료비조정단가 +5.0원/kWh를 더한 전기요금계에 부가가치세 10%(원 미만 4사5입)와 전력산업기반기금 2.7%(10원 미만 절사)를 붙인 뒤 10원 미만을 버립니다. "
        "1kWh당 부담은 합산 사용량이 속한 구간의 (전력량요금 + 9.0 + 5.0) × 1.10 × 1.027을 원 단위로 반올림한 값이고, 기본요금 변동분은 추가 월 요금에 따로 반영됩니다. "
        "기타계절(1~6월·9~12월) 주택용 저압 기준이며 복지할인·대가족 할인·검침일 일할 계산·TV수신료는 반영하지 않았습니다.")


def calc_gym_refund():
    """헬스장 중도해지 환불 — 소비자분쟁해결기준 체육시설업(이용일수 비례 + 총 이용금액 10% 위약금)."""
    contract, total_days, used_days = 360000, 180, 60
    penalty = _round_div(contract * 10, 100)
    used_amt = _round_div(contract * used_days, total_days)
    refund = max(contract - used_amt - penalty, 0)
    pre = max(contract - penalty, 0)
    pct = _round_div(refund * 1000, contract) / 10.0
    return _calc_shell(
        "gym-refund",
        "총 계약금액과 계약 일수, 이용 일수를 넣으면 소비자분쟁해결기준의 이용일수 비례 공제액과 10% 위약금을 빼고 법정 환불액이 나옵니다.",
        [_calc_field("총 계약금액", "contract", contract, "원", "10000"),
         _calc_field("계약 기간", "total", total_days, "일", "1"),
         _calc_field("이용 일수", "used", used_days, "일", "1")],
        [_calc_row("해지 시점", '<span data-out="stage">개시 후 해지</span>'),
         _calc_row("이용일수 비례 공제액", '<span data-out="usedamt">%s</span>' % _won(used_amt)),
         _calc_row("위약금(총 계약금액의 10%)", '<span data-out="penalty">%s</span>' % _won(penalty)),
         _calc_row("법정 환불액", '<span data-out="refund">%s</span>' % _won(refund), total=True),
         _calc_row("개시 전 해지 시 환불액", '<span data-out="pre">%s</span>' % _won(pre)),
         _calc_row("환불 비율", '<span data-out="pct">%s%%</span>' % _num(pct))],
        "총 계약금액(결제금액, 보증금 제외)에서 해지 의사가 사업자에게 도달한 날까지의 이용일수에 해당하는 금액과 위약금(총 계약금액의 10%)을 뺀 금액입니다. "
        "공정거래위원회 「소비자분쟁해결기준」 체육시설업(2025.12.18. 개정 제2025-14호)과 방문판매 등에 관한 법률 제32조·공정거래위원회 고시 제2019-9호(헬스·피트니스업 위약금 상한 총계약대금의 10%)의 소비자 귀책 기준입니다. "
        "계약 기간 원 단위·이용일수 비례 공제액은 원 단위 반올림(.5는 올림)입니다. 이용 일수 0일이면 개시 전 해지로 위약금만 공제하고, 이용 일수가 계약 기간 이상이면 환불액은 0원입니다. "
        "사업자 귀책 사유면 같은 공제액에 위약금 10%를 빼는 대신 더합니다. 이용 횟수제 계약, 계약서 특약, 사은품 가액, 환불 지연이자(연 15%)에 따라 달라질 수 있습니다.")


# 연금저축·IRP 세액공제 위젯 — 소득세법 제59조의3(2026년 귀속, 시행 2026.7.1.).
def _pension_tax_credit_calc(pension, irp, kind, income):
    """연금저축·IRP 납입액과 소득 → 공제 대상 납입액, 공제율, 세액공제(소득세)·지방소득세·합계, 공제 제외액."""
    pension = _r(min(max(pension, 0.0), 100000000.0))
    irp = _r(min(max(irp, 0.0), 100000000.0))
    income = _r(min(max(income, 0.0), 1000000000.0))
    threshold = 45000000 if int(kind) == 2 else 55000000
    eligible = min(min(pension, 6000000) + irp, 9000000)
    rate = 15 if income <= threshold else 12
    credit = _round_div(eligible * rate, 100)
    local = _round_div(credit, 10)
    return {"eligible": eligible, "rate": rate, "credit": credit, "local": local,
            "total": credit + local, "excluded": max(pension + irp - eligible, 0)}


def calc_pension_tax_credit():
    """연금저축·IRP 세액공제 — 연금저축 600만·합산 900만 원 한도, 15%·12% + 지방소득세 10%."""
    pension, irp, kind, income = 6000000, 3000000, 1, 50000000
    c = _pension_tax_credit_calc(pension, irp, kind, income)
    return _calc_shell(
        "pension-tax-credit",
        "연금저축·IRP 납입액과 총급여를 넣으면 2026년 귀속 연금계좌 세액공제의 공제 대상 납입액과 절감액이 나옵니다.",
        [_calc_field("연금저축 납입액", "pension", pension, "원", "100000"),
         _calc_field("IRP·퇴직연금 납입액", "irp", irp, "원", "100000"),
         _calc_field("소득 구분", "kind", "1", options=[
             ("1", "근로소득만"),
             ("2", "근로 외 소득(종합)")]),
         _calc_field("총급여 또는 종합소득금액", "income", income, "원", "1000000")],
        [_calc_row("공제 대상 납입액", '<span data-out="eligible">%s</span>' % _won(c["eligible"])),
         _calc_row("적용 공제율", '<span data-out="rate">%d%%</span>' % c["rate"]),
         _calc_row("세액공제액(소득세)", '<span data-out="credit">%s</span>' % _won(c["credit"])),
         _calc_row("지방소득세 감액(10%)", '<span data-out="local">%s</span>' % _won(c["local"])),
         _calc_row("합계 절감(지방소득세 포함)", '<span data-out="total">%s</span>' % _won(c["total"]), total=True),
         _calc_row("한도 초과로 공제 제외되는 납입액", '<span data-out="excluded">%s</span>' % _won(c["excluded"]))],
        "공제 대상 납입액 = min(연금저축 납입액, 600만 원) + IRP·퇴직연금 납입액을 합한 뒤 900만 원 한도로 줄인 금액입니다(소득세법 제59조의3 제1항). "
        "공제율은 총급여 5,500만 원 이하(근로소득만 있는 경우) 또는 종합소득금액 4,500만 원 이하이면 15%, 초과하면 12%이고, 지방소득세는 소득세 세액공제액의 10%입니다. "
        "지방소득세를 포함한 체감 공제율은 16.5%·13.2%이며, 세액공제액은 공제 대상 납입액 × 공제율의 원 단위 반올림(.5는 올림), 지방소득세는 그 10%의 원 단위 반올림입니다. "
        "실제 공제액은 결정세액 한도 안에서 정해지고(소득세법 제61조 제2항), 900만 원을 넘겨 낸 금액은 그해 공제 대상에서 빠지며 이듬해 전환 신청으로 공제받을 수 있습니다. "
        "ISA 만기 전환금(전환금액의 10%·최대 300만 원) 추가 한도와 세액공제 받지 않은 납입원금은 이 계산에 넣지 않았습니다.")


# 2027년 실업급여(구직급여) 위젯 — 고용보험법 제45·46·50조·별표 1, 시행령 제68조, 고시 제2026-60호.
def _unemployment_2027_calc(when, hours, tenure, age):
    """이직일·1일 소정근로시간·피보험기간·연령 → 하한·현행 상한·개정안 상한(안)·소정급여일수."""
    year = 2027 if int(when) == 2027 else 2026
    hours = min(max(int(hours), 1), 8)
    minwage = 10700 if year == 2027 else 10320
    lower = _round_div(minwage * hours * 80, 100)
    upper = _round_div(113500 * 60, 100)
    draft_base = (minwage * 8 * 1374) // 1000
    draft_upper = (draft_base * 60) // 100
    idx = {0: 0, 1: 1, 3: 2, 5: 3, 10: 4}.get(int(tenure), 1)
    days = ([120, 180, 210, 240, 270] if int(age) == 1 else [120, 150, 180, 210, 240])[idx]
    return {"year": year, "minwage": minwage, "lower": lower, "upper": upper,
            "draft_upper": draft_upper, "days": days}


def calc_unemployment_2027():
    """2027년 실업급여 하한·상한 — 이직일·1일 소정근로시간·피보험기간·연령 기준."""
    when, hours, tenure, age = 2027, 8, 1, 0
    c = _unemployment_2027_calc(when, hours, tenure, age)
    gap = c["lower"] - c["upper"]
    if gap > 0:
        gap_txt = " (하한보다 %s 낮음)" % _won(gap)
    elif gap < 0:
        gap_txt = " (하한보다 %s 높음)" % _won(-gap)
    else:
        gap_txt = " (하한과 같음)"
    if c["lower"] >= c["upper"]:
        rng = "%s (하한만 적용)" % _won(c["lower"])
    else:
        rng = "%s ~ %s" % (_won(c["lower"]), _won(c["upper"]))
    draft_txt = ("%s (안·공포 전)" % _won(c["draft_upper"]) if c["year"] == 2027
                 else "적용 대상 아님(경과조치)")
    max_day = c["draft_upper"] if c["year"] == 2027 else c["upper"]
    max_total_txt = ("%s (안)" % _won(max_day * c["days"]) if c["year"] == 2027
                     else _won(max_day * c["days"]))
    return _calc_shell(
        "unemployment-2027",
        "이직일과 1일 소정근로시간, 피보험기간, 연령을 고르면 2027년(또는 2026년) 이직 구직급여의 1일 하한·상한과 소정급여일수, 총액이 나옵니다.",
        [_calc_field("이직일", "when", "2027", options=[("2027", "2027년 이직"), ("2026", "2026년 이직")]),
         _calc_field("1일 소정근로시간", "hours", "8", options=[("8", "8시간"), ("7", "7시간"), ("6", "6시간"), ("5", "5시간"), ("4", "4시간")]),
         _calc_field("피보험기간", "tenure", "1", options=[("0", "1년 미만"), ("1", "1~3년"), ("3", "3~5년"), ("5", "5~10년"), ("10", "10년 이상")]),
         _calc_field("연령 구분", "age", "0", options=[("0", "50세 미만"), ("1", "50세 이상·장애인")])],
        [_calc_row("적용 최저임금(시간급)", '<span data-out="minwage">%s</span>' % _won(c["minwage"])),
         _calc_row("1일 하한액(최저구직급여일액)", '<span data-out="lower">%s</span>' % _won(c["lower"])),
         _calc_row("1일 상한액(현행 시행령)", '<span data-out="upper">%s%s</span>' % (_won(c["upper"]), gap_txt)),
         _calc_row("현행 조문 1일 금액 범위", '<span data-out="range">%s</span>' % rng),
         _calc_row("1일 상한액(개정안 확정 시)", '<span data-out="draftcap">%s</span>' % draft_txt),
         _calc_row("소정급여일수(별표 1)", '<span data-out="days">%d일</span>' % c["days"]),
         _calc_row("하한 기준 총액", '<span data-out="lowtotal">%s</span>' % _won(c["lower"] * c["days"]), total=True),
         _calc_row("최대 총액(상한 기준)", '<span data-out="maxtotal">%s</span>' % max_total_txt)],
        "1일 하한액(최저구직급여일액) = 이직일 당시 최저임금 × 이직 전 1일 소정근로시간 × 80%이고(고용보험법 제45조 제4항·제46조 제1항 제2호), 2027년 이직자는 최저임금 10,700원(고용노동부 고시 제2026-60호), 2026년 이직자는 10,320원입니다. "
        "1일 상한액(현행) = 기초일액 상한 113,500원 × 60% = 68,100원(고용보험법 시행령 제68조 제1항)이고, 60%로 계산한 금액이 하한보다 낮으면 하한을 지급합니다(제46조 제2항). "
        "1일 상한액(개정안) = 최저임금 10,700원 × 8시간 × 1,000분의 1,374 = 117,614원 × 60% = 70,568원(원 미만 버림)이지만, 2026-12-24 현재 고용노동부 공고 제2026-446호(2026.9.22. 입법예고) 단계로 공포 전이며 시행 전 이직자에게는 종전 규정을 적용하는 경과조치가 붙어 있습니다. "
        "소정급여일수는 피보험기간과 이직일 현재 연령에 따른 별표 1의 일수(50세 미만 120~240일, 50세 이상 및 장애인 120~270일)입니다. "
        "총액은 1일 금액 × 소정급여일수로 단순 계산한 값이고, 실제 지급은 7일 대기기간(제49조)과 실업인정일 수에 따라 달라지며, 이직 사유가 제58조 수급 제한에 걸리면 금액과 관계없이 받을 수 없습니다.")


# 2027년 자동차세 연납 위젯 — 지방세법 제127조·제128조 제3항(시행 2027.1.1.), 시행령 제125조 제6항(이자율 100분의 5).
def _car_tax_prepay_calc(when, kind, cc, age):
    """시기·차종·배기량·차령 → 연세액, 공제 대상, 공제액, 납부액, 지방교육세, 절감액."""
    when = int(when)
    kind = int(kind)
    cc = min(max(float(cc), 0.0), 10000.0)
    age_i = min(max(float(age), 0.0), 50.0)
    cc = int(cc + 0.5)
    age_i = int(age_i + 0.5)
    if kind == 1:
        a = 100000
        annual = 100000
    else:
        rate = 80 if cc <= 1000 else (140 if cc <= 1600 else 200)
        a = cc * rate
        n = min(age_i, 12)
        annual = a if n < 3 else _round_div(a * (100 - 5 * (n - 2)), 100)
    each = _round_div(annual, 2)
    if when == 1:
        base = annual
        discount = _round_div(annual * 334 * 5, 36500)
        scope = "연세액 전체(1년 치)"
        rate_txt = "약 4.575% (334/365일 × 5%)"
    elif when == 3:
        base = annual
        discount = _round_div(annual * 275 * 5, 36500)
        scope = "연세액 전체(1년 치)"
        rate_txt = "약 3.767% (275/365일 × 5%)"
    elif when == 6:
        base = each
        discount = _round_div(each * 5, 100)
        scope = "제2기분(하반기)만 · 제1기분은 6월 정기분"
        rate_txt = "제2기분의 5% (연세액의 약 2.5%)"
    else:
        base = each
        discount = _round_div(each * 92 * 5, 18400)
        scope = "제2기분(하반기)만 · 제1기분은 6월 정기분"
        rate_txt = "제2기분의 1.25% (92/184일 × 5%)"
    paytax = base - discount
    edu = _round_div(paytax * 30, 100)
    total = paytax + edu
    baseline = base + _round_div(base * 30, 100)
    saving = baseline - total
    if kind == 1 or annual <= 100000:
        flag = "6·9월 연납 대상 아님" if when in (6, 9) else "10만 원 이하 차량"
    else:
        flag = "표준세율 기준"
    return {"annual": annual, "each": each, "base": base, "discount": discount, "paytax": paytax,
            "edu": edu, "total": total, "baseline": baseline, "saving": saving,
            "scope": scope, "rate": rate_txt, "flag": flag}


def calc_car_tax_prepay():
    """2027년 자동차세 연납 — 시기·차종·배기량·차령 기준(기본값 1월·1,999cc·차령 5년)."""
    c = _car_tax_prepay_calc("1", "0", 1999, 5)
    return _calc_shell(
        "car-tax-prepay",
        "연납 시기와 차종, 배기량, 차령을 고르면 2027년 자동차세 연납 공제액과 지방교육세를 반영한 납부액, 정기분 대비 절감액이 나옵니다.",
        [_calc_field("연납 시기", "when", "1", options=[("1", "1월"), ("3", "3월"), ("6", "6월"), ("9", "9월")]),
         _calc_field("차종", "kind", "0", options=[("0", "일반 승용"), ("1", "전기·수소 승용")]),
         _calc_field("배기량", "cc", 1999, "cc", "100"),
         _calc_field("차령", "age", 5, "년", "1")],
        [_calc_row("연납 대상 범위", '<span data-out="scope">%s</span>' % c["scope"]),
         _calc_row("연세액(자동차세, 차령 경감 반영)", '<span data-out="annual">%s</span>' % _won(c["annual"])),
         _calc_row("공제 대상 세액", '<span data-out="base">%s</span>' % _won(c["base"])),
         _calc_row("적용 공제율", '<span data-out="rate">%s</span>' % c["rate"]),
         _calc_row("연납 공제액(자동차세)", '<span data-out="discount">%s</span>' % _won(c["discount"])),
         _calc_row("연납 납부액(자동차세)", '<span data-out="paytax">%s</span>' % _won(c["paytax"])),
         _calc_row("지방교육세(납부할 자동차세의 30%)", '<span data-out="edu">%s</span>' % _won(c["edu"])),
         _calc_row("연납 합계(자동차세+지방교육세)", '<span data-out="total">%s</span>' % _won(c["total"]), total=True),
         _calc_row("정기분 대비 절감액(지방교육세 포함)", '<span data-out="saving">%s</span>' % _won(c["saving"])),
         _calc_row("적용 기준", '<span data-out="flag">%s</span>' % c["flag"])],
        "지방세법 제128조 제3항 계산식과 같은 법 시행령 제125조 제6항의 이자율 100분의 5(2024.12.31. 개정, 적용 기한 없음)로 계산합니다. "
        "1·3월은 연세액 × (납부기한 다음 날부터 12월 31일까지 일수 ÷ 365, 2027년 334일·275일) × 5%, 6월은 제2기분 세액 × 5%, 9월은 제2기분 세액 × (92일 ÷ 184일) × 5%입니다. "
        "6월·9월 연납은 제2기분(하반기) 세액만 미리 내며 제1기분은 6월 정기분으로 별도 납부합니다. "
        "연세액 = 배기량 × cc당 세액(1,000cc 이하 80원·1,600cc 이하 140원·1,600cc 초과 200원, 제127조 제1항)이고, 차령 3년 이상은 5%×(차령−2), 12년 초과는 12년으로 보아 최대 50%를 경감합니다. "
        "전기·수소 승용차(그 밖의 승용자동차)는 비영업용 정액 연 100,000원이고 차령 경감은 적용되지 않습니다. 지방교육세는 납부할 자동차세액의 30%(제151조 제1항 제7호)입니다. "
        "연세액 10만 원 이하 차량은 제128조 제4항에 따라 제1기분 부과 시 전액 고지(제2기분 세액의 5% 공제)될 수 있어 6·9월 연납 대상이 아니며, 1·3월만 신청할 수 있습니다. "
        "원 단위 반올림(.5는 올림) 값이라 10원 미만 단수 처리·조례 탄력세율·감면·납부기한 연장(2027년 1월은 2월 1일까지)에 따라 고지서와 차이가 날 수 있으며, 최종 금액은 위택스 신고 화면이 기준입니다.")



def _min_wage_2027_calc(hours, family):
    """주 소정근로시간(15~40시간)·공제대상 가족 수 → 2027년 최저임금 월 환산·세전 월급·4대보험·세금·실수령 추정."""
    hours = int(hours)
    family = int(family)
    month_hours = (146 * hours + 14) // 28          # (주 소정근로 + 주휴) × 365 ÷ 7 ÷ 12, 반올림(.5는 올림)
    holiday_hours = hours / 5.0                      # 주휴 = 주 소정근로 ÷ 40 × 8
    gross = month_hours * 10700                      # 2027년 최저임금 시간급 10,700원(고시 제2026-60호)
    no_holiday_hours = (730 * hours + 84) // 168     # 주휴 제외 월 환산시간 = 주 소정근로 × 365 ÷ 7 ÷ 12
    holiday_pay = gross - no_holiday_hours * 10700   # 주휴수당 포함분(월)
    base = min(max((gross // 1000) * 1000, 410000), 6590000)   # 기준소득월액(천 원 미만 절사, 2026.7~2027.6)
    pension = (base * 5 // 1000) * 10                # 국민연금 5.0%, 10원 미만 절사
    health = (gross * 3595 // 1000000) * 10          # 건강보험 3.595%, 10원 미만 절사
    ltc = (health * 1390 // 100000) * 10             # 장기요양 13.90%, 10원 미만 절사
    employ = (gross * 9 // 10000) * 10               # 고용보험 0.9%, 10원 미만 절사
    insurance = pension + health + ltc + employ
    tax = _tax_table_family(gross, family)           # 간이세액표(2026.2.27 개정) 공제대상가족 1·2·3명
    local = (tax * 10 // 1000) * 10                  # 지방소득세 10%, 10원 미만 절사
    net = gross - insurance - tax - local
    return {"hours": hours, "family": family, "monthHours": month_hours, "holidayHours": holiday_hours,
            "gross": gross, "holidayPay": holiday_pay, "pension": pension, "health": health, "ltc": ltc,
            "employ": employ, "insurance": insurance, "tax": tax, "local": local, "net": net}


def calc_min_wage_2027():
    """2027년 최저임금 월급 실수령 — 주 소정근로시간·공제대상 가족 수(기본값 40시간·1명)."""
    c = _min_wage_2027_calc(40, 1)
    return _calc_shell(
        "min-wage-2027",
        "주 소정근로시간(15~40시간)과 공제대상 가족 수를 고르면 2027년 최저임금 10,700원 기준 주휴수당 포함 월 환산시간, 세전 월급, 4대보험·소득세를 뺀 월 실수령 추정액이 나옵니다.",
        [_calc_field("주 소정근로시간", "hours", 40, "시간", "1"),
         _calc_field("공제대상 가족 수(본인 포함)", "family", "1", options=[
             ("1", "1명 (본인)"), ("2", "2명 (본인+배우자 등)"), ("3", "3명 (본인+배우자+자녀 등)")])],
        [_calc_row("주휴시간(주 소정근로 ÷ 5)", '<span data-out="holiday">%s시간</span>' % _num(c["holidayHours"])),
         _calc_row("월 환산시간(주휴 포함)", '<span data-out="monthHours">%s시간</span>' % c["monthHours"]),
         _calc_row("주휴수당 포함분(월)", '<span data-out="holidayPay">%s</span>' % _won(c["holidayPay"])),
         _calc_row("세전 월급(10,700원 × 월 환산시간)", '<span data-out="gross">%s</span>' % _won(c["gross"])),
         _calc_row("국민연금(기준소득월액의 5.0%)", '<span data-out="pension">%s</span>' % _won(c["pension"])),
         _calc_row("건강보험(보수월액의 3.595%)", '<span data-out="health">%s</span>' % _won(c["health"])),
         _calc_row("장기요양보험(건강보험료의 13.90%)", '<span data-out="ltc">%s</span>' % _won(c["ltc"])),
         _calc_row("고용보험(0.9%·실업급여)", '<span data-out="employ">%s</span>' % _won(c["employ"])),
         _calc_row("4대보험 합계(근로자 부담)", '<span data-out="insurance">%s</span>' % _won(c["insurance"])),
         _calc_row("소득세(간이세액표 %d명)" % c["family"], '<span data-out="tax">%s</span>' % _won(c["tax"])),
         _calc_row("지방소득세(소득세의 10%)", '<span data-out="local">%s</span>' % _won(c["local"])),
         _calc_row("월 실수령 추정", '<span data-out="net">%s</span>' % _won(c["net"]), total=True)],
        "고용노동부 고시 제2026-60호(2026.8.5.)의 시간급 10,700원을 그대로 씁니다. 주 15시간 이상이면 주휴시간 = 주 소정근로 ÷ 40 × 8이고, 월 환산시간은 (주 소정근로 + 주휴) × 365 ÷ 7 ÷ 12를 반올림(.5는 올림)합니다 — 주 15·20·30·40시간이 78·104·156·209시간이고, 209시간은 고시의 월 환산액 2,236,300원과 같습니다. "
        "주휴수당 포함분은 월 환산시간에서 주휴를 뺀 시간(주 소정근로 × 365 ÷ 7 ÷ 12 반올림)의 임금을 뺀 금액입니다. "
        "4대보험은 주 15시간 이상(월 소정근로 60시간 이상)이라 모두 적용된다고 보고, 국민연금 5.0%(기준소득월액 천 원 미만 절사·하한 41만·상한 659만, 국민연금법 부칙 법률 제20903호), 건강보험 3.595%(2027년 7.19% 동결의 절반), 장기요양 건강보험료의 13.90%, 고용보험 0.9%(시행령 개정 전 기준)로 계산합니다. "
        "소득세는 소득세법 시행령 별표 2 근로소득 간이세액표(2026.2.27. 개정, 공제대상가족 1·2·3명)에서 비과세 없는 월급여 구간을 찾고, 8세 이상 20세 이하 자녀 세액공제는 반영하지 않았습니다. "
        "보험료와 지방소득세는 10원 미만을 절사합니다(국고금관리법 제47조). 그래서 보험료를 원 단위로 절사해 약 1,983,200원으로 소개한 쇼츠 EP.88과는 40시간·1명 기준 15원(1,983,220원) 차이가 납니다. "
        "비과세 수당·상여·연말정산·80%·120% 선택을 반영하지 않은 추정치이며, 15~40시간 밖의 값은 계산하지 않습니다.")


def _eitc_amount(family, income, year):
    """근로장려금 법정 산식(조세특례제한법 제100조의5 제1항) — 재산 감액 전.
    family: 0 단독·1 홑벌이·2 맞벌이 / year: 2026(현행) 또는 2027(개정, 법률 제22152호).
    반환: (금액, 구간 이름). 실제 지급액은 시행령 별표 11 산정표(10만 원 구간)로 정해진다."""
    if year == 2027:
        limits = (26000000, 37000000, 52000000)
        caps = (1800000, 3100000, 3600000)
        flat = ((4000000, 9000000), (7000000, 14000000), (8000000, 18000000))
    else:
        limits = (22000000, 32000000, 44000000)
        caps = (1650000, 2850000, 3300000)
        flat = ((4000000, 9000000), (7000000, 14000000), (8000000, 17000000))
    limit, cap = limits[family], caps[family]
    lo, hi = flat[family]
    if income >= limit:
        return 0, "대상 아님"
    if income < lo:
        return _round_div(income * cap, lo), "점증"
    if income < hi:
        return cap, "최대"
    return _round_div(cap * (limit - income), limit - hi), "점감"


def _eitc_2027_calc(family, income, prop):
    """가구 유형·연간 총급여액 등·재산 구분 → 2026년 소득분·2027년 소득분 예상액.
    prop: 0 재산 1억 7천만 원 미만 / 1 1억 7천만~2억 4천만 원(50% 감액) / 2 2억 4천만 원 이상(대상 아님)."""
    family = int(family)
    prop = int(prop)
    income = max(int(income), 0)
    out = {"family": family, "income": income, "prop": prop}
    for year in (2026, 2027):
        amt, stage = _eitc_amount(family, income, year)
        if prop == 2:
            final, flag = 0, "대상 아님(재산 2.4억 이상)"
        elif amt == 0:
            final, flag = 0, "대상 아님(소득기준 초과)"
        elif prop == 1:
            final, flag = _round_div(amt, 2), "재산 50% 감액"
        else:
            final, flag = amt, stage
        out["limit%d" % year] = (22000000, 32000000, 44000000)[family] if year == 2026 else (26000000, 37000000, 52000000)[family]
        out["before%d" % year] = amt
        out["est%d" % year] = final
        out["flag%d" % year] = flag
    out["diff"] = out["est2027"] - out["est2026"]
    return out


def calc_eitc_2027():
    """2027년 근로장려금 — 기본값 단독가구·총급여 2,400만 원·재산 1.7억 원 미만."""
    c = _eitc_2027_calc(0, 24000000, 0)
    diff = c["diff"]
    return _calc_shell(
        "eitc-2027",
        "가구 유형과 연간 총급여액 등, 재산 규모를 넣으면 2026년 소득분(2027년 5월 신청)과 2027년 소득분(2027년 9월 반기 신청부터)의 근로장려금 예상액이 나옵니다.",
        [_calc_field("가구 유형", "family", "0", options=[
             ("0", "단독가구"), ("1", "홑벌이 가구"), ("2", "맞벌이 가구")]),
         _calc_field("연간 총급여액 등", "income", 24000000, "원", "1000000"),
         _calc_field("재산 합계(6월 1일 기준)", "prop", "0", options=[
             ("0", "1억 7천만 원 미만"),
             ("1", "1억 7천만 원 이상 ~ 2억 4천만 원 미만 (50% 감액)"),
             ("2", "2억 4천만 원 이상 (대상 아님)")])],
        [_calc_row("2026년 소득분 소득기준(2027년 5월 신청)",
                   '<span data-out="limit2026">%s만 원 미만</span>' % _num(c["limit2026"] / 10000.0)),
         _calc_row("2026년 소득분 산정액(재산 감액 전)", '<span data-out="before2026">%s</span>' % _won(c["before2026"])),
         _calc_row("2026년 소득분 지급 예상",
                   '<span data-out="est2026">%s</span> <span class="calc-flag" data-out="flag2026">%s</span>'
                   % (_won(c["est2026"]), esc(c["flag2026"]))),
         _calc_row("2027년 소득분 소득기준(2027년 9월 반기부터)",
                   '<span data-out="limit2027">%s만 원 미만</span>' % _num(c["limit2027"] / 10000.0)),
         _calc_row("2027년 소득분 산정액(재산 감액 전)", '<span data-out="before2027">%s</span>' % _won(c["before2027"])),
         _calc_row("2027년 소득분 지급 예상",
                   '<span data-out="est2027">%s</span> <span class="calc-flag" data-out="flag2027">%s</span>'
                   % (_won(c["est2027"]), esc(c["flag2027"])), total=True),
         _calc_row("2027년 소득분 증가액",
                   '<span data-out="diff">%s%s</span>' % ("+" if diff >= 0 else "-", _won(abs(diff))))],
        "조세특례제한법 제100조의5 제1항의 법정 산식(총급여액 등의 구간별 점증·평탄·점감)으로 계산한 예상액입니다. "
        "2026년 소득분은 단독 2,200만·홑벌이 3,200만·맞벌이 4,400만 원 미만에 최대 165만·285만·330만 원, "
        "2027년 소득분은 단독 2,600만·홑벌이 3,700만·맞벌이 5,200만 원 미만에 최대 180만·310만·360만 원(2026.12.22. 공포 법률 제22152호, 2027.1.1. 시행)입니다. "
        "실제 지급액은 대통령령으로 정하는 근로장려금 산정표(시행령 별표 11, 총급여액 등 10만 원 구간)로 정해져 이 계산과 수천 원 차이가 날 수 있고, 2027년 소득분 산정표는 시행령 개정으로 확정됩니다. "
        "신청자격의 총소득(이자·배당·연금·기타소득 포함)이 아니라 지급액 계산에 쓰는 총급여액 등(근로·사업·종교인소득)이며, 재산 1억 7천만 원 이상은 산정액의 50%만 지급합니다. "
        "반기 신청의 35% 선지급, 기한 후 신청 5% 감액, 자녀장려금, 체납 충당은 반영하지 않았습니다.")


def _four_ins_calc(hours, period):
    """수습·알바 4대보험 가입 판정 — 1개월 소정근로시간(hours)·근무 기간(0: 1개월 미만, 1: 1개월~3개월 미만, 2: 3개월 이상).

    국민연금(시행령 제2조 제4호)·건강보험(시행령 제9조 제1호): 1개월 이상 + 월 60시간 이상.
    고용보험(시행령 제3조): 월 60시간 이상이면 가입, 60시간 미만이면 3개월 이상 계속 근로 시 가입.
    산재보험(법 제6조): 1일·1시간만 일해도 가입.
    """
    import math
    full = hours >= 60
    one_month = period >= 1
    three_months = period >= 2
    if full:
        pension = "가입 대상" if one_month else "제외(1개월 미만)"
        health = "가입 대상" if one_month else "제외(1개월 미만)"
        employ = "가입 대상"
    else:
        pension = "제외(월 60시간 미만)"
        health = "제외(월 60시간 미만)"
        employ = "가입 대상(3개월 이상)" if three_months else "제외(월 60시간 미만)"
    industrial = "가입 대상(1일·1시간부터)"
    n = sum(1 for x in (pension, health, employ) if x.startswith("가입"))
    if n == 3:
        summary = "3대 보험 모두 가입 대상"
    elif n == 1 and full:
        summary = "고용보험만 가입(1개월 미만)"
    elif n == 1:
        summary = "고용보험만 가입(3개월 이상)"
    else:
        summary = "3대 보험 제외·산재만"
    w = math.floor(hours / 4.345 * 10 + 0.5) / 10.0
    w_txt = "{:,}".format(int(w)) if abs(w - int(w)) < 0.05 else "{:,.1f}".format(w)
    return {"weekly": "주 약 %s시간" % w_txt, "pension": pension, "health": health,
            "employ": employ, "industrial": industrial, "summary": summary}


def calc_four_insurance():
    """수습·알바 4대보험 가입 판정 — 기본값 1개월 60시간·1개월 이상."""
    c = _four_ins_calc(60, 1)
    return _calc_shell(
        "four-insurance",
        "1개월 소정근로시간과 근무 기간을 넣으면 국민연금·건강보험·고용보험·산재보험 가입 대상 여부가 나옵니다.",
        [_calc_field("1개월 소정근로시간", "hours", 60, "시간", "5"),
         _calc_field("근무 기간", "period", "1", options=[
             ("0", "1개월 미만"), ("1", "1개월 이상 ~ 3개월 미만"), ("2", "3개월 이상")])],
        [_calc_row("1주 소정근로시간 환산", '<span data-out="weekly">%s</span>' % esc(c["weekly"])),
         _calc_row("국민연금", '<span data-out="pension">%s</span>' % esc(c["pension"])),
         _calc_row("건강보험", '<span data-out="health">%s</span>' % esc(c["health"])),
         _calc_row("고용보험", '<span data-out="employ">%s</span>' % esc(c["employ"])),
         _calc_row("산재보험", '<span data-out="industrial">%s</span>' % esc(c["industrial"])),
         _calc_row("판정", '<span data-out="summary">%s</span>' % esc(c["summary"]), total=True)],
        "국민연금법 시행령 제2조 제4호·국민건강보험법 시행령 제9조 제1호·고용보험법 시행령 제3조·산업재해보상보험법 제6조 기준입니다. "
        "국민연금·건강보험은 1개월 이상 근무하면서 1개월 소정근로시간이 60시간 이상이어야 가입되고, "
        "고용보험은 60시간 이상이면 가입, 60시간 미만이면 해당 사업에서 3개월 이상 계속 근로할 때 가입됩니다. "
        "산재보험은 1일·1시간만 일해도 적용되고 보험료는 사업주가 전액 부담합니다. "
        "수습기간 3개월 이내여도 4대보험 가입 기준은 같고(최저임금만 요건 충족 시 90% 감액), "
        "1개월 미만 근로·일용근로자·65세 이후 고용·시행령 적용 제외 사업 등은 예외가 있으니 공단에 확인하세요. "
        "1주 소정근로시간은 1개월을 4.345주로 나눈 참고값이고, 판정에서 '3대 보험'은 국민연금·건강보험·고용보험을 말합니다.")


def _kakao_photo_calc(count, size, plan):
    """카톡 사진 묶어보내기·용량 — 사진 수(count)·1장 평균 용량(size MB)·1회 한도(plan: 300 또는 1024MB).

    카카오 고객센터: 사진·동영상 합쳐 1회 최대 120개 선택, 사진은 30장씩 묶어 전송,
    20MB 이상 이미지는 파일 말풍선으로 따로 전송, 사진 1회 최대 300MB(톡클라우드 구독 시 최대 1GB).
    """
    import math
    if count < 1 or size <= 0:
        return None
    count = min(int(round(count)), 9999)
    size = min(float(size), 500.0)
    plan = 1024 if plan >= 1024 else 300
    total = count * size
    select_rounds = int(math.ceil(count / 120.0 - 1e-9))
    volume_rounds = int(math.ceil(total / plan - 1e-9)) if total > 0 else 1
    sends = max(select_rounds, volume_rounds)
    allowed = "1회 선택 가능(120개 이내)" if count <= 120 else "%d회 나눠 선택(120개 한도)" % select_rounds
    if size >= 20:
        bundles = "개별 파일 %d개(20MB 이상)" % count
    else:
        bundles = "%d묶음(30장씩)" % int(math.ceil(count / 30.0 - 1e-9))
    limit = "300MB" if plan == 300 else "1,024MB(톡클라우드 1GB)"
    summary = "1회 전송 가능" if sends == 1 else "%d회 나눠 전송" % sends
    r = math.floor(total * 10 + 0.5) / 10.0
    total_txt = "{:,}".format(int(r)) if abs(r - int(r)) < 0.05 else "{:,.1f}".format(r)
    return {"total": total_txt + "MB", "allowed": allowed, "bundles": bundles,
            "limit": limit, "summary": summary}


def calc_kakao_photo_send():
    """카톡 사진 묶어보내기·용량 — 기본 60장·5MB·300MB(총 300MB, 30장씩 2묶음, 1회 전송)."""
    c = _kakao_photo_calc(60, 5.0, 300)
    return _calc_shell(
        "kakao-photo-send",
        "사진 장수와 1장 평균 용량을 넣으면 120개 선택 한도·30장 묶음·20MB 파일 전환·300MB 전송 횟수가 나옵니다.",
        [_calc_field("사진 수", "count", 60, "장", "1"),
         _calc_field("사진 1장 평균 용량", "size", 5, "MB", "0.5"),
         _calc_field("1회 전송 용량 기준", "plan", "300", options=[
             ("300", "300MB(기본)"), ("1024", "1GB(톡클라우드)")])],
        [_calc_row("총 용량", '<span data-out="total">%s</span>' % esc(c["total"])),
         _calc_row("120개 한도(1회 선택)", '<span data-out="allowed">%s</span>' % esc(c["allowed"])),
         _calc_row("사진 묶음 방식", '<span data-out="bundles">%s</span>' % esc(c["bundles"])),
         _calc_row("1회 최대 전송량", '<span data-out="limit">%s</span>' % esc(c["limit"])),
         _calc_row("필요 전송 횟수", '<span data-out="summary">%s</span>' % esc(c["summary"]), total=True)],
        "카카오 고객센터 「사진은 최대 몇장 보낼 수 있나요?」·「첨부/ 전송할 수 있는 멀티미디어는 무엇인가요?」 기준입니다. "
        "사진·동영상 합쳐 1회 최대 120개를 고를 수 있고, 사진은 안정적인 전송을 위해 30장씩 묶어 보내며, "
        "20MB 이상 이미지는 묶음에 포함되지 않고 파일 말풍선으로 따로 전송됩니다. "
        "사진 1회 최대 전송량은 300MB이고 카카오톡 26.7.0 이상에서 톡클라우드를 구독하면 최대 1GB(1,024MB로 계산)입니다. "
        "사진 1장 평균 용량으로 추정한 값이라 사진마다 용량이 다르면 실제 묶음 수·전송 횟수와 달라질 수 있습니다.")


def _freelancer_withholding_calc(amount, kind):
    """프리랜서 인적용역 원천징수 — 지급액(amount 원)·업종 구분(kind: 2=일반 인적용역 2%, 3=3% 유지 업종).

    소득세법 제129조 제1항 제3호(법률 제22151호, 2026.12.22. 공포, 2027.1.1. 시행):
    원천징수대상 사업소득 2%. 다만 의료보건 용역, 보험모집인, 방문판매·후원방문판매,
    음료품 계약배달 판매 용역은 3%, 외국인 직업운동가는 20%를 유지한다.
    부칙 제16조: 시행 이후 원천징수의무자가 소득을 지급하는 경우부터 적용(지급일 기준).
    지방세법 제103조의13 제1항: 원천징수 소득세의 100분의 10을 개인지방소득세로 특별징수.
    """
    if amount <= 0:
        return None
    amount = min(int(round(amount)), 100000000)
    rate_pct = 3 if kind == 3 else 2
    tax = _r(amount * rate_pct / 100.0)
    local = _r(tax * 10 / 100.0)
    total = tax + local
    net = amount - total
    old_tax = _r(amount * 3 / 100.0)
    old_local = _r(old_tax * 10 / 100.0)
    saved = old_tax + old_local - total
    rate_label = ("2.2% (소득세 2% + 지방소득세 0.2%)" if rate_pct == 2
                  else "3.3% (3% 유지 업종)")
    saved_label = ("+%s" % _won(saved)) if saved > 0 else "0원"
    return {"rate": rate_label, "tax": _won(tax), "local": _won(local),
            "total": _won(total), "net": _won(net), "saved": saved_label}


def calc_freelancer_withholding():
    """프리랜서 원천징수 3.3% → 2.2% — 기본 300만 원·일반 인적용역(2.2%)."""
    c = _freelancer_withholding_calc(3000000, 2)
    return _calc_shell(
        "freelancer-withholding",
        "지급액과 업종 구분을 넣으면 2027년 원천징수세액(소득세·지방소득세)과 실수령액, 2026년 대비 덜 떼는 금액이 나옵니다.",
        [_calc_field("지급액(세전)", "amount", 3000000, "원", "10000"),
         _calc_field("업종 구분", "kind", "2", options=[
             ("2", "일반 인적용역(디자인·강의·번역)"),
             ("3", "3% 유지(의료보건·보험모집 등)")])],
        [_calc_row("2027년 원천징수세율", '<span data-out="rate">%s</span>' % esc(c["rate"])),
         _calc_row("소득세", '<span data-out="tax">%s</span>' % esc(c["tax"])),
         _calc_row("지방소득세(소득세의 10%)", '<span data-out="local">%s</span>' % esc(c["local"])),
         _calc_row("원천징수 합계", '<span data-out="total">%s</span>' % esc(c["total"])),
         _calc_row("실수령액", '<span data-out="net">%s</span>' % esc(c["net"])),
         _calc_row("2026년(3.3%) 대비 덜 떼는 돈", '<span data-out="saved">%s</span>' % esc(c["saved"]), total=True)],
        "소득세법 제129조 제1항 제3호(법률 제22151호, 2026.12.22. 공포, 2027.1.1. 시행)와 부칙 제16조(시행 이후 지급분부터 적용), "
        "지방세법 제103조의13 제1항(원천징수 소득세의 10%를 개인지방소득세로 특별징수) 기준입니다. "
        "소득세는 지급액 × 세율, 지방소득세는 소득세 × 10%를 각각 원 단위 반올림(0.5는 올림)합니다. "
        "실제 원천세 신고에서는 10원 단위 절사나 신고 실무에 따라 1~10원 차이가 날 수 있고, "
        "원천징수는 미리 내는 세금이라 최종 세금은 2028년 5월 종합소득세 신고에서 정산됩니다.")


def _durunuri_pension_calc(amount):
    """두루누리 연금보험료 지원 — 월 보수(amount 원) 기준 2027년 국민연금 보험료와 지원금·실부담.

    국민연금법 제100조의3(두루누리 사회보험료 지원), 국민연금법 부칙(법률 제20903호) 제4조
    연도별 요율(2026년 9.5%·2027년 10%, 사업장가입자 기여금·사용자부담금 각 5%).
    국민연금공단 「2027년 두루누리 지원제도 변경 안내」(2026.12.22.):
      - 사업장 요건: 근로자 10명 미만
      - 근로자 요건: 월 기준소득월액 270만 원 미만, 지원신청일 직전 1년간 사업장 가입이력 없음
      - 지원율: 2026년 80%(월 최대 174,800원, 각 87,400원) → 2027년 60%(월 최대 138,000원, 각 69,000원)
    지원금은 연금보험료의 60%와 '한쪽(근로자 기여금 또는 사용자 부담금) 월 69,000원' 중 작은 금액이다.
    """
    if amount <= 0:
        return None
    amount = min(int(round(amount)), 10000000)
    eligible = amount < 2700000
    side = _r(amount * 5 / 100.0)
    total = side * 2
    if eligible:
        each = min(_r(amount * 5 / 100.0 * 60 / 100.0), 69000)
    else:
        each = 0
    support = each * 2
    worker = side - each
    old_side = _r(amount * 4.75 / 100.0)
    old_each = min(_r(amount * 4.75 / 100.0 * 80 / 100.0), 87400) if eligible else 0
    old_worker = old_side - old_each
    diff = worker - old_worker
    return {
        "eligible": "지원 대상(월 보수 270만 원 미만)" if eligible else "보수 기준 초과(270만 원 이상, 지원 대상 아님)",
        "total": _won(total), "side": _won(side), "support": _won(support),
        "worker": _won(worker), "old_worker": _won(old_worker),
        "diff": ("+%s" % _won(diff)) if diff > 0 else "0원",
    }


def calc_durunuri_pension():
    """두루누리 연금보험료 지원 — 기본 월 보수 200만 원."""
    c = _durunuri_pension_calc(2000000)
    return _calc_shell(
        "durunuri-pension",
        "월 보수를 넣으면 2027년 국민연금 보험료(10%)와 두루누리 지원금(60%), 근로자 실부담, 2026년과의 차이가 나옵니다.",
        [_calc_field("월 보수(기준소득월액)", "amount", 2000000, "원", "10000")],
        [_calc_row("지원 대상 여부", '<span data-out="eligible">%s</span>' % esc(c["eligible"])),
         _calc_row("2027년 국민연금 보험료(10%)", '<span data-out="total">%s</span>' % esc(c["total"])),
         _calc_row("노사 각 부담(5%)", '<span data-out="side">%s</span>' % esc(c["side"])),
         _calc_row("두루누리 지원(60%, 월 최대 138,000원)", '<span data-out="support">%s</span>' % esc(c["support"])),
         _calc_row("근로자 실부담(2027년)", '<span data-out="worker">%s</span>' % esc(c["worker"])),
         _calc_row("2026년 근로자 실부담(80% 지원)", '<span data-out="old_worker">%s</span>' % esc(c["old_worker"])),
         _calc_row("2027년에 더 내는 돈(근로자)", '<span data-out="diff">%s</span>' % esc(c["diff"]), total=True)],
        "국민연금법 제100조의3과 국민연금공단 「2027년 두루누리 지원제도 변경 안내」(2026.12.22.) 기준입니다. "
        "2027년 보험료율 10%(근로자 기여금·사용자 부담금 각 5%)에 지원율 60%를 적용하되 한쪽(근로자 몫 또는 사업주 몫) "
        "월 69,000원을 상한으로 둡니다. 보수 기준은 월 기준소득월액 270만 원 미만이고, 근로자 10명 미만 사업장, "
        "지원신청일 직전 1년간 사업장 가입이력이 없는 신규가입자, 재산세 과세표준 6억 원·종합소득 4,300만 원 미만 요건도 함께 충족해야 합니다. "
        "기준소득월액 상·하한(2027년 6월분까지 41만~659만 원)과 고용보험료 지원은 반영하지 않았습니다.")


CALC_WIDGETS = {
    "annual-leave": calc_annual_leave,
    "selective-25": calc_selective_25,
    "weekly-holiday": calc_weekly_holiday,
    "severance-pay": calc_severance_pay,
    "car-tax-2nd": calc_car_tax_2nd,
    "basic-pension": calc_basic_pension,
    "severance-average": calc_severance_average,
    "health-insurance-2027": calc_health_insurance_2027,
    "rent-tax-credit": calc_rent_tax_credit,
    "national-pension-2027": calc_national_pension_2027,
    "marriage-tax-credit": calc_marriage_tax_credit,
    "jeonse-guarantee-ratio": calc_jeonse_guarantee_ratio,
    "fuel-tax-cut": calc_fuel_tax_cut,
    "card-income-deduction": calc_card_income_deduction,
    "net-pay-2027": calc_net_pay_2027,
    "electric-mat-bill": calc_electric_mat_bill,
    "gym-refund": calc_gym_refund,
    "pension-tax-credit": calc_pension_tax_credit,
    "unemployment-2027": calc_unemployment_2027,
    "car-tax-prepay": calc_car_tax_prepay,
    "min-wage-2027": calc_min_wage_2027,
    "eitc-2027": calc_eitc_2027,
    "four-insurance": calc_four_insurance,
    "kakao-photo-send": calc_kakao_photo_send,
    "freelancer-withholding": calc_freelancer_withholding,
    "durunuri-pension": calc_durunuri_pension,
}


def calc_widget(wid):
    if wid not in CALC_WIDGETS:
        raise SystemExit("unknown calc widget: %s" % wid)
    return CALC_WIDGETS[wid]()


# ------------------------------------------------------------------ content
def load_posts():
    posts = []
    if not os.path.isdir(CONTENT):
        return posts
    for name in sorted(os.listdir(CONTENT)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(CONTENT, name), encoding="utf-8") as f:
            raw = f.read()
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
        if not m:
            raise SystemExit("front matter missing: " + name)
        if yaml is None:
            raise SystemExit("PyYAML required")
        meta = yaml.safe_load(m.group(1))
        meta["_file"] = name
        meta.setdefault("date", PUBLISHED)
        meta.setdefault("updated", meta["date"])
        meta.setdefault("tags", [])
        meta.setdefault("faq", [])
        meta.setdefault("sources", [])
        meta.setdefault("recommend", [])
        meta.setdefault("shorts", [])
        meta.setdefault("featured", False)
        meta.setdefault("order", 0)
        meta["_body"] = m.group(2)
        posts.append(meta)
    posts.sort(key=lambda p: (p["date"], p.get("order", 0)), reverse=True)
    return posts


# ------------------------------------------------------------------ blocks
def logo_svg():
    """기준이음 심볼 — 그라데이션 타일 + 기준서(문서) 라인 + 연결 아크·체크."""
    return ('<svg class="mark" viewBox="0 0 40 40" width="34" height="34" role="img" aria-label="기준이음 로고">'
            '<defs>'
            '<linearGradient id="gnG" x1="2" y1="1" x2="38" y2="39" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#0f766e"/><stop offset=".52" stop-color="#3b4b9e"/>'
            '<stop offset="1" stop-color="#2dd4bf"/></linearGradient>'
            '<linearGradient id="gnPage" x1="9.2" y1="7.6" x2="25.4" y2="27.8" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#e4fbf6"/></linearGradient>'
            '</defs>'
            '<rect width="40" height="40" rx="11" fill="url(#gnG)"/>'
            '<rect x="9.2" y="7.6" width="16.2" height="20.2" rx="2.6" fill="url(#gnPage)"/>'
            '<path d="M12.4 12.4h9.4M12.4 16.8h7M12.4 21.2h8.6" stroke="#0f766e" stroke-width="1.9" '
            'stroke-linecap="round" opacity=".92"/>'
            '<path d="M12.4 25.2h4.8" stroke="#3b4b9e" stroke-width="1.9" stroke-linecap="round" opacity=".55"/>'
            '<path d="M16.6 31.4c6.3 2.2 12.6-1.6 13.9-7.9" fill="none" stroke="#ffffff" stroke-width="2.1" '
            'stroke-linecap="round" opacity=".88"/>'
            '<path d="M25.9 27.4l2.2 2.2 4.1-4.5" fill="none" stroke="#ffffff" stroke-width="2.5" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
            "</svg>")


def header(rel="", active=""):
    links = ""
    for c in CATEGORIES:
        cls = "cat-link is-active" if active == c["slug"] else "cat-link"
        links += '<a class="%s" href="%scategory/%s.html">%s</a>' % (cls, rel, c["slug"], c["name"])
    home_cls = "cat-link is-active" if active == "home" else "cat-link"
    about_cls = "cat-link is-active" if active == "about" else "cat-link"
    return """<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="%(rel)sindex.html" aria-label="%(site)s 홈">
      %(logo)s
      <span class="brand-text"><span class="brand-name">%(wm)s</span><span class="brand-sub">공식 원문으로 확인</span></span>
    </a>
    <div class="header-tools">
      <a class="tool-btn" href="%(rel)ssearch.html" aria-label="글 검색" title="글 검색">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.4"></circle><path d="m16 16 4.2 4.2"></path></svg>
      </a>
      <button class="tool-btn" id="themeBtn" type="button" aria-label="다크 모드 전환" aria-pressed="false"></button>
    </div>
  </div>
  <nav class="cat-nav" aria-label="카테고리">
    <div class="wrap cat-nav-inner">
      <a class="%(home)s" href="%(rel)sindex.html">홈</a>
      %(links)s
      <a class="%(about)s" href="%(rel)sabout.html">소개</a>
    </div>
  </nav>
</header>""" % {"rel": rel, "site": SITE, "wm": wordmark(), "logo": logo_svg(), "links": links,
               "home": home_cls, "about": about_cls}


def footer(rel=""):
    cats = "".join('<li><a href="%scategory/%s.html">%s</a></li>' % (rel, c["slug"], c["name"]) for c in CATEGORIES)
    return """<footer class="site-footer">
  <div class="wrap footer-grid">
    <div class="footer-brand">
      <a class="brand brand-sm" href="%(rel)sindex.html">%(logo)s<span class="brand-name">%(wm)s</span></a>
      <p class="footer-desc">%(tagline)s</p>
      <p class="footer-fine">모든 글은 정부·공공기관 공식 원문을 확인해 작성하고, 글마다 기준일과 출처를 표시합니다.</p>
    </div>
    <div>
      <h2 class="footer-h">카테고리</h2>
      <ul class="footer-list">%(cats)s</ul>
    </div>
    <div>
      <h2 class="footer-h">사이트</h2>
      <ul class="footer-list">
        <li><a href="%(rel)sabout.html">사이트 소개</a></li>
        <li><a href="%(rel)seditorial.html">편집·검증 원칙</a></li>
        <li><a href="%(rel)scontact.html">문의·오류 신고</a></li>
        <li><a href="%(rel)sprivacy.html">개인정보처리방침</a></li>
        <li><a href="%(rel)sterms.html">이용약관</a></li>
      </ul>
    </div>
    <div>
      <h2 class="footer-h">함께 쓰는 사이트</h2>
      <ul class="footer-list">
        <li><a href="%(cbt)s" target="_blank" rel="noopener">%(cbtname)s — 공인중개사·주택관리사·감정평가사 기출 CBT 1,480문항</a></li>
        <li><a href="%(games)s" target="_blank" rel="noopener">%(gamesname)s — 잠깐 쉬어 가는 미니게임 20종</a></li>
        <li><a href="%(yt)s" target="_blank" rel="noopener">유튜브 ‘%(ytname)s’ 쇼츠</a></li>
        <li><a href="%(rel)srss.xml">RSS 구독</a></li>
      </ul>
    </div>
  </div>
  <div class="wrap footer-bottom">
    <p>© 2026 %(site)s. 정보 제공을 목적으로 하며 법률·세무 자문이 아닙니다.</p>
    <p>수익 구조: Google AdSense · 카카오 애드핏 · 쿠팡 파트너스(제휴). 자세한 내용은 <a href="%(rel)sterms.html#ads">이용약관</a>에 있습니다.</p>
  </div>
</footer>
<script src="%(rel)sassets/js/site.js?v=%(v1)s" defer></script>
<script src="%(rel)sassets/js/ads.js?v=%(v2)s" defer></script>""" % {
        "rel": rel, "site": SITE, "wm": wordmark(), "logo": logo_svg(), "tagline": TAGLINE, "cats": cats,
        "cbt": CBT_URL, "cbtname": CBT_NAME, "games": GAMES_URL, "gamesname": GAMES_NAME,
        "yt": YOUTUBE_URL, "ytname": YOUTUBE_NAME,
        "v1": asset_ver("assets/js/site.js"), "v2": asset_ver("assets/js/ads.js")}


def shell(rel, title, desc, body, active="", canonical="", jsonld=None, extra_head="", og_type="website", noindex=False, keywords=None):
    canonical = canonical or (BASE_URL.rstrip("/") + "/" + (rel and "" or "index.html"))
    ld = ""
    if jsonld:
        blocks = jsonld if isinstance(jsonld, list) else [jsonld]
        ld = "\n".join('<script type="application/ld+json">%s</script>'
                       % json.dumps(b, ensure_ascii=False) for b in blocks)
    robots = '<meta name="robots" content="noindex,follow">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'
    return """<!DOCTYPE html>
<html lang="ko" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>try{var t=localStorage.getItem("gijun.theme.v1");if(!t){t=window.matchMedia&&window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";}document.documentElement.setAttribute("data-theme",t);}catch(e){}</script>
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="keywords" content="%(keywords)s">
%(robots)s
<link rel="canonical" href="%(canonical)s">
<meta property="og:type" content="%(ogtype)s">
<meta property="og:site_name" content="%(site)s">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="%(ogtitle)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(canonical)s">
<meta property="og:image" content="%(base)s/assets/img/og-cover.svg">
<meta name="theme-color" content="#0d2b45">
<meta name="google-adsense-account" content="%(adclient)s">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%(adclient)s" crossorigin="anonymous"></script>
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="%(rel)sassets/favicon.svg">
<link rel="alternate" type="application/rss+xml" title="%(site)s RSS" href="%(rel)srss.xml">
<link rel="stylesheet" href="%(rel)sassets/css/style.css?v=%(cssv)s">
%(extra)s
%(gtag)s
%(ld)s
</head>
<body>
%(header)s
<main id="main">
%(body)s
</main>
%(footer)s
</body>
</html>""" % {
        "title": esc(title), "ogtitle": esc(re.sub(r"\s*\|\s*" + SITE + r"$", "", title)),
        "desc": esc(desc), "robots": robots, "canonical": esc(canonical),
        "ogtype": og_type, "site": SITE, "base": BASE_URL.rstrip("/"), "rel": rel,
        "cssv": asset_ver("assets/css/style.css"), "extra": extra_head, "ld": ld,
        "gtag": GTAG_HEAD, "keywords": esc(keywords or KEYWORDS),
        "adclient": ADSENSE_CLIENT,
        "header": header(rel, active), "body": body, "footer": footer(rel)}


def ad_slot(slot, size="auto", rel=""):
    """광고 슬롯: 높이를 미리 예약해 CLS를 막는다. 실제 채움은 assets/js/ads.js 가 한다."""
    heights = {"top": "100", "list": "100", "inArticle": "280", "bottom": "280", "articleEnd": "280", "sidebar": "600"}
    h = heights.get(slot, "100")
    return ('<aside class="ad-wrap" aria-label="광고 영역">'
            '<span class="ad-label">광고</span>'
            '<div class="ad-slot" data-slot="%s" data-size="%s" style="--ad-h:%spx">'
            '<span class="ad-fallback">광고 영역입니다</span></div></aside>' % (slot, size, h))


COUPANG_DISCLOSURE = ("이 포스팅은 쿠팡 파트너스 활동의 일환으로, "
                      "이에 따른 일정액의 수수료를 제공받습니다.")


def coupang_banner(rel="", title="쿠팡 파트너스 추천 상품", disclosure=True):
    """쿠팡 파트너스 다이나믹 배너(캐러셀, id 1066289). 140px 높이를 예약해 CLS가 없다.

    실제 iframe 주입은 assets/js/ads.js 의 [data-coupang-widget] 처리부가 한다."""
    disc = ('<p class="affiliate"><span class="affiliate-tag">광고</span>%s</p>' % COUPANG_DISCLOSURE) if disclosure else ""
    return ('<section class="coupang-widget" aria-labelledby="cw-h">'
            '<div class="cw-head"><h2 id="cw-h">%s</h2><span class="cw-note">쿠팡 파트너스 · 광고</span></div>'
            '%s'
            '<div class="cw-frame" data-coupang-widget data-height="140"></div>'
            '</section>' % (esc(title), disc))


def breadcrumbs(items, rel=""):
    lis = []
    for i, (label, href) in enumerate(items):
        last = i == len(items) - 1
        if last:
            lis.append('<li aria-current="page">%s</li>' % esc(label))
        else:
            lis.append('<li><a href="%s%s">%s</a></li>' % (rel, href, esc(label)))
    return '<nav class="breadcrumb" aria-label="현재 위치"><ol>%s</ol></nav>' % "".join(lis)


def crumbs_jsonld(items, canonical):
    elements = []
    for i, (label, href) in enumerate(items):
        url = canonical if i == len(items) - 1 else abs_url(href)
        elements.append({"@type": "ListItem", "position": i + 1, "name": label, "item": url})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elements}


def post_url(p):
    return "posts/%s.html" % p["slug"]


def abs_url(path=""):
    """절대 URL. 한글 슬러그는 퍼센트 인코딩해 sitemap·canonical 표기를 통일한다."""
    base = BASE_URL.rstrip("/")
    if not path:
        return base + "/"
    return base + "/" + quote(path, safe="/")


def site_prefix():
    """사이트가 놓이는 URL 경로 접두어(예: /blog/)."""
    p = urlsplit(BASE_URL).path or "/"
    if not p.endswith("/"):
        p += "/"
    return p


def cat_url(slug):
    return "category/%s.html" % slug


# ------------------------------------------------------------------ pages
def post_card(p, rel, featured=False):
    cat = CAT_BY_SLUG[p["category"]]
    cls = "card card-featured" if featured else "card"
    meta = reading_time(markdown(p["_body"])[0])
    return ('<article class="%(cls)s">'
            '<a class="card-link" href="%(rel)s%(url)s">'
            '<span class="tag tag-%(cat)s">%(catname)s</span>'
            '<h3 class="card-title">%(title)s</h3>'
            '<p class="card-desc">%(desc)s</p>'
            '<span class="card-meta">%(date)s · %(read)d분</span>'
            "</a></article>") % {
        "cls": cls, "rel": rel, "url": post_url(p), "cat": p["category"], "catname": cat["name"],
        "title": esc(p["title"]), "desc": esc(p["description"]), "date": kdate_short(p["date"]),
        "read": meta}


def shorts_section(p):
    """글별 쇼츠 연결 카드.

    front matter의 `shorts:`(ep·title·url·note)가 있으면 해당 쇼츠를 제목과 직접 링크
    (https://youtube.com/shorts/{id})로 보여 주고, 없으면 채널 안내 카드만 둔다.
    """
    items = p.get("shorts") or []
    if not items:
        return ("<section class=\"cross-card shorts-cta\">\n"
                "  <p class=\"cross-kicker\">유튜브 · %s 쇼츠</p>\n"
                "  <h2>이 주제를 짧게 보고 싶다면</h2>\n"
                "  <p>%s 채널에서 생활 정보를 1분 쇼츠로 올립니다. 쇼츠로 먼저 본 주제는 이 글처럼 표·계산 예시·공식 출처까지 붙여 다시 정리합니다.</p>\n"
                "  <a class=\"btn\" href=\"%s\" target=\"_blank\" rel=\"noopener\">%s 채널 열기</a>\n"
                "</section>" % (YOUTUBE_NAME, YOUTUBE_NAME, YOUTUBE_URL, YOUTUBE_NAME))
    lis = []
    for s in items:
        note = '<span class="sv-note">%s</span>' % esc(s["note"]) if s.get("note") else ""
        try:
            ep = int(s.get("ep") or 0)
        except (TypeError, ValueError):
            ep = 0
        badge = "EP.%02d" % ep if ep else "쇼츠"
        lis.append('<li><a class="sv-link" href="%s" target="_blank" rel="noopener">'
                   '<span class="sv-ep">%s</span>'
                   '<span class="sv-title">%s</span>%s'
                   '<span class="sv-go">유튜브에서 보기</span></a></li>'
                   % (esc(s.get("url", "")), badge, esc(s.get("title", "")), note))
    return ('<section class="cross-card shorts-cta shorts-videos" aria-labelledby="shorts-h">\n'
            '  <p class="cross-kicker">유튜브 · %s 쇼츠</p>\n'
            '  <h2 id="shorts-h">이 글을 쇼츠로 먼저 보기</h2>\n'
            '  <ul class="sv-list">%s</ul>\n'
            '  <p class="sv-channel">쇼츠에서 조건을 빠르게 보고, 이 글에서 표·계산 예시·공식 출처까지 확인하세요. '
            '<a href="%s" target="_blank" rel="noopener">%s 채널 열기</a></p>\n'
            '</section>' % (YOUTUBE_NAME, "".join(lis), YOUTUBE_URL, YOUTUBE_NAME))


def build_index(posts):
    featured = [p for p in posts if p.get("featured")] or posts[:3]
    featured = featured[:3]
    rest = [p for p in posts if p not in featured]
    cards = "".join(post_card(p, "", featured=True) for p in featured)
    rows = "".join(
        '<li class="post-row" data-cat="%s"><a href="%s">'
        '<span class="row-cat tag-%s">%s</span>'
        '<span class="row-main"><span class="row-title">%s</span><span class="row-desc">%s</span></span>'
        '<span class="row-date">%s</span></a></li>'
        % (p["category"], post_url(p), p["category"], CAT_BY_SLUG[p["category"]]["short"], esc(p["title"]),
           esc(p["description"]), kdate_short(p["date"])) for p in rest)

    filters = '<button type="button" class="filter is-active" data-filter="all" aria-pressed="true">전체</button>' + "".join(
        '<button type="button" class="filter" data-filter="%s" aria-pressed="false">%s</button>'
        % (c["slug"], c["short"]) for c in CATEGORIES)

    chips = "".join('<a class="chip" href="%s">%s <span>%d</span></a>'
                    % (cat_url(c["slug"]), c["name"], len([p for p in posts if p["category"] == c["slug"]]))
                    for c in CATEGORIES)

    by_slug = {p["slug"]: p for p in posts}
    short_items = []
    for t in SHORTS_TOPICS:
        if t.get("slug") and t["slug"] in by_slug:
            short_items.append('<li><a href="%s">%s</a><span>블로그 글</span></li>'
                               % (post_url(by_slug[t["slug"]]), esc(t["label"])))
        else:
            short_items.append('<li class="soon" title="%s"><span class="shorts-label">%s</span><span>곧 정리</span></li>'
                               % (esc(t.get("note", "")), esc(t["label"])))
    shorts_chips = "".join(short_items)

    body = """<section class="hero">
  <div class="wrap hero-inner">
    <p class="eyebrow">생활 제도 정보 · 공식 원문 대조</p>
    <h1 class="hero-title">돈이 걸린 제도는,<br class="br-m"> 원문으로 확인합니다</h1>
    <p class="hero-desc">%(desc)s</p>
    <form class="hero-search" action="search.html" method="get" role="search">
      <label class="sr-only" for="q0">검색어</label>
      <input id="q0" name="q" type="search" placeholder="양도소득세, 전세, 청약통장…" autocomplete="off">
      <button type="submit">검색</button>
    </form>
    <dl class="hero-stats">
      <div><dt>정리한 글</dt><dd>%(n)d편</dd></div>
      <div><dt>확인한 공식 출처</dt><dd>%(src)d곳</dd></div>
      <div><dt>최근 기준일</dt><dd>%(today)s</dd></div>
    </dl>
  </div>
</section>

<section class="wrap section">
  <div class="section-head">
    <h2>먼저 읽을 글</h2>
    <p>계약·신고 전에 실제로 확인해야 하는 것들</p>
  </div>
  <div class="card-grid">%(cards)s</div>
</section>

%(ad)s

<section class="wrap section">
  <div class="section-head">
    <h2>최신 글</h2>
    <a class="more" href="search.html">전체 글 보기</a>
  </div>
  <div class="filters" role="group" aria-label="카테고리 필터">%(filters)s</div>
  <ul class="post-list" id="postList">%(rows)s</ul>
  <p class="empty" id="filterEmpty" hidden>이 카테고리의 글을 준비 중입니다.</p>
</section>

<section class="wrap section">
  <div class="section-head"><h2>카테고리</h2></div>
  <div class="chips">%(chips)s</div>
</section>

<section class="wrap section">
  <div class="pillars">
    <div class="pillar"><h3>공식 원문만 1차 확인</h3><p>국세청, 국가법령정보센터, 금융위원회, 금융감독원, 한국산업인력공단, 예금보험공사, 국민연금공단의 안내와 조문을 직접 확인합니다. 블로그 글을 옮겨 쓰지 않습니다.</p></div>
    <div class="pillar"><h3>기준일을 함께 적습니다</h3><p>세율과 기한은 바뀝니다. 모든 글 아래에 자료별 확인일을 적어, 독자가 지금도 유효한지 스스로 판단할 수 있게 합니다.</p></div>
    <div class="pillar"><h3>계산과 체크리스트로</h3><p>조문만 나열하지 않고 표, 계산 예시, 신청 순서, 놓치기 쉬운 함정까지 함께 정리합니다.</p></div>
  </div>
</section>

<section class="wrap section cross">
  <div class="cross-grid">
    <div class="cross-card">
      <p class="cross-kicker">함께 쓰는 사이트 · %(cbtname)s</p>
      <h2>공인중개사 기출문제, 무료로 풀어보세요</h2>
      <p>제35·36·37회 1차 기출 240문항을 시험 모드·학습 모드·오답노트로 제공합니다. 부동산·민법 해설은 이 블로그의 부동산 글과 같은 기준으로 검증했습니다.</p>
      <a class="btn" href="%(cbt)s" target="_blank" rel="noopener">%(cbtname)s 열기</a>
    </div>
    <div class="cross-card">
      <p class="cross-kicker">유튜브 · %(ytname)s 쇼츠</p>
      <h2>1분 쇼츠로 먼저 보고, 여기서 자세히</h2>
      <p>매일 생활 정보 쇼츠를 올립니다. 쇼츠에서 다룬 주제는 이 블로그에서 표·계산·공식 출처까지 붙여 다시 정리합니다.</p>
      <a class="btn" href="%(yt)s" target="_blank" rel="noopener">%(ytname)s 채널 열기</a>
    </div>
  </div>
  <div class="shorts-index">
    <h2>쇼츠에서 이어지는 주제</h2>
    <p class="shorts-lead">쇼츠로 먼저 다룬 주제를 글로 확인하세요. 정리된 글에는 표·계산 예시·공식 출처가 함께 있습니다.</p>
    <ul class="shorts-list">%(shorts)s</ul>
  </div>
</section>

<div class="wrap section">%(cw)s</div>""" % {
        "desc": DESC, "n": len(posts),
        "src": len({s.get("org") for p in posts for s in p["sources"] if s.get("org")}) or 1,
        "today": kdate_short(TODAY.isoformat()), "cards": cards,
        "ad": ad_slot("list", "320x100"), "rows": rows, "chips": chips, "cbt": CBT_URL,
        "cbtname": CBT_NAME, "yt": YOUTUBE_URL, "ytname": YOUTUBE_NAME, "shorts": shorts_chips,
        "cw": coupang_banner(""),
        "filters": filters}

    jsonld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE, "alternateName": ["Gijuneum", "Gijuneum Blog"],
         "url": BASE_URL.rstrip("/") + "/", "description": DESC, "inLanguage": "ko-KR",
         "publisher": {"@type": "Organization", "name": SITE, "url": BASE_URL.rstrip("/") + "/"},
         "potentialAction": {"@type": "SearchAction",
                             "target": {"@type": "EntryPoint", "urlTemplate": BASE_URL.rstrip("/") + "/search.html?q={search_term_string}"},
                             "query-input": "required name=search_term_string"}},
        {"@context": "https://schema.org", "@type": "Organization", "name": SITE,
         "url": BASE_URL.rstrip("/") + "/", "logo": BASE_URL.rstrip("/") + "/assets/favicon.svg",
         "sameAs": [GITHUB, YOUTUBE_URL, CBT_URL]},
    ]
    title = "%s — %s" % (SITE, TAGLINE)
    return shell("", title, DESC, body, active="home", canonical=abs_url("index.html"), jsonld=jsonld)


def build_category(posts, cat):
    items = [p for p in posts if p["category"] == cat["slug"]]
    cards = "".join(post_card(p, "../") for p in items) or '<p class="empty">아직 글이 없습니다.</p>'
    others = "".join('<a class="chip" href="%s.html">%s</a>' % (c["slug"], c["name"])
                     for c in CATEGORIES if c["slug"] != cat["slug"])
    body = """<div class="wrap">
%(crumbs)s
<section class="section-tight">
  <p class="eyebrow">카테고리</p>
  <h1 class="page-title">%(name)s</h1>
  <p class="page-desc">%(desc)s</p>
</section>
%(ad)s
<section class="section"><div class="card-grid">%(cards)s</div></section>
<section class="section"><h2 class="sub-h">다른 카테고리</h2><div class="chips">%(others)s</div></section>
</div>""" % {
        "crumbs": breadcrumbs([("홈", "index.html"), (cat["name"], None)], "../"),
        "name": cat["name"], "desc": cat["desc"], "cards": cards, "others": others,
        "ad": ad_slot("list", "320x100", "../")}
    title = "%s 글 | %s" % (cat["name"], SITE)
    desc = cat["desc"]
    canonical = abs_url(cat_url(cat["slug"]))
    jsonld = crumbs_jsonld([("홈", "index.html"), (cat["name"], cat_url(cat["slug"]))], canonical)
    return shell("../", title, desc, body, active=cat["slug"], canonical=canonical, jsonld=jsonld,
                 keywords="%s, %s" % (SITE, cat["name"]))


def insert_ads(content):
    """상단(첫 문단 뒤) · 본문 중간(3번째 h2 앞) 광고를 본문에 배치."""
    top_ad = ad_slot("inArticle", "responsive", "../")
    p_pos = content.find("</p>")
    c_pos = content.find('<div class="callout')
    if c_pos != -1 and (p_pos == -1 or p_pos > c_pos):
        content = content[:c_pos] + top_ad + content[c_pos:]
    elif p_pos != -1:
        content = content[: p_pos + 4] + top_ad + content[p_pos + 4:]
    else:
        content = top_ad + content
    idx = [m.start() for m in re.finditer(r"<h2 ", content)]
    if len(idx) >= 3:
        content = content[: idx[2]] + ad_slot("bottom", "responsive", "../") + content[idx[2]:]
    return content


def build_post(posts, p):
    cat = CAT_BY_SLUG[p["category"]]
    content, toc = markdown(p["_body"])
    content = insert_ads(content)

    toc_html = ""
    if len(toc) >= 3:
        items = "".join('<li class="toc-%s"><a href="#%s">%s</a></li>' % (t["level"], t["id"], esc(t["text"]))
                        for t in toc)
        toc_html = """<aside class="toc-col" aria-label="목차">
  <details class="toc" open>
    <summary>목차</summary>
    <ol>%(items)s</ol>
  </details>
  <div class="toc-cta">
    <p>이 글이 도움이 됐나요?</p>
    <a href="%(rel)scontact.html">오류·정정 제보</a>
  </div>
</aside>""" % {"items": items, "rel": "../"}

    faq_html = ""
    if p["faq"]:
        qa = "".join('<div class="faq-item"><h3>%s</h3><p>%s</p></div>'
                     % (inline(f["q"]), inline(f["a"])) for f in p["faq"])
        faq_html = '<section class="faq" aria-labelledby="faq-h"><h2 id="faq-h">자주 묻는 질문</h2>%s</section>' % qa

    src_html = ""
    if p["sources"]:
        rows = "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (esc(s.get("label", "")),
               '<a href="%s" target="_blank" rel="noopener">원문</a>' % esc(s["url"]) if s.get("url") else "—",
               esc(s.get("checked", p["updated"])))
            for s in p["sources"])
        src_html = """<section class="sources" aria-labelledby="src-h">
  <h2 id="src-h">출처와 확인 기준</h2>
  <p class="sources-note">아래 자료를 직접 확인해 작성했습니다. 법령·제도는 이후 바뀔 수 있으므로, 실제 신고·계약 전에는 원문을 다시 확인하세요.</p>
  <div class="table-wrap" role="region" tabindex="0" aria-label="출처 표"><table><thead><tr><th>자료</th><th>원문</th><th>확인일</th></tr></thead><tbody>%s</tbody></table></div>
</section>""" % rows

    related = [x for x in posts if x["category"] == p["category"] and x["slug"] != p["slug"]][:3]
    if len(related) < 3:
        related += [x for x in posts if x["slug"] != p["slug"] and x not in related][: 3 - len(related)]
    rel_html = "".join(post_card(x, "../") for x in related)

    ad_end = ad_slot("articleEnd", "responsive", "../")

    shorts_html = shorts_section(p)

    rec_html = ""
    if p["recommend"]:
        cards = []
        for r in p["recommend"]:
            link = r.get("url") or ("https://www.coupang.com/np/search?q=" + quote(r.get("query", r["title"])))
            host = re.sub(r"^https?://", "", link).split("/")[0]
            cards.append(
                '<li class="rec-card"><a href="%s" target="_blank" rel="sponsored nofollow noopener">'
                '<span class="rec-title">%s</span><span class="rec-note">%s</span>'
                '<span class="rec-host">%s</span>'
                '<span class="rec-go">쿠팡에서 보기</span></a></li>'
                % (esc(link), esc(r["title"]), esc(r.get("note", "")), esc(host)))
        rec_html = """<section class="recommend" aria-labelledby="rec-h">
  <h2 id="rec-h">이 글과 함께 보면 좋은 것</h2>
  <p class="affiliate"><span class="affiliate-tag">광고</span>이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>
  <ul class="rec-list">%s</ul>
</section>""" % "".join(cards)

    url = post_url(p)
    crumbs = [("홈", "index.html"), (cat["name"], cat_url(cat["slug"])), (p["title"], url)]
    body = """<div class="wrap">
%(crumbs)s
<div class="post-layout">
  <article class="post">
    <header class="post-head">
      <a class="tag tag-%(cat)s" href="%(rel)s%(caturl)s">%(catname)s</a>
      <h1 class="post-title">%(title)s</h1>
      <p class="post-desc">%(desc)s</p>
      <div class="post-meta">
        <span>%(author)s</span>
        <span>발행 %(date)s</span>
        <span>최종 확인 <strong>%(updated)s</strong></span>
        <span>약 %(read)d분</span>
      </div>
    </header>
    <div class="post-body">
%(content)s
    </div>
%(calcjs)s
%(shorts)s
%(rec)s
%(cw)s
%(faq)s
%(src)s
%(adEnd)s
    <footer class="post-foot">
      <p class="disclaimer"><strong>안내</strong> 이 글은 공식 자료를 정리한 정보이며 법률·세무 자문이 아닙니다. 개별 사안은 국세청(126), 한국산업인력공단, 금융감독원 등 해당 기관이나 전문가에게 확인하세요.</p>
      <p class="fix">내용이 달라졌거나 잘못된 부분이 있으면 <a href="%(rel)scontact.html">오류 신고</a>로 알려주세요. 확인 후 기준일과 함께 고칩니다.</p>
    </footer>
  </article>
  %(toc)s
</div>
<section class="section"><div class="section-head"><h2>같은 카테고리 글</h2></div><div class="card-grid">%(related)s</div></section>
</div>""" % {
        "crumbs": breadcrumbs(crumbs, "../"), "cat": p["category"], "caturl": cat_url(cat["slug"]),
        "catname": cat["name"], "rel": "../", "title": esc(p["title"]), "desc": esc(p["description"]),
        "author": esc(AUTHOR), "date": kdate_short(p["date"]), "updated": kdate_short(p["updated"]),
        "read": reading_time(content), "content": content, "toc": toc_html, "faq": faq_html,
        "src": src_html, "related": rel_html, "rec": rec_html, "shorts": shorts_html, "adEnd": ad_end,
        "calcjs": ('<script src="../assets/js/calc.js?v=%s" defer></script>' % asset_ver("assets/js/calc.js"))
        if 'data-calc="' in content else "",
        "cw": coupang_banner("../", disclosure=not p["recommend"])}

    canonical = abs_url(url)
    jsonld = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": p["title"], "description": p["description"],
         "datePublished": p["date"] + "T09:00:00+09:00",
         "dateModified": p["updated"] + "T09:00:00+09:00",
         "inLanguage": "ko-KR",
         "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
         "author": {"@type": "Organization", "name": AUTHOR, "url": abs_url("about.html")},
         "publisher": {"@type": "Organization", "name": SITE,
                       "logo": {"@type": "ImageObject", "url": abs_url("assets/favicon.svg")}},
         "image": [abs_url("assets/img/og-cover.svg")],
         "articleSection": cat["name"], "keywords": ", ".join(p["tags"]) or p["title"]},
        crumbs_jsonld(crumbs, canonical),
    ]
    if p["faq"]:
        jsonld.append({"@context": "https://schema.org", "@type": "FAQPage",
                       "mainEntity": [{"@type": "Question", "name": plain(f["q"]),
                                       "acceptedAnswer": {"@type": "Answer", "text": plain(f["a"])}}
                                      for f in p["faq"]]})
    # 본문 계산 위젯 → WebApplication 구조화 데이터(FOQ는 위 FAQPage가 따로 낸다)
    for wid in re.findall(r'<section class="calc" data-calc="([a-z0-9\-]+)"', content):
        meta = CALC_META[wid]
        jsonld.append({
            "@context": "https://schema.org", "@type": "WebApplication",
            "name": meta["app"], "url": canonical, "description": meta["desc"],
            "applicationCategory": meta["category"],
            "operatingSystem": "웹 브라우저(모든 운영체제)",
            "browserRequirements": "자바스크립트 필요",
            "inLanguage": "ko-KR", "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
            "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE_URL.rstrip("/") + "/"},
        })
    return shell("../", "%s | %s" % (p["title"], SITE), p["description"], body,
                 active=p["category"], canonical=canonical, jsonld=jsonld, og_type="article",
                 keywords=", ".join([SITE] + list(p["tags"])))


# ------------------------------------------------------------------ static pages
def static_page(rel, slug, title, h1, lead, sections, active="", noindex=False):
    body = ['<div class="wrap page">', breadcrumbs([("홈", "index.html"), (h1, None)], rel)]
    body.append('<header class="page-head"><h1 class="page-title">%s</h1><p class="page-desc">%s</p>' % (esc(h1), esc(lead)))
    body.append('<p class="page-updated">기준일 %s</p></header>' % kdate_short(TODAY.isoformat()))
    for sid, h2, html_body in sections:
        body.append('<section class="page-sec"><h2 id="%s">%s</h2>%s</section>' % (sid, esc(h2), html_body))
    body.append("</div>")
    canonical = abs_url(slug)
    jsonld = crumbs_jsonld([("홈", "index.html"), (h1, slug)], canonical)
    return shell(rel, "%s | %s" % (title, SITE), lead, "\n".join(body), active=active,
                 canonical=canonical, jsonld=jsonld, noindex=noindex)


def build_static(posts):
    out = {}

    out["about.html"] = static_page("", "about.html", "사이트 소개", "사이트 소개",
        "기준이음은 생활 속 돈이 걸린 제도를 공식 원문으로 확인해 정리하는 정보 블로그입니다.",
        [("what", "무엇을 하는 곳인가요",
          "<p>세금 신고, 전세 계약, 청약, 자격시험, 예금자보호처럼 <strong>숫자와 기한이 명확한 제도</strong>를 다룹니다. "
          "검색으로 찾은 블로그 글을 옮겨 적는 대신, 국세청·국가법령정보센터·금융위원회·한국산업인력공단·예금보험공사·국민연금공단의 "
          "공식 안내와 조문을 직접 확인해 작성합니다.</p>"
          "<p>모든 글에는 <strong>자료별 확인일</strong>이 붙습니다. 세율과 기한은 바뀌기 때문에, 언제 기준인지 밝히는 것이 "
          "정보의 절반이라고 생각합니다.</p>"),
         ("why", "왜 이렇게 쓰나요",
          "<p>돈이 걸린 정보에서 가장 위험한 것은 틀린 금액입니다. 1%의 세율 차이, 하루의 신고 기한 차이가 실제 부담을 바꿉니다. "
          "그래서 표와 계산 예시를 넣고, 판단이 갈리는 부분은 단정하지 않고 확인 경로를 함께 적습니다.</p>"
          "<ul><li>법령은 국가법령정보센터의 <strong>시행일</strong>까지 확인합니다.</li>"
          "<li>금액은 기관의 최신 안내문 기준으로 적고, 확인일을 표시합니다.</li>"
          "<li>외부 글의 문장을 복제하지 않습니다. 인용이 필요하면 출처와 링크를 붙입니다.</li></ul>"),
         ("who", "누가 운영하나요",
          "<p>개인이 운영하는 정보 사이트입니다. 회계·세무 학습과 자격시험 준비 과정에서 쌓은 자료를 바탕으로, "
          "공인회계사·공인중개사 등 자격시험 정보와 생활 세금·부동산 제도를 정리합니다.</p>"
          "<p>같은 운영자가 자격증 기출문제 CBT 사이트 <a href=\"%s\" target=\"_blank\" rel=\"noopener\"><strong>기출이음</strong></a>과 "
          "유튜브 채널 <a href=\"%s\" target=\"_blank\" rel=\"noopener\"><strong>피치</strong></a>를 함께 운영합니다. "
          "세 곳 모두 공식 원문을 먼저 확인하고 기준일을 적는 같은 기준으로 씁니다.</p>" % (CBT_URL, YOUTUBE_URL)),
         ("channel", "유튜브 채널 ‘피치’와의 연결",
          "<p>피치 채널은 생활 정보를 1분 쇼츠로 매일 올립니다. 쇼츠 한 편에는 주제 하나만 담기므로 조건과 예외를 모두 담기 어렵습니다. "
          "그래서 쇼츠에서 다룬 주제는 이 블로그에 표·계산 예시·공식 출처와 함께 정리하고, 글에서 다시 채널로 돌아갈 수 있게 서로 연결합니다.</p>"
          "<p>앞으로 연말정산, 생활금융, 소비자 권리(청약철회·환불)처럼 돈이 걸린 주제를 쇼츠와 글로 나누어 다룰 예정입니다. "
          "<a href=\"%s\" target=\"_blank\" rel=\"noopener\">피치 채널 보기</a></p>" % YOUTUBE_URL),
         ("money", "수익 구조",
          "<p>서버 비용은 GitHub Pages 무료 호스팅으로 0원입니다. 수익은 ① Google AdSense, ② 카카오 애드핏, "
          "③ 쿠팡 파트너스 제휴 링크에서 발생합니다. 광고는 본문을 가리지 않도록 슬롯 높이를 미리 예약해 배치하고, "
          "오클릭을 유도하는 위치에는 두지 않습니다.</p>"
          "<p>제휴 링크가 있는 글에는 <strong>“이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.”</strong>"
          " 문구를 자동으로 표시합니다. 광고·제휴 여부가 글의 결론을 바꾸지 않습니다.</p>"),
         ("contact", "연락",
          "<p>오류 신고와 제안은 <a href=\"contact.html\">문의 페이지</a>의 GitHub 이슈로 받습니다. "
          "가짜 이메일 주소를 만들지 않기 위해, 실제로 확인되는 공개 채널만 안내합니다.</p>")])

    out["editorial.html"] = static_page("", "editorial.html", "편집·검증 원칙", "편집·검증 원칙",
        "어떤 자료를 어떤 순서로 확인하는지 공개합니다. 독자가 이 글을 믿을지 스스로 판단할 수 있어야 합니다.",
        [("order", "확인 순서",
          "<ol><li><strong>법령</strong> — 국가법령정보센터에서 조문과 시행일을 확인합니다. 개정 전후가 다르면 양쪽을 비교합니다.</li>"
          "<li><strong>주관 기관 안내</strong> — 국세청, 금융위원회, 금융감독원, 한국산업인력공단(Q-Net), 예금보험공사, 국민연금공단의 최신 안내를 봅니다.</li>"
          "<li><strong>계산 검산</strong> — 표의 금액은 직접 계산해 예시와 맞는지 확인합니다.</li>"
          "<li><strong>기준일 표기</strong> — 자료마다 확인일을 적고, 본문 첫머리에 최종 확인일을 표시합니다.</li></ol>"),
         ("rules", "지키는 선",
          "<ul><li>다른 블로그·카페·유튜브의 문장을 복제하지 않습니다.</li>"
          "<li>확인하지 못한 숫자는 쓰지 않습니다. 불확실하면 “공고문에서 확인”이라고 적습니다.</li>"
          "<li>법률·세무 자문으로 오해될 표현을 쓰지 않습니다.</li>"
          "<li>광고·제휴 링크는 본문과 구분하고 대가성 문구를 붙입니다.</li>"
          "<li>정정이 필요하면 글의 기준일을 올리고, 바뀐 내용을 본문에 반영합니다.</li></ul>"),
         ("shorts", "쇼츠와 블로그의 역할",
          "<p>유튜브 ‘피치’ 쇼츠와 이 블로그는 같은 기준을 씁니다. 쇼츠는 한 주제를 1분 안에 보여 주고, 블로그는 같은 주제의 조건·예외·계산·출처를 글로 남깁니다.</p>"
          "<ul><li>쇼츠에 쓴 숫자도 공식 원문과 대조한 값만 씁니다.</li>"
          "<li>쇼츠에 담지 못한 조건과 예외는 블로그 글에서 보완합니다.</li>"
          "<li>제도가 바뀌면 글의 기준일을 올리고, 쇼츠와 어긋난 부분은 글이 기준입니다.</li></ul>"),
         ("ai", "자동화 도구 사용",
          "<p>자료 수집과 초안 정리에 자동화 도구를 사용합니다. 다만 <strong>수치·기한·조문 인용은 사람이 원문과 대조</strong>하는 절차를 거칩니다. "
          "기계가 만든 문장을 그대로 올리지 않는다는 뜻이며, 잘못이 발견되면 같은 절차로 고칩니다.</p>"),
         ("fix", "정정 요청",
          "<p>틀린 내용을 발견하면 <a href=\"contact.html\">문의·오류 신고</a>로 알려주세요. 근거 자료 링크를 함께 주시면 더 빠릅니다.</p>")])

    out["contact.html"] = static_page("", "contact.html", "문의·오류 신고", "문의·오류 신고",
        "가짜 이메일 대신 실제로 열리는 GitHub 이슈로 받습니다.",
        [("issue", "GitHub 이슈로 남기기",
          "<p>아래 버튼을 누르면 저장소 이슈 작성 화면이 열립니다. 제목에 글 이름을, 본문에 ① 어떤 부분이 ② 어떻게 다른지 ③ 근거 자료 링크를 적어 주세요.</p>"
          "<p><a class=\"btn\" href=\"%s\" target=\"_blank\" rel=\"noopener\">오류 신고 이슈 작성</a></p>"
          "<p class=\"muted\">GitHub 계정이 없어도 이슈 화면은 열람할 수 있습니다. 작성이 어려우면 사이트의 다른 공개 채널을 통해 알려주세요.</p>" % REPO_ISSUES),
         ("what", "이런 내용을 받습니다",
          "<ul><li>법령·세율·기한이 바뀐 경우(가능하면 공고·보도자료 링크)</li>"
          "<li>계산 예시의 오류</li><li>깨진 링크</li><li>광고가 본문을 가리는 등 읽기 불편한 화면</li></ul>"),
         ("time", "처리",
          "<p>확인 후 반영하거나, 반영하지 못하는 경우 이유를 답글로 남깁니다. 정정 시 글의 ‘최종 확인’ 날짜를 올립니다.</p>"),
         ("ads", "광고·제휴 문의",
          "<p>현재 직접 광고 판매는 하지 않습니다. 광고는 Google AdSense와 카카오 애드핏을 통해 자동으로 게재됩니다.</p>")])

    out["privacy.html"] = static_page("", "privacy.html", "개인정보처리방침", "개인정보처리방침",
        "이 사이트가 어떤 정보를 처리하고, 광고 사업자가 무엇을 하는지 정리했습니다.",
        [("collect", "1. 직접 수집하는 정보",
          "<p>이 사이트는 회원가입과 로그인이 없습니다. 이름·전화번호·주민등록번호 같은 개인정보를 입력받는 폼도 없습니다. "
          "검색어는 서버로 전송되지 않고 브라우저 안에서만 처리됩니다.</p>"),
         ("auto", "2. 자동으로 남는 정보",
          "<p>호스팅(GitHub Pages)과 광고 사업자는 접속 기록(IP, 브라우저 종류, 방문 페이지, 시각)을 처리할 수 있습니다. "
          "이는 보안과 통계, 광고 게재를 위한 것으로 운영자가 개별 방문자를 식별하는 데 쓰지 않습니다.</p>"
          "<p>또한 방문 통계 확인을 위해 Google Analytics 4(GA4)를 사용합니다. GA4는 쿠키(<code>_ga</code>)를 통해 "
          "방문 페이지, 유입 경로, 기기·브라우저 종류, 대략적인 지역 같은 이용 정보를 수집하며 IP 주소는 저장하지 않습니다. "
          "수집된 통계는 사이트 개선 목적으로만 확인합니다. GA4 수집을 원하지 않으면 "
          "<a href='https://tools.google.com/dlpage/gaoptout' target='_blank' rel='noopener'>Google 애널리틱스 차단 브라우저 부가기능</a>을 설치하면 됩니다.</p>"),
         ("cookie", "3. 쿠키와 광고",
          "<p>이 사이트는 다크 모드 설정을 브라우저 저장소(localStorage)에만 저장합니다. "
          "Google AdSense와 카카오 애드핏은 광고 게재를 위해 쿠키를 사용할 수 있습니다.</p>"
          "<ul><li>Google: <a href=\"https://policies.google.com/technologies/ads?hl=ko\" target=\"_blank\" rel=\"noopener\">광고 기술 및 쿠키 안내</a>, "
          "<a href=\"https://adssettings.google.com/\" target=\"_blank\" rel=\"noopener\">맞춤 광고 설정</a></li>"
          "<li>카카오 애드핏: <a href=\"https://adfit.kakao.com/web/html/use_kakao.html\" target=\"_blank\" rel=\"noopener\">운영정책</a></li></ul>"
          "<p>맞춤형 광고를 원하지 않으면 위 설정에서 끌 수 있습니다. 쿠키를 차단해도 글은 정상적으로 읽을 수 있습니다.</p>"),
         ("third", "4. 제3자 제공",
          "<p>운영자가 별도로 개인정보를 제3자에게 제공하거나 판매하지 않습니다. 광고·호스팅 사업자의 처리는 각 사업자의 정책을 따릅니다.</p>"),
         ("rights", "5. 이용자의 권리",
          "<p>브라우저 설정에서 쿠키와 저장소를 삭제할 수 있습니다. 오류 신고 과정에서 자발적으로 남긴 GitHub 계정 정보는 GitHub 정책에 따라 처리됩니다.</p>"),
         ("change", "6. 변경과 문의",
          "<p>방침이 바뀌면 이 페이지의 기준일을 올립니다. 문의는 <a href=\"contact.html\">문의 페이지</a>를 이용하세요.</p>")])

    out["terms.html"] = static_page("", "terms.html", "이용약관", "이용약관",
        "정보의 성격, 저작권, 광고·제휴 고지를 정리했습니다.",
        [("use", "1. 목적과 범위",
          "<p>이 사이트의 글은 일반적인 정보 제공을 목적으로 합니다. 세무·법률·투자 자문이 아니며, 개별 상황에 대한 결론을 대신하지 않습니다. "
          "신고·계약·투자 전에는 반드시 해당 기관의 최신 안내와 원문을 확인하세요.</p>"),
         ("accuracy", "2. 정확성과 기준일",
          "<p>작성 시점에 확인한 공식 자료를 기준으로 정확하게 적으려 노력하지만, 법령·제도·금액은 이후 바뀔 수 있습니다. "
          "각 글의 ‘최종 확인’ 날짜를 확인하고, 중요한 결정 전에는 원문을 다시 확인해야 합니다.</p>"),
         ("copyright", "3. 저작권",
          "<p>이 사이트가 작성한 본문과 표, 로고의 저작권은 운영자에게 있습니다. 인용할 때는 출처와 링크를 밝혀 주세요. "
          "법령 조문과 정부·공공기관 공개 자료는 각 기관의 이용 조건을 따릅니다.</p>"),
         ("ads", "4. 광고와 제휴",
          "<p>이 사이트는 Google AdSense, 카카오 애드핏 광고를 게재하고, 쿠팡 파트너스 제휴 링크를 사용합니다. "
          "제휴 링크를 통해 구매가 이루어지면 운영자에게 일정액의 수수료가 지급될 수 있으며, 구매 가격은 달라지지 않습니다. "
          "제휴 링크가 있는 글에는 대가성 문구를 표시합니다.</p>"),
         ("liability", "5. 책임의 한계",
          "<p>이 사이트의 정보를 이용해 내린 결정과 그 결과에 대한 책임은 이용자에게 있습니다. "
          "운영자는 정보의 오류·누락, 외부 링크의 내용, 서비스 중단으로 생긴 손해에 대해 법이 허용하는 범위에서 책임을 지지 않습니다.</p>"),
         ("law", "6. 준거법",
          "<p>이 약관은 대한민국 법령에 따릅니다. 분쟁이 생기면 운영자와 이용자가 성실히 협의합니다.</p>")])

    return out


def build_search(posts):
    body = """<div class="wrap page">
<nav class="breadcrumb" aria-label="현재 위치"><ol><li><a href="index.html">홈</a></li><li aria-current="page">검색</li></ol></nav>
<header class="page-head"><h1 class="page-title">글 검색</h1><p class="page-desc">제목·요약·태그에서 찾습니다. 예: 양도소득세, 전세, 청약, 공인회계사</p></header>
<form class="search-form" role="search" onsubmit="return false;">
  <label class="sr-only" for="q">검색어</label>
  <input id="q" type="search" placeholder="검색어를 입력하세요" autocomplete="off" autofocus>
  <span class="search-count" id="count" aria-live="polite"></span>
</form>
<ul class="search-results" id="results"></ul>
<p class="empty" id="empty" hidden>검색어를 입력하면 결과가 나옵니다.</p>
</div>
<script src="assets/js/search.js" defer></script>"""
    return shell("", "글 검색 | " + SITE, "기준이음 글 검색", body, noindex=True,
                 canonical=abs_url("search.html"))


def build_404():
    base = BASE_URL.rstrip("/")
    body = ("<div class=\"wrap page center\">"
            "<p class=\"eyebrow\">404</p>"
            "<h1 class=\"page-title\">페이지를 찾을 수 없습니다</h1>"
            "<p class=\"page-desc\">주소가 바뀌었거나 오타일 수 있습니다. 아래에서 다시 찾아보세요.</p>"
            "<p><a class=\"btn\" href=\"%s/index.html\">홈으로</a> "
            "<a class=\"btn btn-ghost\" href=\"%s/search.html\">글 검색</a></p></div>" % (base, base))
    return shell("", "페이지를 찾을 수 없습니다 | " + SITE, "404", body, noindex=True,
                 canonical=abs_url("404.html"))


# ------------------------------------------------------------------ feeds
def build_feeds(posts):
    base = BASE_URL.rstrip("/")
    urls = []
    urls.append(("", "index.html", "daily", "1.0"))
    for c in CATEGORIES:
        urls.append(("", cat_url(c["slug"]), "weekly", "0.8"))
    for p in posts:
        urls.append(("", post_url(p), "monthly", "0.9"))
    for s in ["about.html", "editorial.html", "contact.html", "privacy.html", "terms.html"]:
        urls.append(("", s, "yearly", "0.4"))
    items = "".join(
        "  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>%s</changefreq><priority>%s</priority></url>\n"
        % (esc(abs_url(path)), (posts[0]["updated"] if posts else TODAY.isoformat()), freq, pri)
        for _, path, freq, pri in urls)
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + items + "</urlset>\n")

    rss_items = ""
    for p in posts:
        rss_items += """  <item>
    <title>%s</title>
    <link>%s</link>
    <guid isPermaLink="true">%s</guid>
    <description>%s</description>
    <category>%s</category>
    <pubDate>%s</pubDate>
  </item>
""" % (esc(p["title"]), esc(abs_url(post_url(p))), esc(abs_url(post_url(p))), esc(p["description"]),
            esc(CAT_BY_SLUG[p["category"]]["name"]),
            datetime.datetime.fromisoformat(p["date"] + "T09:00:00+09:00").strftime("%a, %d %b %Y %H:%M:%S +0900"))
    rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>%s</title>
  <link>%s</link>
  <description>%s</description>
  <language>ko</language>
  <lastBuildDate>%s</lastBuildDate>
  <atom:link href="%s" rel="self" type="application/rss+xml"/>
%s</channel>
</rss>
""" % (esc(SITE), abs_url(), esc(DESC), datetime.datetime.fromisoformat(TODAY.isoformat() + "T09:00:00+09:00").strftime("%a, %d %b %Y %H:%M:%S +0900"),
        abs_url("rss.xml"), rss_items)

    robots = """User-agent: *
Allow: /

# 검색 로봇이 읽을 필요 없는 파일 (경로는 호스트 루트 기준)
Disallow: %ssearch.html

Sitemap: %s
""" % (site_prefix(), abs_url("sitemap.xml"))

    ads = """# ads.txt — Google AdSense 퍼블리셔 ID: pub-4659740942773066 (2026-12-13 등록)
# 주의: 크롤러는 호스트 루트(https://eum-studio.github.io/ads.txt)만 읽는다. 이 파일은 예비용이다.
google.com, pub-4659740942773066, DIRECT, f08c47fec0942fa0
#
# 카카오 애드핏은 ads.txt 등록 대상이 아닙니다(카카오 정책 기준).
# 쿠팡 파트너스는 제휴 링크 방식이라 ads.txt와 무관합니다.
"""

    manifest = json.dumps({
        "name": SITE, "short_name": SITE, "lang": "ko",
        "start_url": site_prefix(), "display": "standalone",
        "background_color": "#ffffff", "theme_color": "#0d2b45",
        "icons": [{"src": "assets/favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }, ensure_ascii=False, indent=2)

    index = [{"t": p["title"], "u": post_url(p), "c": CAT_BY_SLUG[p["category"]]["name"],
              "cat": p["category"], "d": p["description"],
              "k": " ".join(p["tags"]) + " " + " ".join(p.get("keywords", []))} for p in posts]

    return sitemap, rss, robots, ads, manifest, json.dumps(index, ensure_ascii=False, indent=1)


def main():
    global BASE_URL
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE_URL)
    args = ap.parse_args()
    BASE_URL = args.base.rstrip("/")

    posts = load_posts()
    if not posts:
        raise SystemExit("no content found in content/")

    total = 0
    total += write("index.html", build_index(posts))
    for c in CATEGORIES:
        total += write(cat_url(c["slug"]), build_category(posts, c))
    for p in posts:
        total += write(post_url(p), build_post(posts, p))
    for name, html_text in build_static(posts).items():
        total += write(name, html_text)
    total += write("search.html", build_search(posts))
    total += write("404.html", build_404())
    sitemap, rss, robots, ads, manifest, index = build_feeds(posts)
    total += write("sitemap.xml", sitemap)
    total += write("rss.xml", rss)
    total += write("robots.txt", robots)
    total += write("ads.txt", ads)
    total += write("site.webmanifest", manifest)
    total += write("search-index.json", index)
    total += write(".nojekyll", "")

    print("built %d files, %d posts" % (len(posts) + 12, len(posts)))
    print("base:", BASE_URL)


if __name__ == "__main__":
    main()
