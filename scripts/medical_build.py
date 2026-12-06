#!/usr/bin/env python3
"""청주 병의원·약국 항목 생성 + places.json 병합.

입력 : data/medical/candidates.json, data/medical/panel/<id>.json, data/places.json
출력 : data/medical/new-items.json, (--write 시) data/places.json

사용: python3 scripts/medical_build.py [--write]
"""
import json, math, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MED = os.path.join(BASE, "data", "medical")
PANEL = os.path.join(MED, "panel")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_KR = {"mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토", "sun": "일"}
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

# 진료과 표기 정리
SUB_MAP = {
    "일반의원": "의원",
    "비뇨기과": "비뇨의학과",
    "통증클리닉": "마취통증의학과",
    "노인,요양병원": "요양병원",
    "한방병원": "한방병원",
    "항문외과": "대장항문외과",
    "대학병원": "종합병원",
    "응급실": "응급실",
    "결핵과": "결핵과",
    "건강검진": "건강검진",
}
KEEP_SUB = {
    "치과", "한의원", "내과", "피부과", "정형외과", "가정의학과", "이비인후과", "소아청소년과",
    "정신건강의학과", "산부인과", "안과", "신경외과", "성형외과", "외과", "재활의학과", "신경과",
    "종합병원", "병원", "요양병원", "한방병원", "대장항문외과", "마취통증의학과", "영상의학과",
    "병리과", "진단검사의학과", "응급의학과", "예방의학과", "핵의학과", "방사선종양학과",
    "결핵과", "건강검진", "치과병원", "한방재활의학과",
}

BAD_NAME = ("동물병원", "동물의료", "반려동물", "장례식장", "장묘", "주차장", "충전소", "은행",
            "보험", "약업사", "건재", "의료기기", "안경", "쉼터", "대피", "편의점", "부동산")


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
        val = ["00:00", "23:59"]  # 00:00~24:00 = 그날 24시간
    bt = (day_obj or {}).get("break_times_desc") or []
    parsed = []
    for b in bt:
        mb = re.match(r"(\d{1,2}:\d{2})\s*~\s*(\d{1,2}:\d{2})", b)
        if mb:
            parsed.append([to24(mb.group(1)), to24(mb.group(2))])
    if parsed:
        # 점심시간(11~15시 안에 시작)을 우선, 없으면 첫 휴게시간
        lunch = [x for x in parsed if 11 * 60 <= int(x[0][:2]) * 60 + int(x[0][3:]) <= 15 * 60]
        pick = lunch[0] if lunch else parsed[0]
        val += pick
    return val


def parse_hours(panel):
    """(hours dict|None, always bool). 카카오 주간 표에 없는 요일은 휴무로 본다."""
    oh = (panel or {}).get("open_hours") or {}
    wp = (oh.get("week_from_today") or {}).get("week_periods") or []
    per = {}
    for p in wp:
        for d in p.get("days") or []:
            desc = d.get("day_of_the_week_desc") or ""
            day = KR2DAY.get(desc[:1])
            if not day:
                continue
            if d.get("off_days_desc"):
                per[day] = []
                continue
            val = strip_break(d.get("on_days"))
            if val:
                per[day] = val
    if len(per) < 4:
        # 날짜 기준 표가 비어 있으면 "기본 영업시간"(요일 기준) 표를 쓴다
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
    if always:
        return "24시간"
    if not h:
        return ""
    if not any(h[d] for d in DAYS):
        return "휴무"
    wd = [h[d][:2] for d in ("mon", "tue", "wed", "thu", "fri") if h[d]]
    we = [h[d][:2] for d in ("sat", "sun") if h[d]]
    rng = lambda v: f"{v[0]}~{v[1]}"
    if wd and we and set(map(tuple, wd)) == set(map(tuple, we)):
        return "매일 " + rng(wd[0])
    parts = []
    if wd:
        parts.append(("평일 " + rng(wd[0])) if len(set(map(tuple, wd))) == 1 else "평일 " + "·".join(sorted({rng(x) for x in wd})))
    if we:
        parts.append(("주말 " + rng(we[0])) if len(set(map(tuple, we))) == 1 else "주말 " + "·".join(sorted({rng(x) for x in we})))
    closed = [DAY_KR[d] for d in DAYS if not h[d]]
    if closed and len(closed) <= 3:
        parts.append(" ".join(closed) + " 휴무")
    return ", ".join(parts)


