#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎁 체험단 · 지원금 자동 레이더 — 수집기 (김태욱님 맞춤)
=====================================================
공개 페이지에서 실제 공고만 수집합니다. 목업/가짜 데이터는 넣지 않습니다.

수집 출처
  체험단  · 아싸뷰(assaview.co.kr)            — 제품 캠페인, 마감일시 절대값
          · 리뷰플레이스(reviewplace.co.kr)  — 제품 > 디지털 / 생활
          · 모두의체험단(modan.kr)           — 배송 카테고리, D-day
          · 리뷰노트(reviewnote.co.kr)       — 배송형 캠페인
  지원금  · 온통청년(youthcenter.go.kr)       — 청년정책 통합검색 공개 API

결과 파일: data/radar.json
"""
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST)
TODAY = NOW.date()
BIRTH_YEAR = 1996
AGE = NOW.year - BIRTH_YEAR

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def get(url, **kw):
    last = None
    for _ in range(2):
        try:
            r = SESSION.get(url, timeout=25, **kw)
            if r.status_code == 200:
                return r
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:  # noqa: BLE001
            last = type(e).__name__
        time.sleep(1.5)
    raise RuntimeError(f"{url} -> {last}")


# ============================================================================
# 키워드 분류 — IT·가전 / 생활용품만 남기고 식품·뷰티·맛집·여가는 제외
# ============================================================================
IT_WORDS = [
    "노트북", "태블릿", "스마트폰", "휴대폰", "아이폰", "갤럭시", "이어폰", "헤드폰",
    "헤드셋", "스피커", "사운드바", "마우스", "키보드", "모니터", "충전기", "보조배터리",
    "케이블", "공유기", "와이파이", "카메라", "웹캠", "스마트워치", "로봇청소기", "청소기",
    "가습기", "제습기", "공기청정", "선풍기", "서큘레이터", "전기포트", "커피머신",
    "에어프라이어", "전자레인지", "전기밥솥", "밥솥", "인덕션", "믹서", "블렌더",
    "토스터", "드라이기", "드라이어", "면도기", "전동칫솔", "스타일러", "의류관리",
    "프로젝터", "게임기", "닌텐도", "플레이스테이션", "SSD", "USB", "하드디스크",
    "프린터", "라벨프린터", "블루투스", "무선충전", "LED", "조명", "스탠드",
    "온도계", "체온계", "혈압계", "가전", "전자제품", "거치대", "맥세이프",
    "리모컨", "도어락", "CCTV", "전기장판", "전기요", "안마기",
    "마사지기", "드론", "액션캠", "블랙박스", "에어컨", "무선이어폰", "보조 모니터",
    "스마트홈", "스마트폰",
]
LIFE_WORDS = [
    "텀블러", "주방", "수납", "정리", "세제", "섬유유연제", "비누", "치약", "칫솔",
    "수건", "타월", "침구", "베개", "이불", "매트리스", "커튼", "방향제", "탈취제",
    "디퓨저", "캔들", "양초", "우산", "가방", "지갑", "문구", "다이어리", "노트",
    "볼펜", "파우치", "슬리퍼", "양말", "행거", "선반", "정리함", "바구니",
    "휴지", "물티슈", "키친타월", "밀폐용기", "도마", "냄비", "프라이팬",
    "식기", "그릇", "수저", "빨대", "와인잔", "샤워기", "욕실", "발매트",
    "쿠션", "방석", "건조대", "빨래", "다리미", "옷걸이", "신발장", "공구",
    "멀티탭", "건전지", "손전등", "자물쇠", "마스크", "손소독", "생활용품",
    "살림", "인테리어", "캐리어", "여행용", "보온병", "도시락", "와이퍼",
    "엔진오일", "세차용품", "수납장", "커버", "시트", "스티커", "네임스티커",
]
EXCLUDE_WORDS = [
    # 음식·식품
    "맛집", "식당", "카페", "이자카야", "술집", "고기", "삼겹", "갈비", "치킨",
    "피자", "떡볶이", "국밥", "해장국", "파스타", "초밥", "스시", "횟집", "샤브",
    "양꼬치", "한우", "닭발", "곱창", "족발", "보쌈", "김치", "반찬", "밀키트",
    "간식", "과자", "빵", "베이글", "케이크", "디저트", "아이스크림", "초콜릿",
    "젤리", "사탕", "음료", "주스", "생수", "원두", "녹차", "홍차", "유기농",
    "과일", "쌀", "마늘", "멜론", "수산", "건어물", "누룽지", "정육", "식품",
    # 건강기능식품·보조제
    "건강기능", "홍삼", "비타민", "유산균", "콜라겐", "아르기닌", "오메가",
    "단백질", "다이어트", "보조제", "영양제", "초유", "칼마디", "마사지겔",
    # 뷰티·미용
    "화장품", "스킨", "토너", "세럼", "앰플", "크림", "로션", "에센스", "마스크팩",
    "클렌징", "쿠션", "파운데이션", "아이섀도", "네일", "향수", "퍼퓸", "샴푸",
    "트리트먼트", "린스", "바디워시", "헤어", "미용실", "헤어샵", "두피", "속눈썹",
    "왁싱", "피부관리", "에스테틱", "시술", "필러", "보톡스", "리프팅",
    # 의료·운동·여가·숙박
    "치과", "병원", "한의원", "약국", "PT", "필라테스", "요가", "헬스", "골프",
    "테니스", "클라이밍", "다이빙", "수영", "숙박", "펜션", "호텔", "리조트",
    "캠핑", "글램핑", "여행", "투어", "공연", "전시",
    # 서비스·금융·교육·반려동물
    "사주", "운세", "타로", "신년", "결혼", "웨딩", "소개팅", "보험", "대출",
    "카드", "펀드", "주식", "부동산", "이사", "청소 대행", "정수기 렌탈", "렌탈",
    "학원", "과외", "문제집", "교재", "수학", "영어", "논술", "유아", "아동",
    "키즈", "초등", "중등", "고등", "학습", "기자단", "원고료", "반려동물",
    "강아지", "고양이", "펫", "홈케어", "매트리스클리닝",
]
# 부분 문자열 오탐 방지용 (매칭 전에 지운다)
FALSE_FRIENDS = [
    "마우스피스", "리포트", "칼마디", "칼선", "칼국수", "포트홀", "스탠드형",
    "노트북파우치", "매트리스", "공기청정기필터", "정수기",
]


def classify(text):
    """(카테고리, 점수) — IT·가전 / 생활용품 / None"""
    t = (text or "").replace("\xa0", " ")
    low = t.lower()
    for ff in FALSE_FRIENDS:
        low = low.replace(ff.lower(), " ")
    it = [w for w in IT_WORDS if w.lower() in low]
    life = [w for w in LIFE_WORDS if w.lower() in low]
    if not it and not life:
        return None, 0
    blocked = [w for w in EXCLUDE_WORDS if w.lower() in low]
    score = len(it) * 2 + len(life) - len(blocked)
    if score <= 0:
        return None, score
    if not it:
        # IT 근거가 없으면 식품·뷰티 신호 하나만 있어도 제외
        return (None, score) if blocked else ("생활용품", score)
    # IT 근거가 생활용품 근거보다 확실할 때만 IT·가전
    return ("IT·가전" if len(it) * 2 >= len(life) else "생활용품"), score


def parse_date(s):
    if not s:
        return None
    s = str(s).strip()
    m = re.search(r"(20\d{2})[./-](\d{1,2})[./-](\d{1,2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
        except ValueError:
            return None
    if re.fullmatch(r"\d{8}", s):
        try:
            return datetime.strptime(s, "%Y%m%d").date()
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2})[./](\d{1,2})", s)
    if m:
        try:
            d = datetime(TODAY.year, int(m.group(1)), int(m.group(2))).date()
        except ValueError:
            return None
        if d < TODAY - timedelta(days=180):
            d = datetime(TODAY.year + 1, int(m.group(1)), int(m.group(2))).date()
        return d
    return None


def tidy(s, limit=None):
    if not s:
        return ""
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s[:limit] if limit else s


def nums(s):
    m = re.search(r"([\d,]+)\s*/\s*([\d,]+)\s*명", s or "")
    if m:
        return int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
    return None, None


# ============================================================================
# 체험단 출처 1 — 아싸뷰
# ============================================================================
def fetch_assaview():
    out = []
    urls = [
        "https://www.assaview.co.kr/campaign_list.php?type=product",
        "https://www.assaview.co.kr/campaign_list.php?type=product&cate=%EC%83%9D%ED%99%9C%EC%9A%A9%ED%92%88",
        "https://www.assaview.co.kr/campaign_list.php?type=product&cate=%EA%B8%B0%ED%83%80",
    ]
    for u in urls:
        soup = BeautifulSoup(get(u).text, "html.parser")
        for card in soup.select("li.campaign_card"):
            a = card.select_one('a[href*="campaign.php?cp_id="]')
            if not a:
                continue
            cp_id = card.get("data-cp-id") or ""
            chip = card.select_one(".rs_cp_type_chip")
            ctype = tidy(chip.get_text()) if chip else ""
            if ctype not in ("배송형", "구매형"):
                continue
            timer = card.select_one(".timer")
            dl = parse_date(timer.get("data-countdown1")) if timer else None
            title_el = card.select_one(".subject")
            opt_el = card.select_one(".opt_name")
            app, cap = nums(tidy(card.get_text(" ")))
            out.append({
                "source": "아싸뷰",
                "cat_hint": "IT·가전" if ctype else None,
                "title": tidy(title_el.get_text()) if title_el else "",
                "offer": tidy(opt_el.get_text()) if opt_el else "",
                "type": ctype,
                "deadline": dl.isoformat() if dl else None,
                "url": f"https://www.assaview.co.kr/campaign.php?cp_id={cp_id}",
                "applicants": app,
                "capacity": cap,
            })
    return out


# ============================================================================
# 체험단 출처 2 — 리뷰플레이스 (제품 > 디지털 / 생활 / 전체)
# ============================================================================
def fetch_reviewplace():
    out = []
    base = "https://www.reviewplace.co.kr/pr/?ct1=%EC%A0%9C%ED%92%88"
    urls = [base, base + "&ct2=%EB%94%94%EC%A7%80%ED%84%B8", base + "&ct2=%EC%83%9D%ED%99%9C"]
    for u in urls:
        soup = BeautifulSoup(get(u).text, "html.parser")
        for item in soup.select("#cmp_list .item"):
            a = item.select_one('a[href*="/pr/?id="]')
            if not a:
                continue
            m = re.search(r"id=(\d+)", a.get("href", ""))
            if not m:
                continue
            pid = m.group(1)
            tit = item.select_one("p.tit")
            txt = item.select_one("p.txt")
            date_el = item.select_one(".date")
            dtext = tidy(date_el.get_text(" ")) if date_el else ""
            dtext = dtext.replace(" ", "")
            dl = None
            if "오늘" in dtext:
                dl = TODAY
            else:
                mm = re.search(r"D-(\d+)", dtext)
                if mm:
                    dl = TODAY + timedelta(days=int(mm.group(1)))
            num_el = item.select_one(".num")
            app, cap = nums(tidy(num_el.get_text(" "))) if num_el else (None, None)
            out.append({
                "source": "리뷰플레이스",
                "title": tidy(tit.get_text()) if tit else "",
                "offer": tidy(txt.get_text()) if txt else "",
                "type": "배송형",
                "deadline": dl.isoformat() if dl else None,
                "url": f"https://www.reviewplace.co.kr/pr/?id={pid}",
                "applicants": app,
                "capacity": cap,
            })
    return out


# ============================================================================
# 체험단 출처 3 — 모두의체험단 (배송 카테고리)
# ============================================================================
def fetch_modan(pages=4):
    out = []
    for cat in ("delivery", "product"):
        for page in range(1, pages + 1):
            u = f"https://modan.kr/campaigns?category={cat}&type=&sort=&status=all&page={page}"
            soup = BeautifulSoup(get(u).text, "html.parser")
            cards = soup.select("a.modan-list-card")
            if not cards:
                break
            for c in cards:
                href = c.get("href") or ""
                badge = c.select_one(".card-badge-row .badge")
                badge = tidy(badge.get_text()) if badge else ""
                if badge != "배송형":
                    continue
                dl_el = c.select_one(".deadline-badge")
                dtxt = tidy(dl_el.get_text()) if dl_el else ""
                dl = None
                if dtxt == "오늘 마감":
                    dl = TODAY
                else:
                    mm = re.search(r"D-(\d+)", dtxt)
                    if mm:
                        dl = TODAY + timedelta(days=int(mm.group(1)))
                if dl is None:          # '준비중'·'상시모집'은 아직 신청 화면이 아니다
                    continue
                idm = re.search(r"/campaigns/(\d+)", href)
                if not idm:
                    continue
                title_el = c.select_one(".title")
                give_el = c.select_one(".mlc-give")
                place_el = c.select_one(".mlc-place")
                app, cap = nums(tidy(c.select_one(".meta").get_text(" ")) if c.select_one(".meta") else "")
                out.append({
                    "source": "모두의체험단",
                    "title": tidy(title_el.get_text()) if title_el else "",
                    "offer": tidy(give_el.get_text()) if give_el else "",
                    "type": "배송형",
                    "place": tidy(place_el.get_text()) if place_el else "",
                    "deadline": dl.isoformat(),
                    "url": "https://modan.kr" + href,
                    "applicants": app,
                    "capacity": cap,
                })
    return out


# ============================================================================
# 체험단 출처 4 — 리뷰노트 (배송형)
# ============================================================================
def fetch_reviewnote():
    r = get("https://www.reviewnote.co.kr/campaigns")
    m = re.search(r'id="__NEXT_DATA__" type="application/json">(.*?)</script>', r.text, re.S)
    if not m:
        raise RuntimeError("__NEXT_DATA__ 없음")
    objs = json.loads(m.group(1)).get("props", {}).get("pageProps", {}).get("data", {}).get("objects", [])
    out = []
    for o in objs:
        if o.get("sort") != "DELIVERY":
            continue
        dl = None
        end = o.get("applyEndAt") or ""
        if end:
            try:
                dl = datetime.fromisoformat(end.replace("Z", "+00:00")).astimezone(KST).date()
            except ValueError:
                dl = None
        out.append({
            "source": "리뷰노트",
            "title": tidy(o.get("title")),
            "offer": tidy(o.get("offer")),
            "type": "배송형",
            "place": tidy(o.get("city")),
            "deadline": dl.isoformat() if dl else None,
            "url": f"https://www.reviewnote.co.kr/campaigns/{o.get('id')}",
            "applicants": o.get("applicantCount"),
            "capacity": o.get("infNum"),
        })
    return out


# ============================================================================
# 지원금 — 온통청년 (청년정책 통합검색 공개 API)
# ============================================================================
YTH_URL = "https://www.youthcenter.go.kr/pubot/search/portalPolicySearch"
YTH_DETAIL = "https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch/ythPlcyDetail/"
BENEFIT_WORDS = [
    "적금", "저축", "수당", "지원금", "월세", "전세", "주거", "대출", "이자",
    "세금", "감면", "장려금", "바우처", "카드", "통장", "보험", "급여", "응시료",
    "교통비", "훈련", "취업", "채용", "일경험", "인턴", "창업", "자격", "건강검진",
    "상담", "문화", "관광", "병역", "군", "제대", "예비군", "휴가", "포인트",
    "마일리지", "학자금", "생활비", "주택", "임대", "청약", "연금", "진료",
    "교육비", "면접", "구직", "실업", "소득", "통신비", "월드컵", "체력",
]


def youth_query(payload):
    r = SESSION.post(
        YTH_URL,
        json=payload,
        headers={"Content-Type": "application/json", "Referer": YTH_DETAIL, **HEADERS},
        timeout=30,
    )
    if r.status_code != 200:
        raise RuntimeError(f"온통청년 API HTTP {r.status_code}")
    return r.json().get("searchResult", {}).get("youthpolicy", []) or []


def youth_item(p):
    end = parse_date(p.get("APLY_PRD_END_YMD"))
    return {
        "source": "온통청년",
        "title": tidy(p.get("PLCY_NM")),
        "offer": tidy(p.get("PLCY_EXPLN_CN"), 220),
        "org": tidy(p.get("SPRVSN_INST_CD_NM")),
        "type": tidy(p.get("APLY_PRD_SE_CD")),
        "deadline": end.isoformat() if end else None,
        "age_min": p.get("SPRT_TRGT_MIN_AGE"),
        "age_max": p.get("SPRT_TRGT_MAX_AGE"),
        "special": tidy(p.get("SPCL_FLD_NM")),
        "field": tidy(p.get("USER_LCLSF_NM")),
        "tags": [t.strip() for t in str(p.get("PLCY_KYWD_NM") or "").split(",") if t.strip()][:4],
        "url": YTH_DETAIL + str(p.get("DOCID")),
        "docid": str(p.get("DOCID")),
    }


def age_ok(it):
    lo, hi = it.get("age_min"), it.get("age_max")
    try:
        lo = int(lo) if lo not in (None, "", "0") else None
        hi = int(hi) if hi not in (None, "", "0") else None
    except (TypeError, ValueError):
        return True
    if hi == 99999:
        hi = None
    if lo is not None and AGE < lo:
        return False
    if hi is not None and AGE > hi:
        return False
    return True


def fetch_youth():
    picked = {}
    YOUTH_NOISE = ["운영", "조성", "구축", "네트워크", "사업주", "센터 운영", "협의회",
                   "실태", "연구", "평가", "홍보", "홈페이지"]

    def add(p, boost=None):
        it = youth_item(p)
        if not age_ok(it):
            return
        if "접수 마감" in it["title"] or "[마감]" in it["title"]:
            return
        if any(w in it["title"] for w in YOUTH_NOISE):
            return
        if it.get("deadline"):
            d = parse_date(it["deadline"])
            if not d or d < TODAY or d > TODAY + timedelta(days=180):
                return  # 이미 끝났거나 너무 먼 마감
        norm = re.sub(r"[^0-9a-zA-Z가-힣]", "", re.sub(r"\[.*?\]|\(.*?\)", "", it["title"]))[:30]
        prev = picked.get(norm)
        if prev is None:
            picked[norm] = it
        elif prev.get("deadline") is None and it.get("deadline"):
            picked[norm] = it
        if boost:
            picked[norm]["tags"] = list(dict.fromkeys(boost + picked[norm]["tags"]))

    # (1) 인기순 — 실제로 많이 찾는 청년 혜택
    for page in (1, 2):
        for p in youth_query({"pageNum": page, "listCount": 30, "searchFields": "all",
                              "sortFields": "INQ_CNT/DESC"}):
            add(p)

    # (2) 군인(장병) 특화 정책
    for p in youth_query({"pageNum": 1, "listCount": 30, "searchFields": "all",
                          "sortFields": "DATE/DESC", "SPCL_FLD_NM": "군인"}):
        add(p, boost=["군인"])

    # (3) 최신 등록 — 혜택 키워드가 제목에 있는 새 정책
    for page in (1, 2, 3):
        rows = youth_query({"pageNum": page, "listCount": 30, "searchFields": "all",
                            "sortFields": "DATE/DESC"})
        for p in rows:
            if any(w in tidy(p.get("PLCY_NM")) for w in BENEFIT_WORDS):
                add(p)
        if len(rows) < 30:
            break

    out = list(picked.values())
    # 마감 있는 것 먼저(마감 임박순), 그 뒤 상시
    out.sort(key=lambda x: (x["deadline"] is None,
                            parse_date(x["deadline"]) or TODAY + timedelta(days=3650),
                            x["title"]))
    return out[:40]


# ============================================================================
# 조립
# ============================================================================
SOURCE_META = {
    "아싸뷰": ("체험단", "https://www.assaview.co.kr/campaign_list.php?type=product"),
    "리뷰플레이스": ("체험단", "https://www.reviewplace.co.kr/pr/?ct1=제품&ct2=디지털"),
    "모두의체험단": ("체험단", "https://modan.kr/campaigns?category=delivery"),
    "리뷰노트": ("체험단", "https://www.reviewnote.co.kr/campaigns"),
    "온통청년": ("지원금", "https://www.youthcenter.go.kr/youthPolicy/ythPlcyTotalSearch"),
}


def build():
    sources, errors = [], []

    def run(name, fn):
        kind, url = SOURCE_META[name]
        try:
            rows = fn()
            sources.append({"name": name, "kind": kind, "url": url, "count": len(rows), "ok": True})
            return rows
        except Exception as e:  # noqa: BLE001
            errors.append(f"{name}: {e}")
            sources.append({"name": name, "kind": kind, "url": url, "count": 0, "ok": False,
                            "error": str(e)[:200]})
            return []

    raw = []
    raw += run("아싸뷰", fetch_assaview)
    raw += run("리뷰플레이스", fetch_reviewplace)
    raw += run("모두의체험단", fetch_modan)
    raw += run("리뷰노트", fetch_reviewnote)
    youth_raw = run("온통청년", fetch_youth)

    camp = {}
    dropped = 0
    for c in raw:
        cat, score = classify(f"{c['title']} {c.get('offer','')}")
        if not cat or not c["title"]:
            dropped += 1
            continue
        if c.get("deadline") and parse_date(c["deadline"]) and parse_date(c["deadline"]) < TODAY:
            dropped += 1
            continue
        c["kind"] = "체험단"
        c["category"] = cat
        c["score"] = score
        # 같은 상품을 채널만 바꿔 여러 번 올린 공고는 한 건으로 묶는다
        offer_key = re.sub(r"[^0-9a-zA-Z가-힣]", "", (c.get("offer") or "")[:45].lower())
        title_key = re.sub(r"[^0-9a-zA-Z가-힣]", "", re.sub(r"^\[[^\]]*\]\s*", "", c["title"]).lower())[:38]
        key = offer_key if len(offer_key) >= 8 else title_key
        c["id"] = key + "-" + c["source"]
        prev = camp.get(key)
        if prev is None or score > prev.get("score", 0):
            camp[key] = c
    camp_items = list(camp.values())
    for c in camp_items:
        c.pop("score", None)
        if c.get("deadline"):
            d = parse_date(c["deadline"])
            c["dday"] = (d - TODAY).days if d else None
        else:
            c["dday"] = None
        c["status"] = "오늘 마감" if c.get("dday") == 0 else "모집중"
    camp_items.sort(key=lambda x: (x["deadline"] is None,
                                   parse_date(x["deadline"]) or TODAY + timedelta(days=3650),
                                   x["title"]))

    youth_items = []
    for y in youth_raw:
        y["kind"] = "지원금"
        y["category"] = "청년·지원금"
        y["dday"] = (parse_date(y["deadline"]) - TODAY).days if y.get("deadline") else None
        if y["dday"] is not None:
            y["status"] = "오늘 마감" if y["dday"] == 0 else ("마감임박" if y["dday"] <= 7 else "모집중")
        else:
            y["status"] = "마감" if y.get("type") == "마감" else "상시"
        y["id"] = "yth-" + y["docid"]
        youth_items.append(y)

    items = camp_items + youth_items
    for it in items:
        it.pop("score", None)
        if not it.get("applicants"):
            it.pop("applicants", None)
        if not it.get("capacity"):
            it.pop("capacity", None)

    radar = {
        "updated_at": NOW.strftime("%Y-%m-%dT%H:%M:%S+09:00"),
        "updated_at_kr": NOW.strftime("%Y-%m-%d %H:%M"),
        "generated_date": TODAY.isoformat(),
        "profile": {
            "birth_year": BIRTH_YEAR,
            "age": AGE,
            "interests": ["IT·가전", "생활용품", "청년·지원금"],
            "note": "택배(배송형) 제품 체험단 위주 · 맛집/방문형 제외",
        },
        "sources": sources,
        "errors": errors,
        "stats": {
            "total": len(items),
            "체험단": len(camp_items),
            "지원금": len(youth_items),
            "IT·가전": sum(1 for i in camp_items if i["category"] == "IT·가전"),
            "생활용품": sum(1 for i in camp_items if i["category"] == "생활용품"),
            "dday3": sum(1 for i in items if i.get("dday") is not None and 0 <= i["dday"] <= 3),
            "filtered_out": dropped,
        },
        "items": items,
    }
    return radar


def main():
    radar = build()
    with open("data/radar.json", "w", encoding="utf-8") as f:
        json.dump(radar, f, ensure_ascii=False, indent=1)
    st = radar["stats"]
    print(f"[OK] {radar['updated_at_kr']} · 체험단 {st['체험단']}건 / 지원금 {st['지원금']}건 "
          f"(IT·가전 {st['IT·가전']} · 생활용품 {st['생활용품']})")
    for s in radar["sources"]:
        print(f"  - {s['name']}: " + (f"{s['count']}건" if s["ok"] else f"실패 — {s.get('error','')}"))
    if st["total"] == 0:
        print("[FAIL] 수집된 항목이 없습니다.")
        sys.exit(1)


if __name__ == "__main__":
    main()
