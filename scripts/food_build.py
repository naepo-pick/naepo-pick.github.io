#!/usr/bin/env python3
"""청주 식당·맛집(food) · 술집·야식(bar) 항목 생성 + places.json 병합.

입력 : data/food/candidates-sel.json, data/food/panel/<id>.json, data/places.json
출력 : data/food/new-items.json, (--write 시) data/places.json · data/meta.json

사용: python3 scripts/food_build.py [--write]
"""
import json, math, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOD = os.path.join(BASE, "data", "food")
PANEL = os.path.join(FOOD, "panel")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_KR = {"mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토", "sun": "일"}
KR2DAY = {"일": "sun", "월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat"}

REGION_GU = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}
DONG_REGION = {
    "성안동": "sangdang", "중앙동": "sangdang", "수동": "sangdang", "우암동": "sangdang",
    "탑대성동": "sangdang", "금천동": "sangdang", "영운동": "sangdang", "용암동": "sangdang",
    "용담명암산성동": "sangdang", "문의면": "sangdang", "미원면": "sangdang", "낭성면": "sangdang",
    "가덕면": "sangdang", "남일면": "sangdang", "용담동": "sangdang", "명암동": "sangdang",
    "산성동": "sangdang", "용정동": "sangdang", "방서동": "sangdang", "평촌동": "sangdang",
    "지북동": "sangdang", "월오동": "sangdang", "운동동": "sangdang",
    "사직동": "seowon", "사창동": "seowon", "모충동": "seowon", "수곡동": "seowon",
    "분평동": "seowon", "산남동": "seowon", "성화개신죽림동": "seowon", "개신동": "seowon",
    "죽림동": "seowon", "남이면": "seowon", "현도면": "seowon", "성화동": "seowon",
    "복대동": "heungdeok", "가경동": "heungdeok", "봉명동": "heungdeok", "운천신봉동": "heungdeok",
    "강서동": "heungdeok", "비하동": "heungdeok", "송정동": "heungdeok", "석곡동": "heungdeok",
    "오송읍": "heungdeok", "강내면": "heungdeok", "옥산면": "heungdeok", "운천동": "heungdeok",
    "신봉동": "heungdeok",
    "내덕동": "cheongwon", "율량동": "cheongwon", "주성동": "cheongwon", "오근장동": "cheongwon",
    "오창읍": "cheongwon", "내수읍": "cheongwon", "북이면": "cheongwon", "사천동": "cheongwon",
    "율량사천동": "cheongwon",
}

BAD_NAME = ("주차장", "충전소", "편의점", "부동산", "노래방", "PC방", "피시방", "당구장", "볼링",
            "은행", "약국", "마트", "슈퍼", "정육점", "식자재", "도매", "판매", "체험", "공장",
            "본사", "물류", "학원", "스터디", "셀프빨래방", "빨래방", "키즈", "놀이터", "공원",
            "병원", "의원", "약국", "장례", "숙박", "모텔", "호텔", "펜션")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~ㆍ]", "", str(s or "")).lower()


def km(a, b):
    R = 6371
    dlat = math.radians(b["lat"] - a["lat"])
    dlng = math.radians(b["lng"] - a["lng"])
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a["lat"])) * math.cos(math.radians(b["lat"])) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def region_of(addr, dong):
    for k, v in REGION_GU.items():
        if k in (addr or ""):
            return v
    if dong in DONG_REGION:
        return DONG_REGION[dong]
    for k, v in DONG_REGION.items():
        if k in (addr or ""):
            return v
    return "heungdeok"


def to24(s):
    h, m = s.split(":")
    h = int(h)
    if h >= 24:
        h -= 24
    return f"{h:02d}:{int(m):02d}"


def strip_break(day_obj):
    se = ((day_obj or {}).get("start_end_time_desc") or "").strip()
    m = re.match(r"(\d{1,2}:\d{2})\s*~\s*(\d{1,2}:\d{2})", se)
    if not m:
        return None
    val = [to24(m.group(1)), to24(m.group(2))]
    if val == ["00:00", "00:00"] and "24:00" in se:
        val = ["00:00", "23:59"]
    bt = (day_obj or {}).get("break_times_desc") or []
    parsed = []
    for b in bt:
        mb = re.match(r"(\d{1,2}:\d{2})\s*~\s*(\d{1,2}:\d{2})", b)
        if mb:
            parsed.append([to24(mb.group(1)), to24(mb.group(2))])
    if parsed:
        lunch = [x for x in parsed if 11 * 60 <= int(x[0][:2]) * 60 + int(x[0][3:]) <= 15 * 60]
        pick = lunch[0] if lunch else parsed[0]
        val += pick
    return val


