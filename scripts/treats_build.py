#!/usr/bin/env python3
"""청주 아이스크림·젤라또·빙수 / 빵집·베이커리 항목 생성 + places.json 병합.

입력 : data/icecream/candidates.json, data/icecream/bakery-candidates.json,
       data/icecream/panel/<id>.json (영업시간·전화·상태), data/places.json
출력 : data/icecream/new-items.json, (--write 시) data/places.json

사용: python3 scripts/treats_build.py [--write]
"""
import json, math, os, re, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICE = os.path.join(BASE, "data", "icecream")
PANEL = os.path.join(ICE, "panel")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
KR2DAY = {"일": "sun", "월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat"}

REGION_GU = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}
DONG_REGION = {
    "성안동": "sangdang", "중앙동": "sangdang", "수동": "sangdang", "우암동": "sangdang",
    "탑대성동": "sangdang", "금천동": "sangdang", "영운동": "sangdang", "용암동": "sangdang",
    "용담명암산성동": "sangdang", "문의면": "sangdang", "미원면": "sangdang", "낭성면": "sangdang",
    "가덕면": "sangdang", "남일면": "sangdang", "용담동": "sangdang", "명암동": "sangdang",
    "사직동": "seowon", "사창동": "seowon", "모충동": "seowon", "수곡동": "seowon",
    "분평동": "seowon", "산남동": "seowon", "성화개신죽림동": "seowon", "개신동": "seowon",
    "죽림동": "seowon", "남이면": "seowon", "현도면": "seowon", "성화동": "seowon",
    "복대동": "heungdeok", "가경동": "heungdeok", "봉명동": "heungdeok", "운천신봉동": "heungdeok",
    "강서동": "heungdeok", "비하동": "heungdeok", "송정동": "heungdeok", "석곡동": "heungdeok",
    "오송읍": "heungdeok", "강내면": "heungdeok", "옥산면": "heungdeok", "운천동": "heungdeok",
    "내덕동": "cheongwon", "율량동": "cheongwon", "주성동": "cheongwon", "오근장동": "cheongwon",
    "오창읍": "cheongwon", "내수읍": "cheongwon", "북이면": "cheongwon", "사천동": "cheongwon",
}

ICE_BAD_CATS = {"네일샵", "학원", "수학학원", "셀프빨래방", "편의점", "주차장", "부동산", "세탁소"}
ICE_CATS = {"아이스크림", "아이스크림판매", "배스킨라빈스", "설빙", "요거트아이스크림의정석",
            "하하아이스365", "아이스크림스토리", "픽미픽미아이스", "디저트39", "간식창고",
            "응응스크르", "셔벗", "요아정", "설아아이스크림"}
ICE_KW = ("아이스크림", "젤라또", "빙수", "셔벗", "소르베", "요아정", "아이스")

BAKERY_BAD_CATS = {"네일샵", "학원", "수학학원", "셀프빨래방", "편의점", "주차장", "부동산", "세탁소", "떡,한과", "떡카페"}
BAKERY_CATS = {"제과,베이커리", "파리바게뜨", "뚜레쥬르", "던킨", "도넛", "크리스피크림도넛", "빵아빵아"}
BAKERY_KW = ("빵집", "베이커리", "제과", "과자점", "도넛", "케이크", "파티스리", "마카롱", "소금빵", "식빵", "빵", "브레드", "앙버터")
COFFEE_CATS = {"메가MGC커피", "이디야커피", "투썸플레이스", "빽다방", "커피전문점", "파스쿠찌", "공차",
               "감성커피", "엔제리너스", "드롭탑", "탐앤탐스", "달콤커피", "텐퍼센트커피", "백억커피",
               "카페인중독", "포트캔커피", "스타벅스", "메가엠지씨커피"}


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371
    dlat = math.radians(b["lat"] - a["lat"])
    dlng = math.radians(b["lng"] - a["lng"])
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a["lat"])) * math.cos(math.radians(b["lat"])) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def region_of(addr, dong):
    for k, v in REGION_GU.items():
        if k in addr:
            return v
    if dong in DONG_REGION:
        return DONG_REGION[dong]
    for k, v in DONG_REGION.items():
        if k in addr:
            return v
    return "heungdeok"