def dong_of(panel, addr):
    r = ((panel or {}).get("summary") or {}).get("regions") or []
    if len(r) >= 3:
        nm = (r[-1].get("name") or "").strip()
        if nm and nm not in ("충북",) and not nm.startswith("청주시"):
            # '오창읍 주성리' 처럼 법정리가 붙어 오면 읍·면·동만 남긴다
            m = re.search(r"([가-힣0-9]{1,6}(?:읍|면|동))", nm)
            if m and not nm.endswith("가"):
                return m.group(1)
            return nm
    m = re.search(r"\(([가-힣0-9]{2,8}(?:동|읍|면|가))\)\s*$", addr or "")
    if m:
        return m.group(1)
    m = re.search(r"([가-힣]{2,6}(?:동|읍|면))(?:\s|\d|$)", addr or "")
    return m.group(1) if m else ""


def phone_of(panel, cand):
    for p in (panel or {}).get("summary", {}).get("phone_numbers") or []:
        if p.get("tel") and (p.get("type") or "").upper() != "FAX":
            return p["tel"].strip()
    tel = (cand.get("tel") or "").strip()
    return tel


def hours_flags(hours, always, hol):
    sat = bool(hours and hours["sat"])
    sun = bool(hours and hours["sun"])
    night = False
    if hours:
        for d in ("mon", "tue", "wed", "thu", "fri"):
            v = hours[d]
            if not v:
                continue
            o, c = int(v[0][:2]) * 60 + int(v[0][3:]), int(v[1][:2]) * 60 + int(v[1][3:])
            if c <= o or c >= 20 * 60 + 30:
                night = True
    return sat, sun, night


def holiday_pharmacy(panel):
    oh = (panel or {}).get("open_hours") or {}
    for p in (oh.get("all") or {}).get("periods") or []:
        if p.get("period_title") == "기본 영업시간":
            continue
        for d in p.get("days") or []:
            if (d.get("on_days") or {}).get("start_end_time_desc"):
                return True
    return False


