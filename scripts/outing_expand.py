#!/usr/bin/env python3
"""청주 톡톡 — 전국 아이랑·나들이(outg) 대확충.

카카오맵 검색으로 시·도별 아이랑 명소 후보를 모으고,
카카오맵 장소 상세(place-api panel3)로 주소·좌표·전화·운영시간·별점·
영업상태(status=Y)·시설정보를 확인해 data/outing.json 에 합친다.

사용:
  python3 scripts/outing_expand.py collect    # 후보 수집 → data/outing/pool.json
  python3 scripts/outing_expand.py select     # 시·도 쿼터로 선별 → data/outing/selected.json
  python3 scripts/outing_expand.py enrich     # 장소 상세 → data/outing/detail.json
  python3 scripts/outing_expand.py apply      # outing.json 병합 (+ meta.json)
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
ODIR = os.path.join(DATA, "outing")
POOL = os.path.join(ODIR, "pool.json")
SEL = os.path.join(ODIR, "selected.json")
DETAIL = os.path.join(ODIR, "detail.json")
OUTING = os.path.join(DATA, "outing.json")
META = os.path.join(DATA, "meta.json")

sys.path.insert(0, os.path.join(BASE, "scripts"))
import cj_expand as C  # noqa: E402  (search/panel/get_json 공용)

SEARCH, PANEL, get_json = C.SEARCH, C.PANEL, C.get_json
UA = C.UA
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAYCHAR = C.DAYCHAR

PROV_NAME = {
    "seoul": "서울", "gyeonggi": "경기", "incheon": "인천", "chungbuk": "충북", "chungnam": "충남",
    "daejeon": "대전", "sejong": "세종", "gangwon": "강원", "jeonbuk": "전북", "jeonnam": "전남",
    "gwangju": "광주", "gyeongbuk": "경북", "daegu": "대구", "gyeongnam": "경남", "busan": "부산",
    "ulsan": "울산", "jeju": "제주",
}
PROV_ORDER = ["seoul", "gyeonggi", "incheon", "chungbuk", "chungnam", "daejeon", "sejong", "gangwon",
              "jeonbuk", "jeonnam", "gwangju", "gyeongbuk", "daegu", "gyeongnam", "busan", "ulsan", "jeju"]

AREAS = {
    "seoul": ["서울 강남", "서울 잠실", "서울 용산", "서울 종로", "서울 광진", "서울 마포", "서울 서초",
              "서울 송파", "서울 노원", "서울 강서", "서울 영등포", "서울 성동", "서울 강북", "서울 도봉",
              "서울 관악", "서울 동대문", "서울 은평", "서울 중랑"],
    "gyeonggi": ["수원", "성남", "고양", "용인", "부천", "안산", "안양", "남양주", "화성", "파주", "김포",
                 "광명", "하남", "구리", "이천", "여주", "양평", "가평", "포천", "안성", "평택", "시흥",
                 "오산", "의정부"],
    "incheon": ["인천 송도", "인천 월미도", "인천 강화", "인천 영종도", "인천 남동구", "인천 부평",
                "인천 계양", "인천 서구", "인천 미추홀"],
    "chungbuk": ["충북 충주", "충북 제천", "충북 단양", "충북 보은", "충북 옥천", "충북 영동", "충북 괴산",
                 "충북 음성", "충북 진천", "충북 증평"],
    "chungnam": ["천안", "아산", "서산", "태안", "공주", "부여", "보령", "논산", "당진", "홍성", "예산",
                 "금산", "서천", "청양"],
    "daejeon": ["대전 유성", "대전 서구", "대전 중구", "대전 동구", "대전 대덕"],
    "sejong": ["세종", "세종 조치원", "세종 호수공원", "세종 중앙공원", "세종 금강", "세종 전동면",
               "세종 연서면"],
    "gangwon": ["춘천", "원주", "강릉", "속초", "평창", "홍천", "인제", "태백", "삼척", "동해", "영월",
                "정선", "화천", "양양", "고성", "철원", "횡성"],
    "jeonbuk": ["전주", "군산", "익산", "남원", "완주", "무주", "진안", "임실", "순창", "정읍", "김제",
                "부안", "고창"],
    "jeonnam": ["목포", "여수", "순천", "담양", "보성", "구례", "해남", "강진", "장흥", "영암", "화순",
                "곡성", "나주", "완도", "진도"],
    "gwangju": ["광주 동구", "광주 서구", "광주 북구", "광주 광산구", "광주 남구", "광주 상무지구",
                "광주 풍암", "광주 첨단", "광주 충장로", "광주 우치공원"],
    "gyeongbuk": ["경주", "안동", "포항", "구미", "김천", "영주", "문경", "청송", "영양", "울진", "봉화",
                  "상주", "예천", "성주", "고령"],
    "daegu": ["대구 수성구", "대구 달서구", "대구 중구", "대구 동구", "대구 북구", "대구 달성"],
    "gyeongnam": ["창원", "진주", "통영", "거제", "남해", "하동", "산청", "함양", "거창", "김해", "밀양",
                  "양산", "사천", "고성", "합천"],
    "busan": ["부산 해운대", "부산 기장", "부산 부산진", "부산 동래", "부산 사상", "부산 강서", "부산 영도",
              "부산 수영", "부산 남구", "부산 금정"],
    "ulsan": ["울산 울주", "울산 태화강", "울산 장생포", "울산 간절곶", "울산 중구", "울산 남구"],
    "jeju": ["제주시", "서귀포", "제주 애월", "제주 성산", "제주 한림", "제주 중문", "제주 조천",
             "제주 구좌", "제주 표선", "제주 안덕", "제주 대정"],
}

KEYWORDS = ["아이랑 갈만한곳", "어린이박물관", "과학관", "동물원", "아쿠아리움", "수목원", "식물원",
            "테마파크", "놀이공원", "자연휴양림", "체험농장", "목장", "케이블카", "전망대", "워터파크",
            "키즈카페", "공룡", "레일바이크", "어린이대공원", "어린이회관", "박물관", "미술관", "캠핑장",
            "수영장", "눈썰매장", "동굴", "별빛", "어린이놀이터"]

# 아이랑·나들이로 볼 카카오 카테고리(마지막 분류명)
CAT_ALLOW = {
    "동물원", "수목원", "식물원", "테마파크", "놀이공원", "유원지", "아쿠아리움", "수족관", "과학관",
    "박물관", "미술관", "기념관", "전시관", "자연휴양림", "휴양림", "케이블카", "삭도", "전망대", "워터파크",
    "목장", "체험농장", "농촌체험", "키즈카페", "공원", "해수욕장", "캠핑장", "레일바이크", "스키장",
    "계곡", "동굴", "생태공원", "놀이터", "어린이놀이터", "체험관", "산림욕장", "치유의숲", "천문대",
    "관광,명소", "놀이공원", "어린이공원", "국립공원", "자연공원", "유람선", "해양관광", "양떼목장",
}
# 검색 결과 중 시설이 아닌 것 / 아이랑과 거리가 먼 것
BLACK = ("주차장", "주차타워", "공영주차", "정류장", "정류소", "주유소", "충전소", "화장실", "입구",
         "출구", "매표소", "안내소", "안내데스크", "관리사무소", "경비실", "쉼터", "부스", "기념품",
         "판매점", "매장", "식당", "국밥", "카페", "커피", "베이커리", "펜션", "호텔", "모텔", "리조트",
         "콘도", "캠핑용품", "편의점", "마트", "약국", "병원", "의원", "유치원", "어린이집", "학교",
         "교회", "성당", "절", "사찰", "아파트", "빌라", "오피스텔", "부동산", "공인중개", "은행",
         "우체국", "주민센터", "행정복지센터", "도서관", "독서실", "스터디", "노래방", "PC방", "당구장",
         "헬스", "요가", "필라테스", "미용실", "네일", "피부", "안경", "문구", "완구", "장난감", "의류",
         "신발", "꽃집", "세탁", "철물", "정육", "수산", "청과", "반찬", "떡집", "빵집", "제과")
TYPE_WORD = [
    ("동물원", "동물원"), ("실내동물원", "동물원"), ("수목원", "수목원"), ("식물원", "식물원"), ("아쿠아리움", "아쿠아리움"),
    ("수족관", "아쿠아리움"), ("과학관", "과학관"), ("천문대", "천문대"), ("미술관", "미술관"),
    ("박물관", "박물관"), ("기념관", "기념관"), ("전시관", "전시관"), ("테마파크", "테마파크"),
    ("놀이공원", "놀이공원"), ("유원지", "놀이공원"), ("워터파크", "워터파크"), ("워터테마파크", "워터파크"),
    ("물놀이장", "물놀이장"), ("수영장", "물놀이장"), ("플레이타임", "키즈파크"), ("자연휴양림", "자연휴양림"),
    ("휴양림", "자연휴양림"), ("케이블카", "케이블카"), ("삭도", "케이블카"), ("전망대", "전망대"),
    ("목장", "목장·체험농장"), ("체험농장", "목장·체험농장"), ("농촌교육", "목장·체험농장"),
    ("농촌체험", "목장·체험농장"), ("키즈카페", "키즈파크"), ("레일바이크", "레일바이크"),
    ("스키장", "스키장"), ("캠핑장", "캠핑장"), ("해수욕장", "해수욕장"), ("생태공원", "생태공원"),
    ("공원", "공원"), ("계곡", "계곡·자연"), ("동굴", "동굴"), ("놀이터", "놀이터"), ("체험관", "체험관"),
    ("산림욕장", "숲·휴양"), ("치유의숲", "숲·휴양"), ("유람선", "유람선"),
]
FEATURE = {
    "동물원": "아이와 반나절", "수목원": "산책·정원", "식물원": "온실·정원", "아쿠아리움": "실내 관람",
    "과학관": "체험 위주", "천문대": "별 보기", "미술관": "실내 관람", "박물관": "실내 관람",
    "기념관": "실내 관람", "전시관": "실내 관람", "테마파크": "놀이기구", "놀이공원": "놀이기구",
    "워터파크": "물놀이", "자연휴양림": "숲·휴양", "케이블카": "전망", "전망대": "전망",
    "목장·체험농장": "체험·목장", "키즈파크": "실내 놀이", "물놀이장": "여름 물놀이", "레일바이크": "체험", "스키장": "겨울 스키",
    "캠핑장": "캠핑", "해수욕장": "바다·모래사장", "생태공원": "산책·생태", "공원": "산책·피크닉",
    "계곡·자연": "물놀이·산책", "동굴": "신비 체험", "놀이터": "무료 놀이", "체험관": "체험",
    "숲·휴양": "숲 체험", "유람선": "배 타기",
}


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def haversine(a_lat, a_lng, b_lat, b_lng):
    R = 6371000
    dlat = math.radians(b_lat - a_lat)
    dlng = math.radians(b_lng - a_lng)
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a_lat)) * math.cos(math.radians(b_lat)) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def search(q):
    return get_json(SEARCH + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0"}),
                    "https://map.kakao.com/")


def panel(pid):
    return C.panel(pid)


def province_of(addr):
    a = addr or ""
    if a.startswith("서울"):
        return "seoul"
    if a.startswith("경기"):
        return "gyeonggi"
    if a.startswith("인천"):
        return "incheon"
    if a.startswith("충북") or a.startswith("충청북도"):
        return "cheongju" if "청주" in a else "chungbuk"
    if a.startswith("충남") or a.startswith("충청남도"):
        return "chungnam"
    if a.startswith("대전"):
        return "daejeon"
    if a.startswith("세종"):
        return "sejong"
    if a.startswith("강원"):
        return "gangwon"
    if a.startswith("전북") or a.startswith("전라북도"):
        return "jeonbuk"
    if a.startswith("전남") or a.startswith("전라남도"):
        toks = a.split()
        if a.startswith("전남광주통합") and len(toks) > 1 and toks[1].endswith("구"):
            return "gwangju"
        return "jeonnam"
    if a.startswith("광주"):
        return "gwangju"
    if a.startswith("경북") or a.startswith("경상북도"):
        return "gyeongbuk"
    if a.startswith("대구"):
        return "daegu"
    if a.startswith("경남") or a.startswith("경상남도"):
        return "gyeongnam"
    if a.startswith("부산"):
        return "busan"
    if a.startswith("울산"):
        return "ulsan"
    if a.startswith("제주"):
        return "jeju"
    return None


def area_of(addr):
    a = (addr or "").split()
    if len(a) < 2:
        return ""
    t = a[1]
    if t.endswith(("구", "시", "군")) and len(t) >= 3:
        return t[:-1]
    return t


def type_of(c):
    txt = " ".join(str(c.get(k) or "") for k in ("last_cate_name", "cate_name_depth3", "cate_name_depth2", "name"))
    for key, word in TYPE_WORD:
        if key in txt:
            return word
    return None


def accepted(c):
    name = c.get("name") or ""
    cat = c.get("last_cate_name") or ""
    d1 = c.get("cate_name_depth1") or ""
    if any(b in name for b in BLACK):
        return False
    if any(x in name for x in ("휴게소", "졸음쉼터", "전망 좋은 카페")):
        return False
    if cat not in CAT_ALLOW and type_of(c) is None:
        return False
    if d1 in ("음식점", "의료,건강", "금융,보험", "부동산"):
        return False
    return type_of(c) is not None


def collect():
    os.makedirs(ODIR, exist_ok=True)
    queries = []
    for p in PROV_ORDER:
        pn = PROV_NAME[p]
        for kw in KEYWORDS:
            queries.append(f"{pn} {kw}")
        for a in AREAS[p]:
            queries.append(f"{a} 아이랑 갈만한곳")
            queries.append(f"{a} 가볼만한곳")
    queries = list(dict.fromkeys(queries))
    pool, seen = {}, {}
    if os.path.exists(POOL):
        prev = json.load(open(POOL, encoding="utf-8"))
        pool = prev.get("items") or {}
        seen = prev.get("queries") or {}
        if isinstance(pool, dict) and "items" in pool:
            pool = pool["items"]
    todo = [q for q in queries if q not in seen]
    print(f"검색 쿼리 {len(todo)}개 (완료 {len(seen)}개)")

    def work(q):
        r = search(q)
        if not isinstance(r, dict) or r.get("__error__"):
            return q, None
        return q, (r.get("place") or [])

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, (q, pl) in enumerate(ex.map(work, todo), 1):
            seen[q] = 1
            if not pl:
                continue
            for c in pl:
                pid = str(c.get("confirmid") or "")
                if not pid:
                    continue
                rec = pool.get(pid)
                if rec:
                    rec["hits"] = rec.get("hits", 0) + 1
                    continue
                addr = c.get("new_address") or c.get("address") or ""
                pool[pid] = {
                    "id": pid, "name": c.get("name") or "", "addr": addr,
                    "lat": c.get("lat"), "lng": c.get("lon"), "phone": c.get("tel") or "",
                    "reviewCount": c.get("reviewCount") or 0,
                    "cat1": c.get("cate_name_depth1") or "", "cat2": c.get("cate_name_depth2") or "",
                    "cat3": c.get("cate_name_depth3") or "", "last": c.get("last_cate_name") or "",
                    "homepage": c.get("homepage") or "", "q": q, "hits": 1,
                }
            if i % 50 == 0:
                json.dump({"queries": seen, "items": pool}, open(POOL, "w", encoding="utf-8"),
                          ensure_ascii=False)
                print(f"  {i}/{len(todo)} · 후보 {len(pool)} · {round(time.time()-t0)}s")
    json.dump({"queries": seen, "items": pool}, open(POOL, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"후보 {len(pool)}곳 → {POOL} · {round(time.time()-t0)}s")


def load_pool():
    d = json.load(open(POOL, encoding="utf-8"))
    return d["items"]


def select():
    pool = load_pool()
    kept = []
    for pid, c in pool.items():
        c = dict(c)
        c["prov"] = province_of(c["addr"])
        if not c["prov"]:
            continue
        if not accepted(c):
            continue
        c["type"] = type_of(c)
        kept.append(c)
    # 같은 시·도에서 이름이 같은 곳은 후기 많은 쪽만
    best = {}
    for c in kept:
        key = (c["prov"], norm(c["name"]))
        if key not in best or c["reviewCount"] > best[key]["reviewCount"]:
            best[key] = c
    kept = list(best.values())
    # 같은 시·도·유형이 너무 많지 않게 정렬(후기 많은 순) 후 유형 캡 적용은 apply 단계에서
    kept.sort(key=lambda c: -c["reviewCount"])
    by = {}
    for c in kept:
        by.setdefault(c["prov"], []).append(c)
    picked = []
    quota = {"seoul": 70, "gyeonggi": 70, "cheongju": 35}
    for p in ["cheongju"] + PROV_ORDER:
        lst = by.get(p, [])
        cap = quota.get(p, 55)
        # 유형 1차 캡 18, 그래도 부족하면 캡 완화
        for limit in (18, 30, 999):
            out, cnt = [], {}
            for c in lst:
                t = c["type"]
                if cnt.get(t, 0) >= limit:
                    continue
                cnt[t] = cnt.get(t, 0) + 1
                out.append(c)
                if len(out) >= cap:
                    break
            if len(out) >= min(cap, 24):
                break
        picked += out
        types = {}
        for c in out:
            types[c["type"]] = types.get(c["type"], 0) + 1
        print(f"  {PROV_NAME.get(p, p):<3} 후보 {len(lst):<5} → {len(out):<3} {dict(sorted(types.items(), key=lambda x: -x[1]))}")
    json.dump({"items": picked}, open(SEL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("선별", len(picked), "→", SEL)


def parse_hours(oh):
    return C.parse_hours(oh)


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
        addr = summ.get("address") or {}
        hours, always, note = parse_hours(d.get("open_hours"))
        rev = (d.get("kakaomap_review") or {}).get("score_set") or {}
        add = d.get("place_add_info") or {}
        fac = add.get("facilities") or {}
        infos = add.get("full_detail_infos") or []
        free = False
        for blk in infos:
            txt = " ".join(str(it.get("icon", {}).get("text", "")) + " " + str(it.get("contents"))
                           for it in (blk.get("items") or []))
            if "무료입장" in txt:
                free = True
        regions = summ.get("regions") or []
        area2 = regions[1].get("name") if len(regions) > 1 else ""
        phones = [p.get("tel") for p in (summ.get("phone_numbers") or []) if p.get("tel")]
        homes = summ.get("homepages") or []
        cats = summ.get("category") or {}
        return c["id"], {
            "ok": True, "status": summ.get("status"),
            "name": summ.get("name") or c["name"],
            "road": addr.get("road") or "", "disp": addr.get("disp") or "", "area2": area2,
            "lat": (summ.get("point") or {}).get("lat"), "lng": (summ.get("point") or {}).get("lon"),
            "phone": phones[0] if phones else c.get("phone") or "",
            "home": homes[0] if homes else (c.get("homepage") or ""),
            "cat": cats.get("name3") or cats.get("name2") or c.get("last"),
            "cat1": cats.get("name1") or "", "cat2": cats.get("name2") or "", "cat3": cats.get("name3") or "",
            "hours": hours, "always": always, "note": note,
            "rating": rev.get("average_score"), "ratingCount": rev.get("review_count"),
            "free": free, "parking": bool(fac.get("is_parking")), "kids": bool(fac.get("is_kidzone")),
            "tags": (add.get("tags") or [])[:8],
        }

    todo = [c for c in sel if c["id"] not in out or not out[c["id"]].get("ok")]
    print("상세 조회", len(todo), "/", len(sel))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, (kid, r) in enumerate(ex.map(work, todo), 1):
            out[kid] = r
            if i % 100 == 0:
                json.dump(out, open(DETAIL, "w", encoding="utf-8"), ensure_ascii=False)
                print(f"  {i}/{len(todo)} · {round(time.time()-t0)}s")
    json.dump(out, open(DETAIL, "w", encoding="utf-8"), ensure_ascii=False)
    ok = sum(1 for r in out.values() if r.get("ok"))
    y = sum(1 for r in out.values() if r.get("status") == "Y")
    print(f"저장 {DETAIL} · 성공 {ok}/{len(out)} · 영업중(Y) {y}")


def slugify(name, used):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-")[:40] or "place"
    base, i = s, 2
    while s in used:
        s = f"{base}-{i}"
        i += 1
    used.add(s)
    return s


TYPE_CAP = {
    "전망대": 6, "공원": 6, "박물관": 8, "자연휴양림": 8, "수목원": 6, "식물원": 5, "과학관": 6,
    "해수욕장": 4, "계곡·자연": 4, "숲·휴양": 4, "놀이터": 3, "동굴": 3, "기념관": 3, "전시관": 3,
    "테마파크": 5, "워터파크": 4, "아쿠아리움": 3, "동물원": 3, "키즈파크": 4, "목장·체험농장": 5,
    "케이블카": 4, "레일바이크": 3, "놀이공원": 3, "스키장": 2, "캠핑장": 2, "생태공원": 2,
    "체험관": 3, "천문대": 2, "유람선": 2,
}
MIN_REVIEW = {
    "전망대": 10, "공원": 15, "놀이터": 15, "계곡·자연": 8, "해수욕장": 12, "동굴": 8,
    "숲·휴양": 10, "기념관": 5, "전시관": 5, "체험관": 5, "천문대": 5, "유람선": 5,
    "생태공원": 10, "캠핑장": 5, "스키장": 5, "레일바이크": 5,
}
PROV_CAP = {"seoul": 34, "gyeonggi": 34, "chungnam": 28, "gangwon": 28, "jeju": 26,
            "sejong": 18, "gwangju": 18, "cheongju": 12}
JUNK = ("예정", "공사", "조성 중", "철거", "휴업", "폐업", "분양", "입구", "매표", "관리사무소",
        "안내소", "안내데스크")


def apply():
    doc = json.load(open(OUTING, encoding="utf-8"))
    items = doc["items"]
    sel = json.load(open(SEL, encoding="utf-8"))["items"]
    det = json.load(open(DETAIL, encoding="utf-8"))

    # 1) 기존 항목 시·도 재분류 (경상/전라 통합 키 → 17개 시·도 + 청주)
    for p in items:
        pr = province_of(p.get("addr"))
        if pr:
            if p.get("province") != pr:
                print(f"  재분류 {p['name']}: {p.get('province')} → {pr}")
            p["province"] = pr
            p["region"] = gu_of(p.get("addr")) if pr == "cheongju" else pr
            p["region"] = p["region"] or "sangdang" if pr == "cheongju" else p["region"]

    # 2) 후보 전체의 이름·시·도를 미리 계산 (하위 시설 판별용)
    cands = []
    for c in sel:
        d = det.get(c["id"]) or {}
        if not d.get("ok") or d.get("status") != "Y":
            continue
        addr = d.get("road") or d.get("disp") or c["addr"]
        pr = province_of(addr)
        if not pr or not d.get("lat") or not d.get("lng"):
            continue
        if any(j in (d["name"] or "") for j in JUNK):
            continue
        cat = d.get("cat") or ""
        if any(x in cat for x in ("음식", "해물", "생선", "숙박", "요리", "주점", "카페")):
            continue
        if d.get("cat1") == "음식점":
            continue
        t = type_of({"last_cate_name": cat, "cate_name_depth3": d.get("cat3") or "",
                     "cate_name_depth2": d.get("cat2") or "", "name": d["name"]}) or c["type"]
        cands.append({"c": c, "d": d, "addr": addr, "prov": pr, "type": t})

    all_names = {}
    for p in items:
        all_names.setdefault(p.get("province"), set()).add(norm(p["name"]))
    for x in cands:
        all_names.setdefault(x["prov"], set()).add(norm(x["d"]["name"]))

    def is_child(x):
        nm = norm(x["d"]["name"])
        for other in all_names.get(x["prov"], ()):
            if other != nm and len(other) >= 4 and nm.startswith(other):
                return True
        return False

    used = {p["id"] for p in items}
    names = {norm(p["name"]) for p in items}
    coords = [(p["lat"], p["lng"]) for p in items if p.get("lat") and p.get("lng")]
    added, skipped = [], 0
    by_prov, by_type = {}, {}

    def try_add(x, relax=False):
        nonlocal skipped
        c, d, addr, pr, t = x["c"], x["d"], x["addr"], x["prov"], x["type"]
        lat, lng = d["lat"], d["lng"]
        nm = norm(d["name"])
        if nm in names or is_child(x):
            skipped += 1
            return False
        if (d.get("ratingCount") or 0) < (1 if relax else MIN_REVIEW.get(t, 2)):
            skipped += 1
            return False
        rt = d.get("rating")
        rn = d.get("ratingCount") or 0
        if rt and (rt < 2.0 or (rn >= 5 and rt < 2.5)):
            skipped += 1
            return False
        if any(haversine(lat, lng, aa, bb) < 300 for aa, bb in coords):
            skipped += 1
            return False
        cap = PROV_CAP.get(pr, 24) + (6 if relax else 0)
        key = (pr, t)
        tcap = TYPE_CAP.get(t, 6) + (4 if relax else 0)
        if by_prov.get(pr, 0) >= cap or by_type.get(key, 0) >= tcap:
            skipped += 1
            return False

        tags = []
        feat = FEATURE.get(t, "아이와 나들이")
        if d.get("free"):
            tags.append("무료")
        if d.get("parking"):
            tags.append("주차")
        if d.get("kids"):
            tags.append("아이놀이")
        for tg in ("실내", "야외", "수유실", "반려동물", "물놀이", "야경"):
            if any(tg in str(y) for y in (d.get("tags") or [])) and tg not in tags:
                tags.append(tg)
        tags.append(feat)
        rating = d.get("rating")
        entry = {
            "id": slugify(d["name"], used),
            "name": d["name"],
            "cat": "outing",
            "sub": f"{t} · {feat}",
            "region": (gu_of(addr) or "sangdang") if pr == "cheongju" else pr,
            "addr": addr,
            "phone": d.get("phone") or "",
            "lat": round(lat, 6), "lng": round(lng, 6),
            "map": f"https://map.kakao.com/link/to/{urllib.parse.quote(d['name'])},{lat},{lng}",
            "hours": d.get("hours") if (d.get("hours") or d.get("always")) else None,
            "always": bool(d.get("always")), "hoursNote": d.get("note") or "",
            "tags": tags[:4],
            "desc": desk(d["name"], addr, t, feat, d.get("free"), d.get("parking")),
            "free": bool(d.get("free")), "pick": False,
            "rating": round(rating, 1) if rating else None,
            "ratingCount": int(d.get("ratingCount") or 0) if rating else None,
            "province": pr, "area": area_of(addr),
            "ratingVotes": None, "ratingSource": "kakao" if rating else None,
            "kakaoId": c["id"],
        }
        items.append(entry)
        names.add(nm)
        coords.append((lat, lng))
        by_prov[pr] = by_prov.get(pr, 0) + 1
        by_type[key] = by_type.get(key, 0) + 1
        added.append(entry)
        return True

    for x in cands:
        try_add(x)

    # 3) 15곳이 안 되는 시·도는 유형 캡·후기 기준을 조금 풀어 보충
    for pr in ["cheongju"] + PROV_ORDER:
        target = 15 if pr != "cheongju" else 0
        have = sum(1 for y in items if y.get("province") == pr)
        if pr == "cheongju" or have >= target:
            continue
        for x in cands:
            if x["prov"] == pr and by_prov.get(pr, 0) + 0 < target:
                try_add(x, relax=True)
        print(f"  보충 {pr}: {have} → {sum(1 for y in items if y.get('province') == pr)}")

    # 정렬: 청주 → 시·도 순서, 각 시·도에서는 추천(pick) → 후기 많은 순
    order = {p: i for i, p in enumerate(["cheongju"] + PROV_ORDER)}
    items.sort(key=lambda p: (order.get(p.get("province"), 99),
                              -1 if p.get("pick") else 0,
                              -(p.get("ratingCount") or 0)))
    doc["items"] = items
    doc["updated"] = time.strftime("%Y-%m-%d")
    json.dump(doc, open(OUTING, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    meta = json.load(open(META, encoding="utf-8"))
    meta["outingCount"] = len(items)
    meta["updated"] = doc["updated"]
    json.dump(meta, open(META, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"추가 {len(added)}곳 · 건너뜀 {skipped} · 전체 {len(items)}곳")
    for p in ["cheongju"] + PROV_ORDER:
        n = sum(1 for y in items if y.get("province") == p)
        print(f"  {p:<9} {n}")


def gu_of(addr):
    a = addr or ""
    for gu, key in (("상당구", "sangdang"), ("서원구", "seowon"), ("흥덕구", "heungdeok"), ("청원구", "cheongwon")):
        if gu in a:
            return key
    return None


TYPE_DESC = {
    "동물원": "동물을 가까이에서 볼 수 있어 아이들이 좋아합니다.",
    "수목원": "정원과 숲길을 걸으며 쉬어 가기 좋습니다.",
    "식물원": "온실과 정원을 함께 둘러보기 좋습니다.",
    "아쿠아리움": "실내에서 바다 동물을 볼 수 있습니다.",
    "과학관": "몸으로 만져 보는 체험 전시가 많습니다.",
    "천문대": "별과 우주를 보는 체험이 가능합니다.",
    "미술관": "실내에서 편하게 관람할 수 있습니다.",
    "박물관": "전시를 보며 배우는 실내 나들이입니다.",
    "기념관": "역사를 아이와 함께 살펴보기 좋습니다.",
    "전시관": "실내에서 보고 느끼는 전시가 있습니다.",
    "테마파크": "놀이기구와 볼거리가 모여 있습니다.",
    "놀이공원": "놀이기구를 타며 하루를 보낼 수 있습니다.",
    "워터파크": "물놀이로 더위를 피할 수 있습니다.",
    "자연휴양림": "숲과 계곡에서 쉬어 가기 좋습니다.",
    "케이블카": "케이블카에서 주변 경치를 내려다봅니다.",
    "전망대": "전망대에서 멀리까지 조망할 수 있습니다.",
    "목장·체험농장": "동물 먹이 주기와 농장 체험을 할 수 있습니다.",
    "키즈파크": "실내에서 아이가 뛰어놀기 좋습니다.",
    "레일바이크": "레일바이크를 타고 주변을 달립니다.",
    "스키장": "겨울철 눈썰매와 스키를 즐길 수 있습니다.",
    "캠핑장": "가족 캠핑으로 하루를 보내기 좋습니다.",
    "해수욕장": "모래사장과 얕은 물에서 물놀이를 즐길 수 있습니다.",
    "생태공원": "산책로를 따라 생태를 관찰하기 좋습니다.",
    "공원": "잔디밭과 산책로에서 피크닉하기 좋습니다.",
    "계곡·자연": "계곡 물과 숲길에서 더위를 피할 수 있습니다.",
    "동굴": "동굴 안의 시원한 풍경을 볼 수 있습니다.",
    "놀이터": "아이가 자유롭게 뛰어놀 수 있습니다.",
    "체험관": "체험 프로그램이 마련돼 있습니다.",
    "숲·휴양": "숲길을 걸으며 쉬어 가기 좋습니다.",
    "유람선": "배를 타고 주변 풍경을 둘러봅니다.",
    "물놀이장": "여름철 물놀이를 즐길 수 있습니다.",
}


def desk(name, addr, t, feat, free, parking):
    bits = [x for x in (("무료 입장" if free else ""), ("주차 가능" if parking else "")) if x]
    tail = f" ({', '.join(bits)})" if bits else ""
    return f"{area_of(addr)} {t}. {TYPE_DESC.get(t, '아이와 함께하기 좋은 곳입니다.')}{tail}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["collect", "select", "enrich", "apply"])
    a = ap.parse_args()
    {"collect": collect, "select": select, "enrich": enrich, "apply": apply}[a.stage]()