def to24(s):
    """'24:00' → '00:00', '25:30' → '01:30'."""
    h, m = s.split(":")
    h = int(h)
    if h >= 24:
        h -= 24
    return f"{h:02d}:{int(m):02d}"


def parse_hours(panel):
    oh = (panel or {}).get("open_hours") or {}
    wp = (oh.get("week_from_today") or {}).get("week_periods") or []
    per = {}
    for p in wp:
        for d in p.get("days") or []:
            desc = d.get("day_of_the_week_desc") or ""
            day_kr = desc[:1]
            day = KR2DAY.get(day_kr)
            if not day:
                continue
            if d.get("off_days_desc"):
                per[day] = []
                continue
            se = ((d.get("on_days") or {}).get("start_end_time_desc") or "").strip()
            m = re.match(r"(\d{1,2}:\d{2})\s*~\s*(\d{1,2}:\d{2})", se)
            if not m:
                continue
            per[day] = [to24(m.group(1)), to24(m.group(2))]
    if len(per) < 7:
        return None, False
    if all(per[d] == ["00:00", "00:00"] for d in DAYS):
        return None, True
    if all(per[d] == ["00:00", "23:59"] for d in DAYS):
        return None, True
    return {d: per[d] for d in DAYS}, False


def hours_text(h, always):
    if always:
        return "24시간"
    if not h:
        return ""
    if not any(h[d] for d in DAYS):
        return "휴무"
    wd = [h[d] for d in ("mon", "tue", "wed", "thu", "fri") if h[d]]
    we = [h[d] for d in ("sat", "sun") if h[d]]
    rng = lambda v: f"{v[0]}~{v[1]}"
    if wd and we and set(map(tuple, wd)) == set(map(tuple, we)):
        return "매일 " + rng(wd[0])
    parts = []
    if wd:
        parts.append(("평일 " + rng(wd[0])) if len(set(map(tuple, wd))) == 1 else "평일 " + "·".join(sorted({rng(x) for x in wd})))
    if we:
        parts.append(("주말 " + rng(we[0])) if len(set(map(tuple, we))) == 1 else "주말 " + "·".join(sorted({rng(x) for x in we})))
    closed = [{"sun": "일", "mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토"}[d] for d in DAYS if not h[d]]
    if closed and len(closed) <= 3:
        parts.append(" ".join(closed) + " 휴무")
    return ", ".join(parts)


def dong_of(panel, addr):
    r = ((panel or {}).get("summary") or {}).get("regions") or []
    if len(r) >= 3:
        nm = (r[-1].get("name") or "").strip()
        if nm and nm not in ("충북",) and not nm.startswith("청주시"):
            return nm
    m = re.search(r"\(([가-힣0-9]{2,8}(?:동|읍|면|가))\)\s*$", addr or "")
    if m:
        return m.group(1)
    m = re.search(r"([가-힣]{2,6}(?:동|읍|면))(?:\s|\d|$)", addr or "")
    return m.group(1) if m else ""


GOOGLE = {}
try:
    GOOGLE = json.load(open(os.path.join(ICE, "google-phone.json"), encoding="utf-8"))
except Exception:
    GOOGLE = {}


def phone_of(panel, cand):
    for p in (panel or {}).get("summary", {}).get("phone_numbers") or []:
        if p.get("tel"):
            return p["tel"].strip()
    tel = (cand.get("tel") or "").strip()
    if tel:
        return tel
    g = (GOOGLE.get(str(cand.get("confirmid"))) or {}).get("phone")
    return (g or "").strip()


def slugify(name):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-").lower()
    return s[:40]


def load_panel(pid):
    p = os.path.join(PANEL, f"{pid}.json")
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def classify_ice(c):
    cat = c.get("last_cate_name") or ""
    name = c.get("name") or ""
    if cat in ICE_BAD_CATS:
        return None
    if not (cat in ICE_CATS or any(k in name for k in ICE_KW)):
        return None
    if "아이스크림 홈런" in name or "홈런" in name and "학습" in name:
        return None
    if "젤라또" in name:
        kind, tag = "젤라또", "젤라또"
    elif "빙수" in name or cat in ("설빙",):
        kind, tag = "빙수", "빙수"
    elif cat == "배스킨라빈스":
        kind, tag = "아이스크림", "배스킨라빈스"
    elif cat == "요거트아이스크림의정석":
        kind, tag = "요거트 아이스크림", "요거트아이스크림"
    elif cat == "설빙":
        kind, tag = "빙수", "빙수"
    else:
        kind, tag = "아이스크림", "아이스크림"
    return kind, tag