def classify(panel, cand):
    """('medical'|'pharmacy', sub) 또는 ('er', None) 또는 None."""
    s = (panel or {}).get("summary") or {}
    c = s.get("category") or {}
    n1, n2, n3 = c.get("name1") or "", c.get("name2") or "", c.get("name3") or ""
    name = s.get("name") or cand.get("name") or ""
    if any(b in name for b in BAD_NAME):
        return None
    if n2 == "응급실" or n3 == "응급실":
        return ("er", None)
    if n1 != "의료,건강":
        return None
    if n2 == "약국":
        return ("pharmacy", "약국")
    if n2 == "한약국,한약방":
        return ("pharmacy", "한약국")
    if n2 == "보건소":
        if n3 == "보건진료소":
            return ("medical", "보건진료소")
        if n3 == "보건지소":
            return ("medical", "보건지소")
        return ("medical", "보건소")
    if n2 != "병원":
        return None
    if n3 in (None, "", "일반의원", "병원", "의원"):
        # 이름으로 진료과 추정
        for kw, sub in (("치과", "치과"), ("한의원", "한의원"), ("소아", "소아청소년과"),
                        ("이비인후과", "이비인후과"), ("피부과", "피부과"), ("안과", "안과"),
                        ("정형외과", "정형외과"), ("내과", "내과"), ("산부인과", "산부인과"),
                        ("신경외과", "신경외과"), ("비뇨", "비뇨의학과"), ("정신", "정신건강의학과"),
                        ("재활", "재활의학과"), ("가정의학", "가정의학과"), ("한방", "한방병원")):
            if kw in name:
                return ("medical", sub)
        if n3 in ("병원", "의원"):
            return ("medical", n3)
        if name.endswith("병원"):
            return ("medical", "병원")
        return ("medical", "의원")
    sub = SUB_MAP.get(n3, n3)
    if sub not in KEEP_SUB and not n3.endswith("과") and n3 not in ("한의원", "치과"):
        # 카카오에만 있는 세부 분류는 그대로 두되 진료과 형태만 허용
        if "요양" in n3:
            sub = "요양병원"
        elif "치과" in n3:
            sub = "치과"
        elif "한의" in n3:
            sub = "한의원"
        else:
            sub = n3
    return ("medical", sub)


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
    cands = json.load(open(os.path.join(MED, "candidates.json"), encoding="utf-8"))
    places_doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    existing = places_doc["items"]

    # 응급실 표지
    ers = []
    rows = []
    for c in cands:
        pid = str(c.get("confirmid") or "")
        if not pid:
            continue
        panel = load_panel(pid)
        if not panel:
            continue
        s = panel.get("summary") or {}
        if s.get("status") not in (None, "Y"):
            continue
        kind = classify(panel, c)
        if not kind:
            continue
        if kind[0] == "er":
            pt = s.get("point") or {}
            if pt.get("lat"):
                ers.append({"name": s.get("name") or "", "lat": pt["lat"], "lng": pt["lon"]})
            continue
        name = (s.get("name") or c.get("name") or "").strip()
        rows.append({"pid": pid, "panel": panel, "cand": c, "cat": kind[0], "sub": kind[1],
                     "name": name, "review": int(c.get("reviewCount") or 0)})

    # 이름이 짧고(대표 명칭) 후기가 많은 항목을 먼저 넣는다
    rows.sort(key=lambda r: (len(norm(r["name"])), -r["review"]))

    def is_dup(pos, name, pool):
        for e in pool:
            if abs(e["lat"] - pos[0]) > 0.02 or abs(e["lng"] - pos[1]) > 0.02:
                continue
            if km({"lat": e["lat"], "lng": e["lng"]}, {"lat": pos[0], "lng": pos[1]}) > 0.2:
                continue
            a, b = norm(e["name"]), norm(name)
            if a == b:
                return True
            if len(a) >= 4 and len(b) >= 4 and (a in b or b in a):
                return True
        return False

    out, dropped = [], Counter()
    seen = [{"name": p["name"], "lat": p["lat"], "lng": p["lng"]} for p in existing]
    for r in rows:
        s = r["panel"].get("summary") or {}
        pt = s.get("point") or {}
        lat, lng = pt.get("lat"), pt.get("lon")
        if not lat or not lng:
            dropped["좌표없음"] += 1
            continue
        addr = ((s.get("address") or {}).get("road") or (s.get("address") or {}).get("disp") or "").strip()
        addr = re.sub(r"\s*\([^)]*\)\s*$", "", addr)
        if not addr:
            dropped["주소없음"] += 1
            continue
        if is_dup((lat, lng), r["name"], seen):
            dropped["중복"] += 1
            continue
        dong = dong_of(r["panel"], addr)
        region = region_of(addr, dong)
        hours, always = parse_hours(r["panel"])
        phone = phone_of(r["panel"], r["cand"])
        sat, sun, night = hours_flags(hours, always, False)
        er = any(km({"lat": lat, "lng": lng}, e) < 0.4 and (norm(e["name"]).find(norm(r["name"])) >= 0 or norm(r["name"]).find(norm(e["name"])) >= 0) for e in ers) if ers else False
        hol = r["cat"] == "pharmacy" and holiday_pharmacy(r["panel"])

        tags = [r["sub"]]
        # 카드에는 앞 3개 태그만 보이므로 눈에 띄어야 하는 표시를 앞에 둔다
        if er:
            tags.append("응급실")
        if always:
            tags.append("24시간")
        if night:
            tags.append("야간진료")
        if hol:
            tags.append("공휴일약국")
        if hours and (sat or sun):
            tags.append("주말진료")
        if hours and not sat and not sun:
            tags.append("주말휴무")
        if dong:
            tags.append(dong)
        if r["cat"] == "medical":
            tags.append("병의원")
        else:
            tags.append("약국")
        seen_t, uniq = set(), []
        for t in tags:
            if t and t not in seen_t:
                seen_t.add(t)
                uniq.append(t)

        hsum = hours_text(hours, always)
        desc_bits = [addr]
        if hsum:
            desc_bits.append(hsum)
        if phone:
            desc_bits.append("전화 " + phone)

        item = {
            "id": None,
            "name": r["name"],
            "cat": r["cat"],
            "sub": r["sub"],
            "region": region,
            "addr": addr,
            "phone": phone or None,
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "map": f"https://place.map.kakao.com/{r['pid']}",
            "hours": hours,
            "always": always,
            "hoursNote": "" if hours or always else "카카오맵에 영업시간 미등록 — 방문 전 전화 확인",
            "tags": uniq[:8],
            "desc": " · ".join(desc_bits),
            "emergency": bool(er),
            "free": False,
            "pick": False,
        }
        rating = r["cand"].get("rating_average")
        reviews = r["cand"].get("reviewCount")
        if isinstance(rating, (int, float)) and rating:
            item["rating"] = round(float(rating), 1)
            votes = r["cand"].get("rating_count")
            rv = int(reviews) if str(reviews).isdigit() and int(reviews) > 0 else 0
            item["ratingCount"] = rv or (int(votes) if str(votes).isdigit() and int(votes) > 0 else 0)
            item["ratingVotes"] = int(votes) if str(votes).isdigit() and int(votes) > 0 else None
            item["ratingSource"] = "kakao"
        else:
            item["rating"] = None
            item["ratingCount"] = None
            item["ratingVotes"] = None
            item["ratingSource"] = None
        item["kakaoId"] = r["pid"]
        out.append(item)
        seen.append({"name": r["name"], "lat": item["lat"], "lng": item["lng"]})

    return out, dropped, ers


