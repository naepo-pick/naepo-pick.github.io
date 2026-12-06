#!/usr/bin/env python3
"""청주 places.json 빌더.

입력: data/cj-enriched.json (수집 후보 + Daum 카드)
검증: Daum 주소를 maps geocode 로 확인해 Google 좌표와 3km 이내일 때만 채택
출력: data/places.json
"""
import json, math, os, re, subprocess
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
GDAY = {"Monday": "mon", "Tuesday": "tue", "Wednesday": "wed", "Thursday": "thu",
        "Friday": "fri", "Saturday": "sat", "Sunday": "sun"}
REGION_GU = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}
DONG_REGION = {
    "성안동": "sangdang", "중앙동": "sangdang", "수동": "sangdang", "우암동": "sangdang",
    "탑대성동": "sangdang", "금천동": "sangdang", "영운동": "sangdang", "용암동": "sangdang",
    "용담명암산성동": "sangdang", "문의면": "sangdang", "미원면": "sangdang", "낭성면": "sangdang",
    "가덕면": "sangdang", "남일면": "sangdang",
    "사직동": "seowon", "사창동": "seowon", "모충동": "seowon", "수곡동": "seowon",
    "분평동": "seowon", "산남동": "seowon", "성화개신죽림동": "seowon", "개신동": "seowon",
    "죽림동": "seowon", "남이면": "seowon", "현도면": "seowon",
    "복대동": "heungdeok", "가경동": "heungdeok", "봉명동": "heungdeok", "운천신봉동": "heungdeok",
    "강서동": "heungdeok", "비하동": "heungdeok", "송정동": "heungdeok", "석곡동": "heungdeok",
    "오송읍": "heungdeok", "강내면": "heungdeok", "옥산면": "heungdeok",
    "내덕동": "cheongwon", "율량동": "cheongwon", "주성동": "cheongwon", "오근장동": "cheongwon",
    "오창읍": "cheongwon", "내수읍": "cheongwon", "북이면": "cheongwon",
}
ROMAN_GU = {"Sangdang-gu": "sangdang", "Seowon-gu": "seowon", "Heungdeok-gu": "heungdeok",
            "Cheongwon-gu": "cheongwon"}
ROMAN_DONG = {
    "Sangdang-dong": "상당동", "Seongan-dong": "성안동", "Jungang-dong": "중앙동", "Su-dong": "수동",
    "Uam-dong": "우암동", "Geumcheon-dong": "금천동", "Yongam-dong": "용암동", "Yongdang-dong": "용담동",
    "Sajik-dong": "사직동", "Sachang-dong": "사창동", "Mochung-dong": "모충동", "Sugok-dong": "수곡동",
    "Bunpyeong-dong": "분평동", "Sannam-dong": "산남동", "Gaesin-dong": "개신동", "Jukrim-dong": "죽림동",
    "Bokdae-dong": "복대동", "Gagyeong-dong": "가경동", "Bongmyeong-dong": "봉명동", "Biha-dong": "비하동",
    "Gangseo-dong": "강서동", "Songjeong-dong": "송정동", "Naedeok-dong": "내덕동",
    "Yullyang-dong": "율량동", "Juseong-dong": "주성동", "Myeongam-dong": "명암동",
}
KIND = {
    "맛집": "맛집", "술집": "술집", "카페": "카페", "국밥": "국밥·해장", "해장국": "해장국",
    "포차": "포차", "이자카야": "이자카야", "호프": "호프·맥주", "고기집": "고기·구이",
    "삼겹살": "삼겹살", "족발": "족발·보쌈", "곱창": "곱창", "닭발": "닭발", "횟집": "회·해산물",
    "냉면": "냉면", "쌀국수": "쌀국수", "파스타": "파스타·양식", "초밥": "초밥", "치킨": "치킨",
    "분식": "분식", "한정식": "한정식", "베이커리": "베이커리", "대형_카페": "대형 카페",
    "브런치_카페": "브런치", "콩나물국밥": "콩나물국밥",
}
SLUG_KIND = {
    "맛집": "맛집", "술집": "술집", "카페": "카페", "국밥": "국밥·해장", "콩나물국밥": "콩나물국밥",
    "해장국": "해장국", "실내포차": "포차", "이자카야": "이자카야", "호프": "호프·맥주",
    "고기집": "고기·구이", "삼겹살": "삼겹살", "족발": "족발·보쌈", "곱창": "곱창", "닭발": "닭발",
    "횟집": "회·해산물", "냉면": "냉면", "쌀국수": "쌀국수", "파스타": "파스타·양식", "초밥": "초밥",
    "치킨": "치킨", "분식": "분식", "한정식": "한정식", "베이커리": "베이커리", "대형_카페": "대형 카페",
    "브런치_카페": "브런치", "심야_술집": "심야 술집",
}
EMERGENCY = {"충북대학교병원", "청주의료원", "청주성모병원"}