def classify_bakery(c):
    cat = c.get("last_cate_name") or ""
    name = c.get("name") or ""
    if cat in BAKERY_BAD_CATS:
        return None
    if cat in BAKERY_CATS:
        pass
    elif cat not in COFFEE_CATS and any(k in name for k in BAKERY_KW) and cat in ("카페", "디저트카페", "식품판매", "간식", "양식", "분식"):
        pass
    else:
        return None
    if "도넛" in name or cat in ("던킨", "도넛", "크리스피크림도넛"):
        return "도넛", "도넛"
    if "케이크" in name or "파티스리" in name:
        return "케이크", "케이크"
    return "빵집", "빵집"


SPECIALTY_KW = ("젤라또", "빙수", "요거트", "벤앤제리스", "파스퇴르", "설빙", "스크르", "디저트39",
                "구슬", "러푼젤", "엘리앤이비스", "간식창고", "설아", "아이스크림스토리", "응응")


GENERIC_PARENT = ("백화점", "마트", "몰", "터미널", "역", "병원", "대학교", "프라자", "휴게소", "아울렛")


def build(cand_path, cls, finder, existing, seen_coords, tagbase, allow_nophone=False):
    cands = json.load(open(cand_path, encoding="utf-8"))
    out, dropped = [], {"phone": 0, "dup": 0, "relevance": 0, "addr": 0, "panel": 0}
    for c in cands:
        addr = (c.get("new_address") or c.get("address") or "").strip()
        if "청주" not in addr:
            dropped["addr"] += 1
            continue
        pid = str(c.get("confirmid"))
        panel = load_panel(pid)
        if panel is None:
            dropped["panel"] += 1
            continue
        summary = panel.get("summary") or {}
        if summary.get("status") not in (None, "Y"):
            continue
        kind = cls(c)
        if not kind:
            dropped["relevance"] += 1
            continue
        kind_name, kind_tag = kind
        name = (summary.get("name") or c["name"]).strip()
        addr2 = ((summary.get("address") or {}).get("road") or addr).strip()
        addr2 = re.sub(r"\s*\([^)]*\)\s*$", "", addr2)
        pt = summary.get("point") or {}
        lat = pt.get("lat") or c.get("lat")
        lng = pt.get("lon") or c.get("lon")
        if not lat or not lng:
            dropped["addr"] += 1
            continue
        phone = phone_of(panel, c)
        if not phone and allow_nophone and any(k in name for k in SPECIALTY_KW):
            phone = None
        if not phone and not (allow_nophone and any(k in name for k in SPECIALTY_KW)):
            dropped["phone"] += 1
            continue
        if not addr2:
            dropped["addr"] += 1
            continue
        dong = dong_of(panel, addr2)
        region = region_of(addr2, dong)
        hours, always = parse_hours(panel)
        pos = {"lat": float(lat), "lng": float(lng)}

        # 중복: 기존 + 새 항목 모두와 이름·거리 비교
        dup = False
        for e in existing:
            if abs(e["lat"] - pos["lat"]) > 0.02 or abs(e["lng"] - pos["lng"]) > 0.02:
                continue
            d = km(e, pos)
            if d > 0.2:
                continue
            a, b = norm(e["name"]), norm(name)
            short = e["name"] if len(a) <= len(b) else name
            generic_parent = any(short.strip().endswith(g) for g in GENERIC_PARENT) or any(g in short and len(short) <= 10 for g in GENERIC_PARENT)
            if a == b or (not generic_parent and ((len(a) >= 4 and a in b) or (len(b) >= 4 and b in a))):
                dup = True
                break
        if dup:
            dropped["dup"] += 1
            continue

        # 같은 후보 안 중복
        key = (norm(name)[:12], round(pos["lat"], 3), round(pos["lng"], 3))
        if key in seen_coords:
            dropped["dup"] += 1
            continue
        seen_coords.add(key)

        tags = [kind_tag]
        for t in tagbase:
            if t not in tags:
                tags.append(t)
        if kind_tag == "젤라또":
            tags.append("아이스크림")
        if dong:
            tags.append(dong)
        if always:
            tags.append("24시간")
        if hours and any(v[1] <= v[0] for v in hours.values() if v):
            tags.append("심야")
        if hours and not any(hours[d] for d in ("sat", "sun")):
            tags.append("주말휴무")
        # 중복 태그 정리
        seen_t, uniq = set(), []
        for t in tags:
            if t and t not in seen_t:
                seen_t.add(t)
                uniq.append(t)

        hsum = hours_text(hours, always)
        sub = " · ".join([x for x in [dong, kind_name] if x])
        desc_bits = [addr2]
        if hsum:
            desc_bits.append(hsum)
        if phone:
            desc_bits.append("전화 " + phone)

        item = {
            "id": None,
            "name": name,
            "cat": "cafe",
            "sub": sub,
            "region": region,
            "addr": addr2,
            "phone": phone,
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "map": f"https://place.map.kakao.com/{pid}",
            "hours": hours,
            "always": always,
            "hoursNote": "",
            "tags": uniq[:6],
            "desc": " · ".join(desc_bits),
            "emergency": False,
            "free": False,
            "pick": False,
        }
        rating = c.get("rating_average")
        votes = c.get("rating_count")
        reviews = c.get("reviewCount")
        if isinstance(rating, (int, float)) and rating:
            item["rating"] = round(float(rating), 1)
            item["ratingCount"] = int(reviews) if str(reviews).isdigit() and int(reviews) > 0 else (int(votes) if str(votes).isdigit() else None)
            item["ratingVotes"] = int(votes) if str(votes).isdigit() else None
            item["ratingSource"] = "kakao"
            item["kakaoId"] = pid
        else:
            item["rating"] = None
            item["ratingCount"] = None
            item["ratingVotes"] = None
            item["ratingSource"] = None
            item["kakaoId"] = pid
        out.append(item)
    return out, dropped