def main():
    write = "--write" in sys.argv
    items, dropped, ers = build()
    paths = os.path.join(BASE, "data", "places.json")
    places_doc = json.load(open(paths, encoding="utf-8"))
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

    json.dump(items, open(os.path.join(MED, "new-items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("새 항목", len(items), "· 의원", sum(1 for i in items if i["cat"] == "medical"), "· 약국", sum(1 for i in items if i["cat"] == "pharmacy"))
    print("제외", dict(dropped), "· 응급실 표지", len(ers))
    print(Counter(i["region"] for i in items))
    print("진료과", Counter(i["sub"] for i in items).most_common(20))
    print("영업시간 있음", sum(1 for i in items if i["hours"] or i["always"]), "· 전화 있음", sum(1 for i in items if i["phone"]), "· 별점", sum(1 for i in items if i["rating"]))
    print("주말진료", sum(1 for i in items if "주말진료" in i["tags"]), "· 야간진료", sum(1 for i in items if "야간진료" in i["tags"]),
          "· 응급실", sum(1 for i in items if i["emergency"]), "· 공휴일약국", sum(1 for i in items if "공휴일약국" in i["tags"]))

    # 기존 병의원·약국 정리 + 비어 있는 시간/전화 보강
    fixed = {"sub": 0, "hours": 0, "phone": 0, "er": 0, "tag": 0}
    cand_by_pid = {}
    for it in items:
        cand_by_pid[it["kakaoId"]] = it
    for p in existing:
        if p["cat"] not in ("medical", "pharmacy"):
            continue
        sub = p.get("sub") or ""
        tags = list(p.get("tags") or [])
        if "·" in sub:
            parts = [x.strip() for x in sub.split("·") if x.strip()]
            dept = parts[-1] if parts else ""
            dong = parts[0] if len(parts) > 1 else ""
            p["sub"] = SUB_MAP.get(dept, dept)
            if dong and dong not in tags:
                tags.append(dong)
            fixed["sub"] += 1
        if "Uncheon동" in tags:
            tags = ["운천동" if t == "Uncheon동" else t for t in tags]
            fixed["sub"] += 1
        if p["cat"] == "medical" and "병의원" not in tags:
            tags.append("병의원")
        p["tags"] = tags[:8]
        # 응급실 표지
        if p["cat"] == "medical" and any(km({"lat": p["lat"], "lng": p["lng"]}, e) < 0.4 and (norm(e["name"]).find(norm(p["name"])) >= 0 or norm(p["name"]).find(norm(e["name"])) >= 0) for e in ers):
            if not p.get("emergency"):
                p["emergency"] = True
                fixed["er"] += 1
            if "응급실" not in p["tags"]:
                p["tags"] = (p["tags"] + ["응급실"])[:8]
        # 같은 장소의 카카오 장소 상세로 빈 값만 보강
        it = cand_by_pid.get(p.get("kakaoId"))
        if it is None:
            for cand in items:
                if abs(cand["lat"] - p["lat"]) < 0.002 and abs(cand["lng"] - p["lng"]) < 0.002 and norm(cand["name"]) == norm(p["name"]):
                    it = cand
                    break
        if it:
            if not p.get("hours") and not p.get("always") and it.get("hours"):
                p["hours"] = it["hours"]
                p["hoursNote"] = ""
                fixed["hours"] += 1
            if not p.get("phone") and it.get("phone"):
                p["phone"] = it["phone"]
                fixed["phone"] += 1
            if not p.get("rating") and it.get("rating"):
                p["rating"] = it["rating"]
                p["ratingCount"] = it["ratingCount"]
                p["ratingVotes"] = it.get("ratingVotes")
                p["ratingSource"] = "kakao"
                fixed["tag"] += 1
    print("기존 병의원·약국 보강", fixed)

    if write:
        allitems = existing + items
        doc = {"updated": "2026-12-03", "items": allitems}
        with open(paths, "w", encoding="utf-8") as f:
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