def to24(t):
    t = t.strip().replace("\u202f", " ").replace("\u2009", " ")
    m = re.match(r"(\d{1,2}):(\d{2})\s*(AM|PM)", t, re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), m.group(3).upper()
    if ap == "AM":
        h = 0 if h == 12 else h
    else:
        h = 12 if h == 12 else h + 12
    return f"{h:02d}:{mi:02d}"


def parse_hours(ghours):
    if not ghours:
        return None, False
    per = {}
    all24 = True
    for line in ghours:
        if ":" not in line:
            continue
        day, rest = line.split(":", 1)
        d = GDAY.get(day.strip())
        if not d:
            continue
        rest = rest.strip().replace("\u202f", " ").replace("\u2009", " ")
        if "Open 24 hours" in rest or "24시간" in rest:
            per[d] = []
            continue
        all24 = False
        if "Closed" in rest:
            per[d] = []
            continue
        ranges = []
        for part in rest.split(","):
            m = re.search(r"(\d{1,2}:\d{2}\s*[AP]M)\s*[–-]\s*(\d{1,2}:\d{2}\s*[AP]M)", part, re.I)
            if m:
                ranges.append((to24(m.group(1)), to24(m.group(2))))
        if not ranges:
            per[d] = []
            continue
        if len(ranges) == 1:
            per[d] = [ranges[0][0], ranges[0][1]]
        else:
            per[d] = [ranges[0][0], ranges[-1][1], ranges[0][1], ranges[1][0]]
    if not per:
        return None, False
    for d in DAYS:
        per.setdefault(d, [])
    if all24:
        return None, True
    return {d: per[d] for d in DAYS}, False


def phone_norm(p):
    if not p:
        return ""
    p = p.strip()
    if p.startswith("+82"):
        digits = "0" + re.sub(r"[^0-9]", "", p[3:])
        if len(digits) == 12:
            return f"{digits[:4]}-{digits[4:8]}-{digits[8:]}"
        if len(digits) == 11:
            return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
        if len(digits) == 10:
            return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
        return p
    return p


def geo(q):
    r = subprocess.run(["maps", "geocode", q, "--country", "KR"], capture_output=True, text=True, timeout=60)
    try:
        d = json.loads(r.stdout).get("data") or {}
    except Exception:
        return None
    if d.get("latitude"):
        return {"lat": d["latitude"], "lng": d["longitude"]}
    return None


def km(a, b):
    R = 6371
    rad = math.radians
    dlat = rad(b["lat"] - a["lat"])
    dlng = rad(b["lng"] - a["lng"])
    s = math.sin(dlat / 2) ** 2 + math.cos(rad(a["lat"])) * math.cos(rad(b["lat"])) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def region_of(addr, gaddr):
    for k, v in REGION_GU.items():
        if k in (addr or ""):
            return v
    for k, v in ROMAN_GU.items():
        if k in (gaddr or ""):
            return v
    blob = (addr or "") + " " + (gaddr or "")
    for k, v in DONG_REGION.items():
        if k in blob:
            return v
    return "heungdeok"


def dong_of(addr, gaddr):
    if addr:
        m = re.search(r"([가-힣]{2,6}(?:동|읍|면))(?:\s|\d|$)", addr)
        if m:
            return m.group(1)
    if gaddr:
        m = re.search(r"([A-Za-z\-()0-9]+-dong)", gaddr)
        if m:
            return ROMAN_DONG.get(m.group(1), m.group(1).replace("-dong", "동"))
        m = re.search(r"([A-Za-z]+-eup|[A-Za-z]+-myeon)", gaddr)
        if m:
            return m.group(1)
    return ""


def hours_text(h, always):
    if always:
        return "24시간"
    if not h:
        return ""
    wd = [h[d] for d in ["mon", "tue", "wed", "thu", "fri"] if h[d]]
    we = [h[d] for d in ["sat", "sun"] if h[d]]
    def rng(v):
        return f"{v[0]}~{v[1]}"
    if not wd and not we:
        return "휴무"
    if wd and we and set(map(tuple, wd)) == set(map(tuple, we)):
        return "매일 " + rng(wd[0])
    parts = []
    if wd:
        u = set(map(tuple, wd))
        parts.append(("평일 " + rng(wd[0])) if len(u) == 1 else "평일 " + "·".join(sorted({rng(x) for x in wd})))
    if we:
        parts.append(("주말 " + rng(we[0])) if len(set(map(tuple, we))) == 1 else "주말 " + "·".join(sorted({rng(x) for x in we})))
    if not we:
        parts.append("주말 휴무")
    return ", ".join(parts)