def main():
    write = "--write" in sys.argv
    base_path = os.path.join(BASE, "data", "places.base.json")
    if not os.path.exists(base_path):
        base_path = os.path.join(BASE, "data", "places.json")
    places_doc = json.load(open(base_path, encoding="utf-8"))
    existing = places_doc["items"]

    ice, d1 = build(os.path.join(ICE, "candidates.json"), classify_ice, None, existing, set(), ["아이스크림"], allow_nophone=True)
    print("아이스크림 후보", len(ice), d1)
    # 빵집은 기존 + 새 아이스크림도 중복 대상
    bak, d2 = build(os.path.join(ICE, "bakery-candidates.json"), classify_bakery, None, existing + ice, set(), ["빵집", "베이커리"])
    print("빵집 후보", len(bak), d2)

    items = ice + bak
    ids = {p["id"] for p in existing}
    for it in items:
        base = slugify(it["name"])
        pid, i = base, 2
        while pid in ids:
            pid = f"{base}-{i}"
            i += 1
        ids.add(pid)
        it["id"] = pid

    json.dump(items, open(os.path.join(ICE, "new-items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("새 항목", len(items), "· 아이스크림", len(ice), "· 빵집", len(bak))
    from collections import Counter
    print(Counter(i["region"] for i in items))
    print("영업시간 없음", sum(1 for i in items if not i.get("hours") and not i.get("always")))
    print("별점 있음", sum(1 for i in items if i.get("rating")))

    # 기존 카페 중 빵집 성격인 곳에 검색 태그 보강
    BAKERY_NAME_KW = ("베이커리", "제과", "브레드", "과자점", "파티스리", "빵", "도넛", "케이크", "베이크")
    enriched = 0
    for p in existing:
        if p.get("cat") != "cafe":
            continue
        if not any(k in p.get("name", "") for k in BAKERY_NAME_KW):
            continue
        tags = list(p.get("tags") or [])
        add = [t for t in ("빵집", "베이커리") if t not in tags]
        if not add:
            continue
        p["tags"] = (tags + add)[:7]
        enriched += 1
    print("기존 카페 빵집 태그 보강", enriched)

    if write:
        allitems = existing + items
        doc = {"updated": "2026-12-03", "items": allitems}
        with open(os.path.join(BASE, "data", "places.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("places.json 갱신", len(allitems))


if __name__ == "__main__":
    main()