def parse_hours(panel):
    oh = (panel or {}).get("open_hours") or {}
    wp = (oh.get("week_from_today") or {}).get("week_periods") or []
    per = {}
    for p in wp:
        for d in p.get("days") or []:
            day = KR2DAY.get((d.get("day_of_the_week_desc") or "")[:1])
            if not day:
                continue
            if d.get("off_days_desc"):
                per[day] = []
                continue
            val = strip_break(d.get("on_days"))
            if val:
                per[day] = val
    if len(per) < 4:
        for p in (oh.get("all") or {}).get("periods") or []:
            if p.get("period_title") != "기본 영업시간":
                continue
            for d in p.get("days") or []:
                day = KR2DAY.get((d.get("day_of_the_week") or "")[:1])
                if not day:
                    continue
                val = strip_break(d.get("on_days"))
                if val:
                    per[day] = val
    if len(per) < 4:
        return None, False
    hours = {d: per.get(d, []) for d in DAYS}
    if not any(hours[d] for d in DAYS):
        return None, False
    if all(hours[d] and hours[d][:2] == ["00:00", "00:00"] for d in DAYS):
        return None, True
    if all(hours[d] and hours[d][:2] == ["00:00", "23:59"] for d in DAYS):
        return None, True
    return hours, False


def hours_text(h, always):
    """요일별 영업시간을 같은 시간끼리 묶어 짧게 표시한다."""
    if always:
        return "24시간"
    if not h:
        return ""
    if not any(h[d] for d in DAYS):
        return "휴무"
    rng = lambda v: f"{v[0]}~{v[1]}"
    runs, i = [], 0
    while i < 7:
        j = i
        while j + 1 < 7 and h[DAYS[j + 1]] == h[DAYS[i]]:
            j += 1
        runs.append((i, j, h[DAYS[i]]))
        i = j + 1
    if len(runs) == 1 and runs[0][2]:
        return "매일 " + rng(runs[0][2])
    parts = []
    for i, j, v in runs:
        span = "매일" if (i == 0 and j == 6) else (DAY_KR[DAYS[i]] if i == j else f"{DAY_KR[DAYS[i]]}~{DAY_KR[DAYS[j]]}")
        parts.append(f"{span} {rng(v)}" if v else f"{span} 휴무")
    if len(parts) > 4:
        # 요일마다 따로 노는 경우 휴무일만 덧붙여 짧게
        open_runs = [p for p in parts if not p.endswith("휴무")]
        closed = [p.split()[0] for p in parts if p.endswith("휴무")]
        if len(open_runs) == 1:
            return open_runs[0] + (" (" + " ".join(closed) + " 휴무)" if closed else "")
    return ", ".join(parts)


def dong_of(panel, addr):
    r = ((panel or {}).get("summary") or {}).get("regions") or []
    if len(r) >= 3:
        nm = (r[-1].get("name") or "").strip()
        if nm and nm not in ("충북",) and not nm.startswith("청주시"):
            m = re.search(r"([가-힣0-9]{1,6}(?:읍|면|동))", nm)
            if m and not nm.endswith("가"):
                return m.group(1)
            return nm
    m = re.search(r"\(([가-힣0-9]{2,8}(?:동|읍|면|가))\)\s*$", addr or "")
    if m:
        return m.group(1)
    m = re.search(r"([가-힣]{2,6}(?:동|읍|면))(?:[^\w]|$)", addr or "")
    return m.group(1) if m else ""


def phone_of(panel, cand):
    for p in (panel or {}).get("summary", {}).get("phone_numbers") or []:
        if p.get("tel") and (p.get("type") or "").upper() != "FAX":
            return p["tel"].strip()
    return (cand.get("tel") or "").strip()


