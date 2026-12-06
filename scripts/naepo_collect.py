#!/usr/bin/env python3
"""내포픽 장소 수집 (카카오맵 검색·상세 공개 응답 기반).

사용: python3 scripts/naepo_collect.py
출력: data/places.json, data/meta.json
값은 카카오맵이 공개한 응답에 있는 것만 쓴다(추측 없음).
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
SEARCH = "https://search.map.kakao.com/mapsearch/map.daum"
PANEL = "https://place-api.map.kakao.com/places/panel3/"
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

QUERIES = [
    # 맛집
    "내포신도시 맛집", "내포 맛집", "홍북읍 맛집", "삽교읍 맛집", "내포 식당", "내포 한식",
    "내포 국밥", "내포 고기집", "내포 삼겹살", "내포 치킨", "내포 분식", "내포 파스타",
    "내포 초밥", "내포 냉면", "내포 횟집", "내포 족발", "내포 곱창", "내포 백반",
    "내포 돈까스", "내포 쌀국수", "내포 중식", "내포 일식", "홍성읍 맛집", "예산읍 맛집",
    # 카페·빵
    "내포 카페", "내포신도시 카페", "홍북읍 카페", "삽교읍 카페", "내포 커피",
    "내포 베이커리", "내포 빵집", "홍성 카페", "예산 카페", "내포 아이스크림",
    # 술집
    "내포 술집", "내포 호프", "내포 이자카야", "내포 포차",
    # 마트
    "내포 마트", "내포 하나로마트", "삽교 마트",
    # 병의원·약국
    "내포 병원", "내포 의원", "내포 치과", "내포 한의원", "홍북읍 병원", "삽교읍 병원",
    "내포 약국", "홍북읍 약국", "삽교읍 약국", "내포 소아과",
    # 공공·행정
    "내포 행정복지센터", "홍북읍 행정복지센터", "삽교읍 행정복지센터", "충남도청",
    "충남교육청", "충남경찰청", "내포 도서관", "홍성 도서관", "예산 도서관",
    "내포 우체국", "홍북 우체국", "삽교 우체국", "내포 소방서", "홍성 소방서",
    "예산 소방서", "내포 경찰서", "홍성 경찰서", "예산 경찰서", "내포 보건소",
]
PAGES = 3
LOCAL = ("홍북읍", "삽교읍", "홍성읍", "예산읍")
KEEP_HINT = ("내포",)


def get_json(url, referer, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(0.8 * (i + 1))


CACHE = os.path.join(DATA, "naepo-cache")
os.makedirs(CACHE, exist_ok=True)


def search(q, page):
    import hashlib
    path = os.path.join(CACHE, hashlib.md5((q + str(page)).encode()).hexdigest() + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    d = _search_net(q, page)
    if "__error__" not in d:
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return d


def _search_net(q, page):
    url = SEARCH + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0", "page": page})
    return get_json(url, "https://map.kakao.com/")


def in_scope(addr, name):
    if not addr:
        return False
    if "충남" not in addr and "충청남도" not in addr:
        return False
    if "홍성" in addr or "예산" in addr:
        return any(t in addr for t in LOCAL) or any(h in (name or "") for h in KEEP_HINT) or "내포" in addr
    return False


def region_of(addr):
    if "홍북읍" in addr or "삽교읍" in addr:
        return "naepo"
    if "홍성읍" in addr or "홍성군" in addr:
        return "hongseong"
    if "예산읍" in addr or "예산군" in addr:
        return "yesan"
    return "naepo"


def cat_of(p):
    d1 = (p.get("cate_name_depth1") or "")
    d2 = (p.get("cate_name_depth2") or "")
    d3 = (p.get("cate_name_depth3") or "")
    last = (p.get("last_cate_name") or "")
    blob = f"{d2} {d3} {last}"
    if "카페" in blob or d1 == "카페" or "디저트" in blob:
        return "cafe"
    if d1 == "음식점":
        if any(k in blob for k in ("술집", "호프", "이자카야", "포차", "바", "주점")):
            return "bar"
        return "food"
    if "약국" in blob:
        return "pharmacy"
    if any(k in blob for k in ("병원", "의원", "치과", "한의원", "보건소", "정신건강", "요양")):
        return "medical"
    if any(k in blob for k in ("마트", "백화점", "대형마트", "농협", "하나로", "편의점")):
        return "mart"
    if any(k in blob for k in ("공공기관", "도청", "교육청", "경찰", "소방", "우체국", "행정",
                               "도서관", "주민센터", "복지", "세무", "법원", "검찰", "시청", "군청")):
        return "life"
    if d1 in ("서비스,산업", "교육", "문화,예술", "의료,건강"):
        return "life"
    return None


def hhmm(t):
    m = re.match(r"(\d{1,2}):(\d{2})", str(t or ""))
    return f"{int(m.group(1)):02d}:{m.group(2)}" if m else None


def parse_hours(panel):
    """panel3 open_hours → 요일별 [시작, 종료] (없으면 None)."""
    oh = panel.get("open_hours") or {}
    pl = oh.get("periodList") or []
    if not pl:
        return None, False
    out = {}
    for e in pl:
        days = e.get("days") or []
        st = hhmm(e.get("start"))
        en = hhmm(e.get("end"))
        if not st or not en:
            continue
        rng = [st, en]
        if e.get("end_day") and int(e.get("end_day") or 0) > 0:
            rng = [st, en, st, en]
        for d in days:
            d = str(d).lower()[:3]
            if d in DAYS:
                out.setdefault(d, rng)
    if not out:
        return None, False
    for d in DAYS:
        out.setdefault(d, [])
    return {d: out[d] for d in DAYS}, bool(oh.get("alwaysOpen"))


def collect():
    pool = {}
    def run(qp):
        q, pg = qp
        return q, pg, search(q, pg)
    jobs = [(q, pg) for q in QUERIES for pg in range(1, PAGES + 1)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for q, pg, d in ex.map(run, jobs):
            if "__error__" in d:
                print(" !", q, pg, d["__error__"], file=sys.stderr)
                continue
            places = d.get("place") or []
            for p in places:
                addr = p.get("new_address") or p.get("address") or ""
                if not in_scope(addr, p.get("name")):
                    continue
                cid = str(p.get("confirmid") or "")
                if not cid or cid in pool:
                    continue
                cat = cat_of(p)
                if not cat:
                    continue
                pool[cid] = {
                    "kakaoId": cid,
                    "name": (p.get("name") or "").strip(),
                    "cat": cat,
                    "sub": (p.get("last_cate_name") or p.get("cate_name_depth2") or "").strip(),
                    "region": region_of(addr),
                    "addr": addr,
                    "phone": (p.get("tel") or "").strip(),
                    "lat": float(p["lat"]), "lng": float(p["lon"]),
                    "kakaoReview": p.get("reviewCount") or 0,
                }
            time.sleep(0.05)
    print("pool", len(pool), flush=True)
    return pool


def panel(cid):
    d = get_json(PANEL + cid, f"https://place.map.kakao.com/{cid}")
    return cid, d


def enrich(pool):
    out = []
    ids = list(pool)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for cid, d in ex.map(panel, ids):
            p = pool[cid]
            if "__error__" not in d:
                hours, always = parse_hours(d)
                if hours:
                    p["hours"] = hours
                if always:
                    p["always"] = True
                rv = d.get("kakaomap_review") or {}
                score = rv.get("score") or rv.get("average_score")
                cnt = rv.get("count") or p.get("kakaoReview")
                if score:
                    p["rating"] = round(float(score), 1)
                    p["ratingSource"] = "kakao"
                if cnt:
                    p["ratingCount"] = int(cnt)
                summ = d.get("summary") or {}
                ph = summ.get("tel") or (summ.get("meta") or {}).get("tel")
                if ph and not p.get("phone"):
                    p["phone"] = str(ph).strip()
            out.append(p)
    return out


def finalize(items):
    seen = {}
    for p in items:
        if p["cat"] in ("food", "cafe", "bar") and not p.get("phone"):
            continue
        key = p["name"]
        if key in seen:  # 같은 이름·같은 권역 중복 제거
            a = seen[key]
            if (p.get("ratingCount") or 0) <= (a.get("ratingCount") or 0) and a["cat"] == p["cat"]:
                continue
            if a["cat"] == p["cat"] and a["region"] == p["region"]:
                continue
        seen[key] = p
    res = []
    used = set()
    for p in seen.values():
        pid = p["name"]
        base = pid
        i = 2
        while pid in used:
            pid = f"{base} {i}"
            i += 1
        used.add(pid)
        item = {
            "id": pid, "name": p["name"], "cat": p["cat"], "sub": p.get("sub") or "",
            "region": p["region"], "addr": p["addr"], "phone": p.get("phone") or "",
            "lat": p["lat"], "lng": p["lng"], "kakaoId": p["kakaoId"],
            "map": f"https://map.kakao.com/link/map/{urllib.parse.quote(p['name'])},{p['lat']},{p['lng']}",
        }
        if p.get("hours"):
            item["hours"] = p["hours"]
        if p.get("always"):
            item["always"] = True
        if p.get("rating"):
            item["rating"] = p["rating"]
            item["ratingSource"] = "kakao"
        if p.get("ratingCount"):
            item["ratingCount"] = p["ratingCount"]
        desc = [p["addr"]]
        if p.get("phone"):
            desc.append("전화 " + p["phone"])
        item["desc"] = " · ".join(desc)
        if p["cat"] == "life":
            item["free"] = True
        res.append(item)
    res.sort(key=lambda x: (x["cat"], x["region"], x["name"]))
    return res


def main():
    pool = collect()
    items = []
    for cid, p in pool.items():
        if p.get("kakaoReview"):
            p["ratingCount"] = p["kakaoReview"]
        items.append(p)
    res = finalize(items)
    with open(os.path.join(DATA, "places.json"), "w", encoding="utf-8") as f:
        json.dump({"updated": "2026-12-07", "items": res}, f, ensure_ascii=False, indent=1)
    from collections import Counter
    cnt = Counter(x["cat"] for x in res)
    print("saved", len(res), dict(cnt), flush=True)
    meta = {
        "siteName": "내포픽",
        "tagline": "지금 문 연 식당·카페·술집부터 최저가 주유소·병원·마트·행정기관·버스·특가까지",
        "region": "충남 내포신도시(홍성 홍북읍·예산 삽교읍)",
        "updated": "2026-12-07",
        "placeCount": len(res),
        "lifeCount": cnt.get("life", 0),
        "sources": "카카오맵 공개 검색·장소 정보(2026-12-07 조회)",
    }
    with open(os.path.join(DATA, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
