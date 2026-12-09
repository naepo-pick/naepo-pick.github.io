#!/usr/bin/env python3
"""내포픽 새 가게 추가 (카카오맵 공개 정보로 확인된 것만).

입력: data/rating3/discover.json (naepo_discover.py 결과)
- 카카오 장소 패널의 상호·주소·전화·좌표·영업시간·별점만 사용한다.
- 폐업/휴업(status != Y) 이거나 식당·카페·술집인데 전화번호가 없으면 넣지 않는다.
- 이미 있는 가게(kakaoId 또는 이름)는 건너뛴다.

사용: python3 scripts/naepo_append.py [--min-review 20] [--dry]
"""
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naepo_gap_fill as G  # noqa: E402
import naepo_collect as NC  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(BASE, "data", "places.json")
DISC = os.path.join(BASE, "data", "rating3", "discover.json")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def cat_of_summary(cat):
    d1 = cat.get("name1") or ""
    d2 = cat.get("name2") or ""
    d3 = cat.get("name3") or ""
    last = cat.get("name") or ""
    blob = f"{d2} {d3} {last}"
    if "카페" in blob or d1 == "카페" or "디저트" in blob:
        return "cafe"
    if d1 == "음식점":
        if any(k in blob for k in ("술집", "호프", "이자카야", "포차", "바", "주점", "오뎅바")):
            return "bar"
        return "food"
    if "약국" in blob:
        return "pharmacy"
    if any(k in blob for k in ("병원", "의원", "치과", "한의원", "보건소")):
        return "medical"
    if any(k in blob for k in ("마트", "백화점", "대형마트", "농협", "하나로", "편의점")):
        return "mart"
    if any(k in blob for k in ("공공기관", "도청", "교육청", "경찰", "소방", "우체국", "행정",
                               "도서관", "주민센터", "복지", "세무", "법원", "검찰", "시청", "군청",
                               "영화관", "메가박스", "CGV")):
        return "life"
    if d1 in ("서비스,산업", "교육", "문화,예술", "의료,건강"):
        return "life"
    return None


def clean_addr(road, detail=""):
    addr = (road or "").strip()
    if detail and addr.endswith(detail):
        addr = addr[: -len(detail)].strip()
    return re.sub(r"\s+", " ", addr)


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


def kr_phone(raw):
    raw = (raw or "").strip()
    m = re.match(r"\+82[\s-]?(\d{1,2})[\s-]?(\d{3,4})[\s-]?(\d{4})$", raw)
    if m:
        return f"0{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"\+82[\s-]?(\d{2})[\s-]?(\d{5})[\s-]?(\d{4})$", raw)
    if m:  # 0507 등 인터넷 전화 (+82 50-71400-8511 -> 0507-1400-8511)
        d = "0" + m.group(1) + m.group(2) + m.group(3)
        return f"{d[:4]}-{d[4:-4]}-{d[-4:]}"
    return raw


def google_phone(item):
    """카카오에 전화번호가 없을 때 구글 지도 공개 정보에서 같은 가게의 전화번호를 확인."""
    hint = ""
    m = re.search(r"([가-힣0-9]+(?:동|읍|면))", item["addr"])
    if m:
        hint = m.group(1)
    sg = "홍성군" if "홍성" in item["addr"] else ("예산군" if "예산" in item["addr"] else "내포")
    q = f"{item['name']} {hint} {sg}".strip()
    try:
        r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                           capture_output=True, text=True, timeout=60)
        places = (json.loads(r.stdout).get("data") or {}).get("places") or []
    except Exception:
        return ""
    nn = norm(item["name"])
    for c in places:
        if c.get("source") != "Google Maps" or not c.get("latitude") or not c.get("phone"):
            continue
        cn = norm(c.get("name"))
        if cn != nn and not (len(nn) >= 3 and len(cn) >= 3 and (nn in cn or cn in nn)):
            continue
        if km((item["lat"], item["lng"]), (c["latitude"], c["longitude"])) > 0.12:
            continue
        return kr_phone(c["phone"])
    return ""