# n2(업종)별로 n3(세부 분류)를 사이트 표기로 바꾼다. 표에 없는 n3는 브랜드명으로 보고 상위 업종을 쓴다.
CAT_SUB = {
    "한식": {"육류,고기": "고기·구이", "해물,생선": "회·해산물", "국수": "국수·칼국수",
             "찌개,전골": "찌개·전골", "순대": "순대국", "국밥": "국밥·해장", "해장국": "국밥·해장",
             "감자탕": "감자탕", "냉면": "냉면", "사철탕,영양탕": "탕·보양식", "두부전문점": "두부",
             "한정식": "한정식", "곰탕": "곰탕·설렁탕", "설렁탕": "곰탕·설렁탕", "죽": "죽",
             "쌈밥": "쌈밥", "주먹밥": "김밥·주먹밥", "수제비": "수제비"},
    "중식": {"중국요리": "중식", "양꼬치": "양꼬치"},
    "일식": {"돈까스,우동": "돈까스·우동", "초밥,롤": "초밥", "참치회": "참치·회", "일식집": "일식",
             "일본식라면": "라멘", "면식당": "소바·우동"},
    "양식": {"피자": "피자", "이탈리안": "이탈리안", "햄버거": "햄버거", "멕시칸,브라질": "멕시칸",
             "스테이크,립": "스테이크", "스페인음식": "스페인음식"},
    "분식": {"떡볶이": "분식"},
    "아시아음식": {"동남아음식": "아시안", "인도음식": "인도음식", "튀르키예음식": "튀르키예음식"},
    "퓨전요리": {"퓨전한식": "퓨전한식", "퓨전일식": "퓨전일식"},
    "뷔페": {"한식뷔페": "한식뷔페", "해산물뷔페": "해산물뷔페", "고기뷔페": "고기뷔페"},
    "술집": {"호프,요리주점": "호프·요리주점", "실내포장마차": "포차", "일본식주점": "이자카야",
             "오뎅바": "오뎅바", "칵테일바": "칵테일바", "와인바": "와인바", "바(BAR)": "바"},
}
DEFAULT_SUB = {
    "한식": "한식", "중식": "중식", "일식": "일식", "양식": "양식", "분식": "분식",
    "아시아음식": "아시안", "퓨전요리": "퓨전요리", "뷔페": "뷔페", "술집": "술집", "야식": "야식",
    "치킨": "치킨", "패스트푸드": "패스트푸드", "도시락": "도시락", "샐러드": "샐러드",
    "샤브샤브": "샤브샤브", "패밀리레스토랑": "패밀리레스토랑", "기사식당": "기사식당",
    "푸드코트": "푸드코트", "구내식당": "구내식당", "철판요리": "철판요리",
}

# 세부 분류가 비어 있을 때 이름에서 장르를 읽는다(확실한 단어만).
NAME_RULES = [
    (("족발", "보쌈"), "족발·보쌈"), (("감자탕",), "감자탕"), (("순대",), "순대국"),
    (("해장",), "국밥·해장"), (("국밥",), "국밥·해장"), (("찌개", "전골"), "찌개·전골"),
    (("곱창", "막창"), "곱창·막창"), (("닭발",), "닭발"), (("닭갈비",), "닭갈비"),
    (("찜닭",), "찜닭"), (("치킨", "통닭"), "치킨"), (("초밥", "스시"), "초밥"),
    (("라멘",), "라멘"), (("돈까스", "돈가스"), "돈까스·우동"), (("쌀국수",), "쌀국수"),
    (("칼국수",), "국수·칼국수"), (("국수", "소바", "우동"), "국수·칼국수"),
    (("냉면", "막국수"), "냉면"), (("짬뽕", "중화"), "중식"), (("마라탕", "마라"), "마라탕"),
    (("양꼬치",), "양꼬치"), (("피자",), "피자"), (("파스타", "이탈리안"), "이탈리안"),
    (("스테이크",), "스테이크"), (("버거",), "햄버거"), (("김밥", "분식", "떡볶이", "만두"), "분식"),
    (("횟집", "활어", "물회", "조개구이"), "회·해산물"), (("장어",), "장어"), (("오리",), "오리"),
    (("백반", "한정식"), "한정식"), (("뷔페",), "뷔페"), (("브런치",), "브런치"),
    (("이자카야",), "이자카야"), (("포차",), "포차"), (("호프", "맥주", "사케", "하이볼"), "호프·요리주점"),
]
NAME_OK_N2 = (None, "한식", "분식", "중식", "일식", "양식", "아시아음식", "퓨전요리")