def slugify(name):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-").lower()
    trans = {"청": "cj"}
    return s[:40]


def main():
    items = json.load(open(os.path.join(BASE, "data", "cj-enriched.json"), encoding="utf-8"))
    out, dropped, cache = [], [], {}
    geo_cache_path = os.path.join(BASE, "data", "cj-geo-cache.json")
    if os.path.exists(geo_cache_path):
        cache = json.load(open(geo_cache_path, encoding="utf-8"))

    seen_ids = set()
    for x in items:
        g = x["google"]
        d = x.get("daum") or {}
        name = x.get("ko") or x["name"]
        cat = x["cat"]
        addr = (d.get("addr") or "").strip()
        glat, glng = g["latitude"], g["longitude"]
        ok_addr = False
        if addr:
            if addr not in cache:
                cache[addr] = geo(addr)
            gp = cache[addr]
            if gp and km({"lat": glat, "lng": glng}, gp) <= 0.45:
                ok_addr = True
        if not ok_addr:
            if cat in ("food", "cafe", "bar"):
                dropped.append(name)
                continue
            addr = addr or (g.get("address") or "")

        hours, always = parse_hours(g.get("hours"))
        phone = phone_norm(d.get("phone") or g.get("phone"))
        if cat in ("food", "cafe", "bar") and not phone:
            dropped.append(name + " (전화없음)")
            continue

        region = region_of(addr, g.get("address"))
        dong = dong_of(addr, g.get("address"))
        kind = SLUG_KIND.get((x.get("via","").split("_")[-1]), "맛집" if cat == "food" else "카페" if cat == "cafe" else "술집")
        tags = []
        if dong:
            tags.append(dong)
        if always:
            tags.append("24시간")
        if hours and any(v and v[1] <= v[0] for v in hours.values()):
            tags.append("심야")
        if hours and not any(hours[d] for d in ("sat", "sun")):
            tags.append("주말휴무")
        if cat in ("medical", "pharmacy") and hours:
            if any(hours[d] and hours[d][1] >= "20:30" for d in ("mon", "tue", "wed", "thu", "fri")):
                tags.append("야간진료")
        tag_extra = {"cafe": "카페", "bar": "술집", "food": kind, "mart": "장보기",
                     "medical": "병의원", "pharmacy": "약국", "life": "행정·생활", "outing": "나들이"}
        if tag_extra.get(cat) and tag_extra[cat] not in tags:
            tags.insert(0, tag_extra[cat])

        pid = slugify(name)
        base, i = pid, 2
        while pid in seen_ids:
            pid = f"{base}-{i}"
            i += 1
        seen_ids.add(pid)

        hsum = hours_text(hours, always)
        sub = " · ".join([p for p in [dong, kind if cat in ("food", "cafe", "bar") else None] if p])
        if not sub:
            sub = {"medical": "병원", "pharmacy": "약국", "mart": "마트·시장", "life": "행정·생활",
                   "outing": "나들이"}.get(cat, "")

        desc_bits = []
        if addr:
            desc_bits.append(addr)
        if hsum:
            desc_bits.append(hsum)
        if phone:
            desc_bits.append("전화 " + phone)

        item = {
            "id": pid,
            "name": name,
            "cat": cat,
            "sub": sub,
            "region": region,
            "addr": addr,
            "phone": phone,
            "lat": round(glat, 6),
            "lng": round(glng, 6),
            "map": g.get("maps_url") or "",
            "hours": hours,
            "always": always,
            "hoursNote": "",
            "tags": tags[:6],
            "desc": " · ".join(desc_bits),
            "emergency": name in EMERGENCY,
            "free": False,
            "pick": False,
        }
        if g.get("rating"):
            item["rating"] = round(float(g["rating"]), 1)
            if g.get("rating_count"):
                item["ratingCount"] = g["rating_count"]
        if cat in ("medical", "pharmacy"):
            item["sub"] = {"medical": "병의원", "pharmacy": "약국"}[cat] + (f" · {dong}" if dong else "")
            if name in EMERGENCY:
                item["hoursNote"] = "응급실은 연중 24시간 운영"
        out.append(item)

    json.dump(cache, open(geo_cache_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"updated": "2026-12-02", "items": out},
              open(os.path.join(BASE, "data", "places.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("kept", len(out), Counter(i["cat"] for i in out))
    print("dropped", len(dropped), dropped[:25])
    nophone = [i["name"] for i in out if i["cat"] in ("medical", "mart", "life") and not i["phone"]]
    print("no phone (non-eat)", nophone)


if __name__ == "__main__":
    main()