def one(c):
    d = G.get_panel(c["kakaoId"])
    if not d or not d.get("summary"):
        return None
    s = d["summary"]
    if (s.get("status") or "").upper() != "Y":
        return None
    cat = cat_of_summary(s.get("category") or {})
    if not cat:
        return None
    a = s.get("address") or {}
    addr = clean_addr(a.get("road") or "", a.get("address_detail_part") or "")
    if not addr:
        addr = clean_addr(a.get("disp") or "", a.get("address_detail_part") or "")
    if not NC.in_scope(addr, s.get("name")):
        return None
    phones = s.get("phone_numbers") or []
    phone = (phones[0].get("tel") if phones else "") or ""
    pt = s.get("point") or {}
    lat, lng = float(pt.get("lat") or 0), float(pt.get("lon") or 0)
    if not lat or not lng:
        return None
    item = {
        "id": s.get("name"), "name": s.get("name"), "cat": cat,
        "sub": (s.get("category") or {}).get("name") or "",
        "region": NC.region_of(addr), "addr": addr, "phone": phone.replace(" ", "") if phone else "",
        "lat": lat, "lng": lng, "kakaoId": str(s.get("confirm_id") or c["kakaoId"]),
        "map": f"https://map.kakao.com/link/map/{urllib.parse.quote(s.get('name') or '')},{lat},{lng}",
    }
    hours, always = G.parse_hours(d)
    if hours:
        item["hours"] = hours
        if always:
            item["always"] = True
    rv = (d.get("kakaomap_review") or {}).get("score_set") or {}
    score, cnt = rv.get("average_score"), rv.get("review_count")
    if score:
        item["rating"] = round(float(score), 1)
        item["ratingSource"] = "kakao"
        if cnt:
            item["ratingCount"] = int(cnt)
    desc = [addr]
    if item["phone"]:
        desc.append("전화 " + item["phone"])
    item["desc"] = " · ".join(desc)
    if cat == "life":
        item["free"] = True
    return item


def main():
    args = sys.argv[1:]
    dry = "--dry" in args
    google_phone_lookup = "--google-phone" in args
    min_review = 20
    if "--min-review" in args:
        min_review = int(args[args.index("--min-review") + 1])
    disc = json.load(open(DISC, encoding="utf-8"))
    cands = [c for c in disc["candidates"] if c["reviewCount"] >= min_review]

    doc = json.load(open(PATH, encoding="utf-8"))
    items = doc["items"]
    have_id = {p.get("kakaoId") for p in items if p.get("kakaoId")}
    have_name = {norm(p["name"]) for p in items}
    added, skipped = [], []
    with ThreadPoolExecutor(max_workers=5) as ex:
        for c, it in zip(cands, ex.map(one, cands)):
            if not it:
                skipped.append((c["name"], "패널 정보 없음/폐업/권역 밖"))
                continue
            if it["cat"] in ("food", "cafe", "bar") and not it["phone"] and google_phone_lookup:
                ph = google_phone(it)
                if ph:
                    it["phone"] = ph
                    it["desc"] = it["addr"] + " · 전화 " + ph
            if it["cat"] in ("food", "cafe", "bar") and not it["phone"]:
                skipped.append((c["name"], "전화번호 없음"))
                continue
            if it["kakaoId"] in have_id or norm(it["name"]) in have_name:
                skipped.append((c["name"], "이미 있음"))
                continue
            near = [p for p in items if abs(p["lat"] - it["lat"]) < 0.0004
                    and abs(p["lng"] - it["lng"]) < 0.0004 and norm(p["name"]) == norm(it["name"])]
            if near:
                skipped.append((c["name"], "같은 자리 동일 상호"))
                continue
            added.append(it)
            have_id.add(it["kakaoId"])
            have_name.add(norm(it["name"]))
            time.sleep(0.02)

    print(f"추가 {len(added)}곳 · 건너뜀 {len(skipped)}곳")
    for n, why in skipped:
        print("  -", n, "/", why)
    if dry:
        for it in added:
            print("  +", it["cat"], it["name"], it["addr"], it["phone"],
                  it.get("rating"), it.get("ratingCount"), "hours" if it.get("hours") else "")
        return

    used = {p["id"] for p in items}
    for it in added:
        base = it["id"]
        pid, i = base, 2
        while pid in used:
            pid = f"{base} {i}"
            i += 1
        it["id"] = pid
        used.add(pid)
    items.extend(added)
    items.sort(key=lambda x: (x["cat"], x["region"], x["name"]))
    doc["items"] = items
    doc["updated"] = time.strftime("%Y-%m-%d")
    meta_path = os.path.join(BASE, "data", "meta.json")
    meta = json.load(open(meta_path, encoding="utf-8"))
    meta["placeCount"] = len(items)
    meta["lifeCount"] = sum(1 for p in items if p["cat"] == "life")
    meta["updated"] = doc["updated"]
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(f"저장 완료 · 전체 {len(items)}곳 (생활 {meta['lifeCount']}곳)")


if __name__ == "__main__":
    main()