def genre_of(name2, name3, name=""):
    """세부 분류 → 표시용 장르. 브랜드명은 상위 업종으로, 뭉뚱그린 분류는 이름으로 보정."""
    n2 = name2 or ""
    n3 = name3 or ""
    if n3 and n3 in CAT_SUB.get(n2, {}):
        genre = CAT_SUB[n2][n3]
    elif n3:
        genre = DEFAULT_SUB.get(n2, "맛집")
    else:
        if n2 in NAME_OK_N2:
            for kws, sub in NAME_RULES:
                if any(k in name for k in kws):
                    return sub
        genre = DEFAULT_SUB.get(n2, "맛집")
    # '육류,고기'·'해물,생선'처럼 뭉뚱그린 분류는 이름의 확실한 단어를 우선한다
    if genre in ("고기·구이", "회·해산물", "한식", "국수·칼국수", "찌개·전골"):
        for kws, sub in NAME_RULES:
            if any(k in name for k in kws) and sub != genre:
                return sub
    return genre


def slugify(name):
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "-", name).strip("-").lower()
    return s[:40] or "place"


def load_panel(pid):
    p = os.path.join(PANEL, f"{pid}.json")
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def build():
    cands = json.load(open(os.path.join(FOOD, "candidates-sel.json"), encoding="utf-8"))
    places_doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    existing = places_doc["items"]

    rows = []
    drop = Counter()
    for c in cands:
        pid = str(c.get("confirmid") or "")
        if not pid:
            continue
        panel = load_panel(pid)
        if not panel:
            drop["panel없음"] += 1
            continue
        s = panel.get("summary") or {}
        if s.get("status") not in (None, "Y"):
            drop["영업종료"] += 1
            continue
        cat = s.get("category") or {}
        n1, n2, n3 = cat.get("name1") or "", cat.get("name2") or "", cat.get("name3") or ""
        if n1 != "음식점":
            drop["음식점아님"] += 1
            continue
        name = (s.get("name") or c.get("name") or "").strip()
        if not name or any(b in name for b in BAD_NAME):
            drop["이름제외"] += 1
            continue
        if n2 in ("카페", "간식", ""):
            drop["카페·간식"] += 1
            continue
        ccat = "bar" if n2 in ("술집", "야식") else "food"
        phone = phone_of(panel, c)
        if not phone:
            drop["전화없음"] += 1
            continue
        pt = s.get("point") or {}
        lat, lng = pt.get("lat") or c.get("lat"), pt.get("lon") or c.get("lon")
        if not lat or not lng:
            drop["좌표없음"] += 1
            continue
        addr = ((s.get("address") or {}).get("road") or (s.get("address") or {}).get("disp") or "").strip()
        addr = re.sub(r"\s*\([^)]*\)\s*$", "", addr)
        if not addr:
            drop["주소없음"] += 1
            continue
        rows.append({"pid": pid, "panel": panel, "cand": c, "cat": ccat, "name": name,
                     "n2": n2, "n3": n3, "phone": phone, "lat": float(lat), "lng": float(lng),
                     "addr": addr, "review": int(c.get("reviewCount") or 0)})

    # 같은 후보 목록 안의 중복(이름+좌표) 정리, 후기 많은 곳을 남긴다
    rows.sort(key=lambda r: (-r["review"], len(norm(r["name"]))))
    seen = [{"name": p["name"], "lat": p["lat"], "lng": p["lng"]} for p in existing]
    out = []
    for r in rows:
        pos = {"lat": r["lat"], "lng": r["lng"]}
        dup = False
        for e in seen:
            if abs(e["lat"] - pos["lat"]) > 0.02 or abs(e["lng"] - pos["lng"]) > 0.02:
                continue
            if km(e, pos) > 0.2:
                continue
            a, b = norm(e["name"]), norm(r["name"])
            if a == b or (len(a) >= 4 and len(b) >= 4 and (a in b or b in a)):
                dup = True
                break
        if dup:
            drop["중복"] += 1
            continue
        seen.append({"name": r["name"], "lat": r["lat"], "lng": r["lng"]})
        out.append(r)

    items = []
    for r in out:
        panel, cand = r["panel"], r["cand"]
        dong = dong_of(panel, r["addr"])
        region = region_of(r["addr"], dong)
        hours, always = parse_hours(panel)
        genre = genre_of(r["n2"], r["n3"], r["name"])
        gtag = genre
        sat = bool(hours and hours["sat"])
        sun = bool(hours and hours["sun"])
        night = False
        if hours:
            for d in ("mon", "tue", "wed", "thu", "fri", "sat"):
                v = hours[d]
                if not v:
                    continue
                o = int(v[0][:2]) * 60 + int(v[0][3:])
                c = int(v[1][:2]) * 60 + int(v[1][3:])
                if c <= o or c >= 23 * 60 + 30:
                    night = True
        tags = [gtag]
        if r["cat"] == "bar" and gtag not in ("야식",):
            pass
        if always:
            tags.append("24시간")
        if night:
            tags.append("심야")
        if r["cat"] == "bar" and genre == "술집":
            tags.append("야식" if r["n2"] == "야식" else "술집")
        if hours and sat and sun:
            tags.append("주말영업")
        if dong:
            tags.append(dong)
        seen_t, uniq = set(), []
        for t in tags:
            if t and t not in seen_t:
                seen_t.add(t)
                uniq.append(t)

        hsum = hours_text(hours, always)
        desc_bits = [r["addr"]]
        if hsum:
            desc_bits.append(hsum)
        desc_bits.append("전화 " + r["phone"])

        item = {
            "id": None,
            "name": r["name"],
            "cat": r["cat"],
            "sub": " · ".join([x for x in (dong, genre) if x]),
            "region": region,
            "addr": r["addr"],
            "phone": r["phone"],
            "lat": round(r["lat"], 6),
            "lng": round(r["lng"], 6),
            "map": f"https://place.map.kakao.com/{r['pid']}",
            "hours": hours,
            "always": always,
            "hoursNote": "" if hours or always else "카카오맵에 영업시간 미등록 — 방문 전 전화 확인",
            "tags": uniq[:6],
            "desc": " · ".join(desc_bits),
            "emergency": False,
            "free": False,
            "pick": False,
        }
        rating = cand.get("rating_average")
        reviews = cand.get("reviewCount")
        if isinstance(rating, (int, float)) and rating:
            item["rating"] = round(float(rating), 1)
            votes = cand.get("rating_count")
            item["ratingCount"] = int(reviews) if str(reviews).isdigit() and int(reviews) > 0 else (int(votes) if str(votes).isdigit() and int(votes) > 0 else 0)
            item["ratingVotes"] = int(votes) if str(votes).isdigit() and int(votes) > 0 else None
            item["ratingSource"] = "kakao"
        else:
            item["rating"] = None
            item["ratingCount"] = None
            item["ratingVotes"] = None
            item["ratingSource"] = None
        item["kakaoId"] = r["pid"]
        items.append(item)
    return items, drop


