#!/usr/bin/env python3
"""청주 톡톡 생활정보 대확충 (식당·카페·술집·마트·병의원·약국).

카카오맵 검색 API 로 청주 전역 동·읍·면별 후보를 모으고,
카카오맵 장소 상세(place-api panel3)에서 요일별 실제 영업시간을 읽어
data/places.json 에 합친다. 영업시간이 없으면 hours: null 로 두고 UI 는
'영업시간 확인' + 전화 버튼을 보여 준다.

사용:
  python3 scripts/cj_expand.py collect      # 후보 수집 → data/expand-pool.json
  python3 scripts/cj_expand.py select       # 동네·업종 쿼터로 선별 → data/expand-select.json
  python3 scripts/cj_expand.py enrich       # 장소 상세로 영업시간·전화 → data/expand-detail.json
  python3 scripts/cj_expand.py apply        # places.json 에 합치기 (+ meta.json)
"""
import argparse
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
POOL = os.path.join(DATA, "expand-pool.json")
SEL = os.path.join(DATA, "expand-select.json")
DETAIL = os.path.join(DATA, "expand-detail.json")
SEARCH = "https://search.map.kakao.com/mapsearch/map.daum"
PANEL = "https://place-api.map.kakao.com/places/panel3/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAYCHAR = {"월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat", "일": "sun"}

# 동네·읍·면 (검색어, 구) — 청주 4개 구 전역
AREAS = [
    # 상당구
    ("청주 성안동", "sangdang"), ("청주 성안길", "sangdang"), ("청주 중앙동", "sangdang"),
    ("청주 수동", "sangdang"), ("청주 우암동", "sangdang"), ("청주 탑대성동", "sangdang"),
    ("청주 금천동", "sangdang"), ("청주 영운동", "sangdang"), ("청주 용암동", "sangdang"),
    ("청주 용담동", "sangdang"), ("청주 명암동", "sangdang"), ("청주 문의면", "sangdang"),
    ("청주 미원면", "sangdang"), ("청주 낭성면", "sangdang"), ("청주 가덕면", "sangdang"),
    ("청주 남일면", "sangdang"),
    # 서원구
    ("청주 사직동", "seowon"), ("청주 사창동", "seowon"), ("청주 모충동", "seowon"),
    ("청주 수곡동", "seowon"), ("청주 분평동", "seowon"), ("청주 산남동", "seowon"),
    ("청주 개신동", "seowon"), ("청주 충북대", "seowon"), ("충북대 중문", "seowon"),
    ("청주 죽림동", "seowon"), ("청주 성화동", "seowon"), ("청주 남이면", "seowon"),
    ("청주 현도면", "seowon"),
    # 흥덕구
    ("청주 복대동", "heungdeok"), ("청주 하복대", "heungdeok"), ("청주 가경동", "heungdeok"),
    ("청주 가경터미널", "heungdeok"), ("청주 봉명동", "heungdeok"), ("청주 지웰시티", "heungdeok"),
    ("청주 송정동", "heungdeok"), ("청주 운천동", "heungdeok"), ("청주 신봉동", "heungdeok"),
    ("청주 강서동", "heungdeok"), ("청주 비하동", "heungdeok"), ("청주 석곡동", "heungdeok"),
    ("청주 오송읍", "heungdeok"), ("오송역", "heungdeok"), ("오송호수공원", "heungdeok"),
    ("오송생명단지", "heungdeok"), ("청주 강내면", "heungdeok"), ("청주 옥산면", "heungdeok"),
    # 청원구
    ("청주 내덕동", "cheongwon"), ("청주 청주대", "cheongwon"), ("청주 율량동", "cheongwon"),
    ("청주 사천동", "cheongwon"), ("청주 주성동", "cheongwon"), ("청주 오근장동", "cheongwon"),
    ("청주 오창읍", "cheongwon"), ("오창호수공원", "cheongwon"), ("오창과학단지", "cheongwon"),
    ("청주 내수읍", "cheongwon"), ("청주 북이면", "cheongwon"),
]

CAT_WORD = {"food": "맛집", "cafe": "카페", "bar": "술집"}