def main():
    write = "--write" in sys.argv
    items, drop = build()
    places_path = os.path.join(BASE, "data", "places.json")
    places_doc = json.load(open(places_path, encoding="utf-8"))
    existing = places_doc["items"]

    ids = {p["id"] for p in existing}
    for it in items:
        base = slugify(it["name"])
        pid, i = base, 2
        while pid in ids:
            pid = f"{base}-{i}"
            i += 1
        ids.add(pid)
        it["id"] = pid

    json.dump(items, open(os.path.join(FOOD, "new-items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    food = [i for i in items if i["cat"] == "food"]
    bar = [i for i in items if i["cat"] == "bar"]
    print("새 항목", len(items), "· food", len(food), "· bar", len(bar))
    print("제외", dict(drop))
    print("지역", Counter(i["region"] for i in items))
    print("장르 food", Counter(i["sub"].split(" · ")[-1] for i in food).most_common(30))
    print("장르 bar", Counter(i["sub"].split(" · ")[-1] for i in bar).most_common(20))
    print("영업시간 있음", sum(1 for i in items if i["hours"] or i["always"]), "· 별점", sum(1 for i in items if i["rating"]),
          "· 24시간", sum(1 for i in items if i["always"]), "· 심야", sum(1 for i in items if "심야" in i["tags"]))
    print("동 없음", sum(1 for i in items if not i["sub"].split(" · ")[0]))

    if write:
        allitems = existing + items
        doc = {"updated": "2026-12-03", "items": allitems}
        with open(places_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("places.json 갱신", len(allitems))
        meta_path = os.path.join(BASE, "data", "meta.json")
        meta = json.load(open(meta_path, encoding="utf-8"))
        meta["placeCount"] = len(allitems)
        meta["updated"] = "2026-12-03"
        json.dump(meta, open(meta_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("meta.json placeCount", meta["placeCount"])


if __name__ == "__main__":
    main()