EXTRA_EAT = [
    ("청주 24시간 카페", "cafe"), ("청주 대형 카페", "cafe"), ("청주 베이커리 카페", "cafe"),
    ("청주 브런치 카페", "cafe"), ("청주 루프탑 카페", "cafe"), ("청주 애견동반 카페", "cafe"),
    ("청주 오전 카페", "cafe"),
    ("청주 국밥", "food"), ("청주 해장국", "food"), ("청주 순대국", "food"),
    ("청주 고기집", "food"), ("청주 곱창", "food"), ("청주 족발", "food"),
    ("청주 초밥", "food"), ("청주 횟집", "food"), ("청주 냉면", "food"),
    ("청주 쌀국수", "food"), ("청주 마라탕", "food"), ("청주 파스타", "food"),
    ("청주 한정식", "food"), ("청주 치킨", "food"), ("청주 분식", "food"),
    ("청주 이자카야", "bar"), ("청주 실내포차", "bar"), ("청주 호프", "bar"),
    ("청주 위스키바", "bar"), ("청주 칵테일바", "bar"), ("청주 심야 술집", "bar"),
]

MART_Q = [
    "이마트 청주", "홈플러스 청주", "롯데마트 청주", "청주 하나로마트", "오송 하나로마트",
    "오창 하나로마트", "남청주농협 하나로마트", "청주농협 하나로마트", "청주 식자재마트",
    "청주 노브랜드", "청주 이마트에브리데이", "청주 롯데슈퍼", "청주 대형마트",
] + [f"{a} 마트" for a, _ in AREAS]

MED_Q = ["청주 종합병원", "청주 응급실", "청주 소아과", "청주 이비인후과", "청주 내과",
         "청주 정형외과", "청주 치과", "청주 피부과", "청주 안과", "청주 한의원",
         "상당구 병원", "서원구 병원", "흥덕구 병원", "청원구 병원"]
PHARM_Q = ["청주 약국", "청주 24시 약국", "청주 심야약국",
           "상당구 약국", "서원구 약국", "흥덕구 약국", "청원구 약국",
           "오송 약국", "오창 약국"]

# 카테고리별 목표 수량 (기존 포함 총계)
TARGET = {"food": 320, "cafe": 140, "bar": 92, "mart": 112, "medical": 62, "pharmacy": 32}

BLACK = ("주차장", "주차타워", "정류장", "정류소", "주유소", "충전소", "공영주차", "입구", "출구",
         "화장실", "엘리베이터", "관리사무소", "경비실", "안내데스크", "매표소", "쉼터", "부스",
         "행사", "축제", "팝업", "박람회", "공사", "신축", "철거")
BAR_CATS = ("술집", "주점", "호프", "이자카야", "실내포차", "포차", "바", "맥주", "와인", "칵테일", "펍")
CAFE_CATS = ("카페", "베이커리", "디저트", "커피", "찻집", "제과")
SHOP_LIKE = ("편의점", "마트", "슈퍼", "부동산", "약국", "병원", "의원", "은행", "핸드폰",
             "휴대폰", "미용실", "네일", "피부관리", "노래방", "당구장", "PC방", "독서실",
             "스터디카페", "세탁", "철물")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def haversine(a_lat, a_lng, b_lat, b_lng):
    R = 6371000
    dlat = math.radians(b_lat - a_lat)
    dlng = math.radians(b_lng - a_lng)
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a_lat)) * math.cos(math.radians(b_lat)) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def get_json(url, referer, tries=3, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer,
                                               "Accept": "application/json,text/plain,*/*"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(1.2 * (i + 1))
    return None


def search(q):
    return get_json(SEARCH + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0"}),
                    "https://map.kakao.com/")


def panel(pid):
    return get_json(PANEL + str(pid), "https://place.map.kakao.com/")


def cat_of(c):
    d1 = c.get("cate_name_depth1") or ""
    d2 = c.get("cate_name_depth2") or ""
    d3 = c.get("cate_name_depth3") or ""
    last = c.get("last_cate_name") or ""
    if d1 == "음식점":
        if any(k in d2 or k in last for k in BAR_CATS):
            return "bar"
        if any(k in d2 or k in d3 or k in last for k in CAFE_CATS):
            return "cafe"
        return "food"
    if d1 == "가정,생활":
        if any(k in d2 or k in last for k in ("마트", "슈퍼", "편의점", "식자재", "하나로")):
            return "mart"
        return None
    if d1 == "의료,건강":
        if "약국" in d2 or "약국" in last:
            return "pharmacy"
        if any(k in d2 or k in last for k in ("병원", "의원", "치과", "한의원", "보건소", "클리닉")):
            return "medical"
        return None
    return None


def kind_of(cat, c):
    d2 = c.get("cate_name_depth2") or ""
    d3 = c.get("cate_name_depth3") or ""
    last = c.get("last_cate_name") or ""
    if cat == "cafe":
        if "베이커리" in (last + d3):
            return "베이커리"
        if "디저트" in (last + d3):
            return "디저트"
        return "카페"
    if cat == "bar":
        for k, v in (("이자카야", "이자카야"), ("포차", "포차"), ("호프", "호프·맥주"),
                     ("맥주", "호프·맥주"), ("와인", "와인바"), ("칵테일", "칵테일바"),
                     ("위스키", "위스키바"), ("바", "바"), ("주점", "술집"), ("술집", "술집")):
            if k in last or k in d3 or k in d2:
                return v
        return "술집"
    if cat == "mart":
        if "대형마트" in d2 or "대형마트" in last:
            return "대형마트"
        if "하나로" in last or "농협" in last:
            return "하나로마트"
        if "편의점" in d2 or "편의점" in last:
            return "편의점"
        if "식자재" in last:
            return "식자재마트"
        return "슈퍼마켓"
    if cat == "medical":
        return "병원" if "병원" in d2 else "의원"
    if cat == "pharmacy":
        return "약국"
    # food
    pick = last or d3 or d2
    m = {
        "한식": "한식", "양식": "양식", "일식": "일식", "중식": "중식", "분식": "분식",
        "치킨": "치킨", "고기": "고기·구이", "구이": "고기·구이", "삼겹살": "고기·구이",
        "국밥": "국밥·해장", "해장국": "국밥·해장", "순대": "국밥·해장", "감자탕": "국밥·해장",
        "곱창": "곱창", "족발": "족발·보쌈", "보쌈": "족발·보쌈", "닭발": "닭발",
        "회": "회·해산물", "해산물": "회·해산물", "초밥": "초밥", "냉면": "냉면",
        "쌀국수": "쌀국수", "파스타": "파스타", "이탈리아": "파스타", "피자": "피자",
        "패스트푸드": "패스트푸드", "햄버거": "패스트푸드", "돈가스": "돈가스",
        "마라": "마라탕", "탕": "탕·찜", "찜": "탕·찜", "백반": "백반·정식",
        "한정식": "한정식", "뷔페": "뷔페", "부대": "부대찌개", "찌개": "찌개",
        "칼국수": "칼국수", "국수": "국수", "떡볶이": "분식", "김밥": "분식",
        "샤브": "샤브샤브", "스시": "초밥", "인도": "인도음식", "베트남": "쌀국수",
        "태국": "태국음식", "중국": "중식", "일본": "일식",
    }
    for k, v in m.items():
        if k in pick:
            return v
    return "맛집"


def phone_norm(p):
    if not p:
        return ""
    p = str(p).strip()
    if p.startswith("+82"):
        d = "0" + re.sub(r"[^0-9]", "", p[3:])
        if len(d) == 12:
            return f"{d[:4]}-{d[4:8]}-{d[8:]}"
        if len(d) == 11:
            return f"{d[:3]}-{d[3:7]}-{d[7:]}"
        if len(d) == 10:
            return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    if re.fullmatch(r"\d{2,4}-\d{3,4}-\d{4}", p):
        return p
    return p


DONG2GU = {
    "성안동": "sangdang", "중앙동": "sangdang", "수동": "sangdang", "우암동": "sangdang",
    "탑대성동": "sangdang", "금천동": "sangdang", "영운동": "sangdang", "용암동": "sangdang",
    "용담동": "sangdang", "명암동": "sangdang", "문의면": "sangdang", "미원면": "sangdang",
    "낭성면": "sangdang", "가덕면": "sangdang", "남일면": "sangdang",
    "사직동": "seowon", "사창동": "seowon", "모충동": "seowon", "수곡동": "seowon",
    "분평동": "seowon", "산남동": "seowon", "개신동": "seowon", "죽림동": "seowon",
    "성화동": "seowon", "남이면": "seowon", "현도면": "seowon",
    "복대동": "heungdeok", "가경동": "heungdeok", "봉명동": "heungdeok", "강서동": "heungdeok",
    "비하동": "heungdeok", "송정동": "heungdeok", "석곡동": "heungdeok", "오송읍": "heungdeok",
    "강내면": "heungdeok", "옥산면": "heungdeok", "운천동": "heungdeok", "신봉동": "heungdeok",
    "내덕동": "cheongwon", "율량동": "cheongwon", "주성동": "cheongwon", "오근장동": "cheongwon",
    "오창읍": "cheongwon", "내수읍": "cheongwon", "북이면": "cheongwon", "사천동": "cheongwon",
}


def region_of(addr):
    for gu, key in (("상당구", "sangdang"), ("서원구", "seowon"),
                    ("흥덕구", "heungdeok"), ("청원구", "cheongwon")):
        if gu in addr:
            return key
    for dong, key in DONG2GU.items():
        if dong in addr:
            return key
    return None


def dong_of(addr):
    m = re.search(r"([가-힣]{2,6}(?:동|읍|면))(?:\s|\d|$)", addr or "")
    return m.group(1) if m else ""


def is_cheongju(addr):
    a = (addr or "").replace("충청북도", "충북")
    return a.startswith("충북 청주시") or a.startswith("충북청주시")


def existing_rows():
    doc = json.load(open(os.path.join(DATA, "places.json"), encoding="utf-8"))
    return [(p["name"], norm(p["name"]), p["lat"], p["lng"], p["cat"], p.get("kakaoId")) for p in doc["items"]]


def dup_in_rows(name, lat, lng, cat, rows):
    n = norm(name)
    for en, enn, elat, elng, ecat, ekid in rows:
        d = haversine(lat, lng, elat, elng)
        if d <= 900 and (n == enn or (len(n) >= 4 and (n in enn or enn in n))):
            return en
        if d <= 90 and ecat == cat:
            return en
    return None


# ── 1. 수집 ─────────────────────────────────────────────
def collect():
    pool = {}
    if os.path.exists(POOL):
        pool = json.load(open(POOL, encoding="utf-8"))
    seen_rows = existing_rows()
    seen = set()
    queries = [(f"{a} {CAT_WORD[k]}", k) for a, _ in AREAS for k in ("food", "cafe", "bar")]
    queries += [(q, k) for q, k in EXTRA_EAT]
    queries += [(q, "mart") for q in MART_Q]
    queries += [(q, "medical") for q in MED_Q]
    queries += [(q, "pharmacy") for q in PHARM_Q]

    for i, (q, want) in enumerate(queries, 1):
        if "queries" in pool and q in pool["queries"]:
            continue
        data = search(q)
        got = []
        for c in (data or {}).get("place") or []:
            try:
                lat, lng = float(c["lat"]), float(c["lon"])
            except (KeyError, TypeError, ValueError):
                continue
            name = (c.get("name") or "").strip()
            if not name or any(b in name for b in BLACK):
                continue
            cat = cat_of(c)
            if cat != want:
                continue
            addr = c.get("new_address") or ""
            if not is_cheongju(addr):
                continue
            kid = str(c.get("confirmid") or "")
            if not kid or kid in seen:
                continue
            if dup_in_rows(name, lat, lng, cat, seen_rows):
                continue
            rating = c.get("rating_average")
            try:
                rating = round(float(rating), 1) if rating and float(rating) > 0 else None
            except (TypeError, ValueError):
                rating = None
            votes = c.get("rating_count")
            reviews = c.get("reviewCount")
            if rating and not (str(votes).isdigit() or str(reviews).isdigit()):
                rating = None
            got.append({
                "id": kid, "name": name, "cat": cat, "query": q,
                "area": q.rsplit(" ", 1)[0], "gu": region_of(addr),
                "addr": addr, "jibun": c.get("address") or "",
                "phone": phone_norm(c.get("tel")),
                "lat": round(lat, 6), "lng": round(lng, 6),
                "rating": rating,
                "ratingVotes": int(votes) if str(votes).isdigit() else None,
                "reviewCount": int(reviews) if str(reviews).isdigit() else None,
                "cate": " > ".join(x for x in [c.get("cate_name_depth1"), c.get("cate_name_depth2"),
                                               c.get("cate_name_depth3"), c.get("last_cate_name")] if x),
                "kind": kind_of(cat, c),
            })
            seen.add(kid)
        pool.setdefault("queries", {})[q] = got
        if i % 10 == 0 or i == len(queries):
            json.dump(pool, open(POOL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"[{i}/{len(queries)}] {q:<22} {want:<8} +{len(got):<3} 누적 "
              f"{sum(len(v) for v in pool['queries'].values())}")
        time.sleep(0.35)
    json.dump(pool, open(POOL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장", POOL)


# ── 2. 선별 ─────────────────────────────────────────────
def score(c):
    s = 0
    if c.get("rating"):
        s += 500 + min(c["reviewCount"] or 0, 400) * 0.4
    if c.get("phone"):
        s += 120
    if (c.get("reviewCount") or 0) > 0:
        s += 30
    if c.get("cat") == "mart":
        if c.get("kind") in ("대형마트", "하나로마트", "식자재마트"):
            s += 900
        elif c.get("kind") == "편의점":
            s -= 350
    return s


def select():
    pool = json.load(open(POOL, encoding="utf-8"))
    cand = {}
    for q, rows in pool["queries"].items():
        for c in rows:
            cand.setdefault(c["id"], c)
    by_cat = {}
    for c in cand.values():
        by_cat.setdefault(c["cat"], []).append(c)
    existing = json.load(open(os.path.join(DATA, "places.json"), encoding="utf-8"))["items"]
    ex_cnt = {}
    for p in existing:
        ex_cnt[p["cat"]] = ex_cnt.get(p["cat"], 0) + 1

    chosen = []
    for cat, target in TARGET.items():
        need = max(0, target - ex_cnt.get(cat, 0))
        items = sorted(by_cat.get(cat, []), key=score, reverse=True)
        # 편의점 개수 제한
        pick, area_n = [], {}
        cap_convenience = 34
        conv = 0
        # 1차: 동네·업종 쿼터 (전 지역 고르게)
        per_area = {"food": 7, "cafe": 3, "bar": 2, "mart": 2, "medical": 1, "pharmacy": 1}[cat]
        for c in items:
            a = c["area"]
            n = area_n.get(a, 0)
            if n >= per_area:
                continue
            if c["cat"] in ("food", "cafe", "bar") and not c.get("phone"):
                continue
            if c["cat"] == "mart" and c.get("kind") == "편의점":
                if conv >= cap_convenience:
                    continue
                conv += 1
            pick.append(c)
            area_n[a] = n + 1
            if len(pick) >= need:
                break
        # 2차: 쿼터로 못 채우면 점수순으로
        if len(pick) < need:
            got = {c["id"] for c in pick}
            for c in items:
                if c["id"] in got:
                    continue
                if c["cat"] in ("food", "cafe", "bar") and not c.get("phone"):
                    continue
                if c["cat"] == "mart" and c.get("kind") == "편의점" and conv >= cap_convenience:
                    continue
                if c["cat"] == "mart" and c.get("kind") == "편의점":
                    conv += 1
                pick.append(c)
                if len(pick) >= need:
                    break
        chosen += pick
        print(f"  {cat:<9} 기존 {ex_cnt.get(cat,0):<3} + 신규 {len(pick):<4} = {ex_cnt.get(cat,0)+len(pick)}")
    json.dump({"items": chosen}, open(SEL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("선별", len(chosen), "→", SEL)


# ── 3. 상세(영업시간) ────────────────────────────────────
def parse_hours(oh):
    if not oh:
        return None, False, ""
    wt = oh.get("week_from_today") or {}
    periods = wt.get("week_periods") or []
    per, always, note = {}, False, ""
    add = oh.get("headline_addition") or {}
    if add.get("days_off_desc"):
        note = str(add["days_off_desc"])
    for p in periods:
        for d in p.get("days") or []:
            desc = d.get("day_of_the_week_desc") or ""
            day = DAYCHAR.get(desc[:1])
            if not day:
                continue
            on = d.get("on_days")
            if not on:
                per[day] = []
                continue
            rng = str(on.get("start_end_time_desc") or "")
            if "24시간" in rng or "00:00 ~ 24:00" in rng:
                always = True
                per[day] = []
                continue
            times = re.findall(r"(\d{1,2}:\d{2})", rng)
            if len(times) >= 4:
                per[day] = [times[0], times[-1], times[1], times[2]]
            elif len(times) >= 2:
                per[day] = [times[0], times[1]]
            else:
                per[day] = []
    if always:
        return None, True, note
    if len([d for d in per]) < 5:
        return None, False, note
    for d in DAYS:
        per.setdefault(d, [])
    if all(not v for v in per.values()):
        return None, False, note
    return {d: per[d] for d in DAYS}, False, note


DAYKR = {"mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토", "sun": "일"}


def hours_text(h, always):
    if always:
        return "24시간"
    if not h:
        return ""

    def rng(v):
        return f"{v[0]}~{v[1]}"
    opened = [d for d in DAYS if h[d]]
    closed = [d for d in DAYS if not h[d]]
    if not opened:
        return "휴무"
    uniq = {rng(h[d]) for d in opened}
    if len(uniq) == 1:
        r = rng(h[opened[0]])
        if not closed:
            return "매일 " + r
        if set(closed) <= {"sat", "sun"}:
            return f"평일 {r}, 주말 휴무"
        if closed == ["sun"]:
            return f"월~토 {r}"
        if closed == ["sat"]:
            return f"일요일 제외 {r}"
        names = "·".join(DAYKR[d] for d in closed)
        if len(closed) <= 2:
            return f"{r} · {names} 휴무"
        return f"{r} · {names} 휴무"
    wd = {rng(h[d]) for d in ["mon", "tue", "wed", "thu", "fri"] if h[d]}
    we = {rng(h[d]) for d in ["sat", "sun"] if h[d]}
    parts = []
    if wd:
        parts.append(("평일 " + sorted(wd)[0]) if len(wd) == 1 else "평일 " + "·".join(sorted(wd)))
    if we:
        parts.append(("주말 " + sorted(we)[0]) if len(we) == 1 else "주말 " + "·".join(sorted(we)))
    elif closed:
        parts.append("주말 휴무")
    if any(d not in ("sat", "sun") for d in closed) and len(closed) <= 2:
        names = "·".join(DAYKR[d] for d in closed)
        parts.append(f"{names} 휴무")
    return ", ".join(parts)


def enrich():
    sel = json.load(open(SEL, encoding="utf-8"))["items"]
    out = {}
    if os.path.exists(DETAIL):
        out = json.load(open(DETAIL, encoding="utf-8"))

    def work(c):
        d = panel(c["id"])
        if not isinstance(d, dict) or d.get("__error__"):
            return c["id"], {"ok": False}
        summ = d.get("summary") or {}
        addr = (summ.get("address") or {})
        hours, always, note = parse_hours(d.get("open_hours"))
        phone = c.get("phone") or phone_norm(summ.get("phone") or summ.get("contact") or "")
        return c["id"], {
            "ok": True,
            "road": addr.get("road") or "",
            "jibun": addr.get("jibun") or "",
            "phone": phone,
            "hours": hours, "always": always, "note": note,
            "status": summ.get("status"),
        }

    todo = [c for c in sel if c["id"] not in out or not out[c["id"]].get("ok")]
    print("상세 조회", len(todo), "/", len(sel))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, (kid, r) in enumerate(ex.map(work, todo), 1):
            out[kid] = r
            if i % 50 == 0:
                json.dump(out, open(DETAIL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print(f"  {i}/{len(todo)} · {round(time.time()-t0)}s")
    json.dump(out, open(DETAIL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    okh = sum(1 for r in out.values() if r.get("hours") or r.get("always"))
    print(f"저장 {DETAIL} · 영업시간 확인 {okh}/{len(out)}")


# ── 4. 반영 ─────────────────────────────────────────────
def slugify(name, used):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-").lower()[:40] or "place"
    base, i = s, 2
    while s in used:
        s = f"{base}-{i}"
        i += 1
    used.add(s)
    return s


def make_item(c, d, used):
    addr = (d.get("road") or c["addr"] or "").strip()
    addr = re.sub(r"\s+", " ", addr)
    hours, always, note = d.get("hours"), bool(d.get("always")), d.get("note") or ""
    kind = c["kind"]
    dong = dong_of(addr)
    region = region_of(addr) or c.get("gu") or "heungdeok"
    always = bool(always)
    tags = [kind]
    if dong:
        tags.append(dong)
    if always:
        tags.append("24시간")
    elif hours and any(v and v[1] <= v[0] for v in hours.values()):
        tags.append("심야")
    if hours and not any(hours[d2] for d2 in ("sat", "sun")):
        tags.append("주말휴무")
    if c["cat"] == "cafe" and hours:
        if any(hours[k2] and hours[k2][0] <= "08:30" for k2 in ("mon", "tue", "wed", "thu", "fri")):
            tags.append("아침")
    desc_bits = [addr]
    hsum = hours_text(hours, always)
    if hsum:
        desc_bits.append(hsum)
    phone = d.get("phone") or c.get("phone") or ""
    if phone:
        desc_bits.append("전화 " + phone)
    try:
        lat = float(d.get("lat") or c["lat"])
        lng = float(d.get("lng") or c["lng"])
    except (TypeError, ValueError):
        lat, lng = c["lat"], c["lng"]
    item = {
        "id": slugify(c["name"], used),
        "name": c["name"],
        "cat": c["cat"],
        "sub": " · ".join([x for x in [dong, kind] if x]) if c["cat"] != "mart" else (dong or "마트·편의점"),
        "region": region,
        "addr": addr,
        "phone": phone,
        "lat": round(lat, 6),
        "lng": round(lng, 6),
        "map": "https://www.google.com/maps/search/?api=1&query="
               + urllib.parse.quote(f"{c['name']} {addr}"),
        "hours": hours,
        "always": always,
        "hoursNote": note,
        "tags": tags[:6],
        "desc": " · ".join(desc_bits),
        "emergency": False,
        "free": False,
        "pick": False,
        "rating": c.get("rating"),
        "ratingCount": (c.get("reviewCount") if c.get("reviewCount") is not None else c.get("ratingVotes")) if c.get("rating") else None,
        "ratingVotes": c.get("ratingVotes") if c.get("rating") else None,
        "ratingSource": "kakao" if c.get("rating") else None,
        "kakaoId": c["id"],
    }
    if c["cat"] == "medical" and "종합병원" in (c.get("cate") or ""):
        item["sub"] = "종합병원" + (f" · {dong}" if dong else "")
    if c["cat"] == "mart" and not item["sub"]:
        item["sub"] = "마트·편의점"
    return item


def apply():
    places_path = os.path.join(DATA, "places.json")
    doc = json.load(open(places_path, encoding="utf-8"))
    items = doc["items"]
    sel = json.load(open(SEL, encoding="utf-8"))["items"]
    det = json.load(open(DETAIL, encoding="utf-8"))
    used = {p["id"] for p in items}
    have = {(p.get("kakaoId") or ""): p for p in items if p.get("kakaoId")}
    added, skipped, refreshed = [], [], 0
    for c in sel:
        d = det.get(c["id"]) or {}
        if not d.get("ok"):
            skipped.append(c["name"])
            continue
        if d.get("status") and d["status"] != "Y":
            skipped.append(c["name"] + " (휴업)")
            continue
        if c["id"] in have:  # 이미 있는 가게는 영업시간만 새로 고침
            p = have[c["id"]]
            p["hours"], p["always"] = d.get("hours"), bool(d.get("always"))
            if d.get("note"):
                p["hoursNote"] = d["note"]
            refreshed += 1
            continue
        if c["cat"] in ("food", "cafe", "bar") and not (d.get("phone") or c.get("phone")):
            skipped.append(c["name"] + " (전화없음)")
            continue
        it = make_item(c, d, used)
        items.append(it)
        added.append(it)
    # 기존 가게 영업시간 새로 고침 (상세 수집분 중 기존 id)
    for p in items:
        kid = p.get("kakaoId")
        if kid and kid in det and det[kid].get("ok") and kid not in {a["kakaoId"] for a in added}:
            d = det[kid]
            if d.get("hours") is not None or d.get("always"):
                p["hours"], p["always"] = d.get("hours"), bool(d.get("always"))
                if d.get("note"):
                    p["hoursNote"] = d["note"]
    cat_cnt = {}
    for p in items:
        cat_cnt[p["cat"]] = cat_cnt.get(p["cat"], 0) + 1
    doc["items"] = items
    doc["updated"] = "2026-12-03"
    json.dump(doc, open(places_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("추가", len(added), "· 갱신", refreshed, "· 건너뜀", len(skipped), skipped[:10])
    print("전체", len(items), cat_cnt)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("collect", "select", "enrich", "apply"))
    a = ap.parse_args()
    {"collect": collect, "select": select, "enrich": enrich, "apply": apply}[a.cmd]()
