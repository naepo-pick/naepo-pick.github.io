#!/usr/bin/env python3
"""청주 공공기관(생활·행정) 데이터를 places.json 에 병합한다.

입력: data/life/spec.json, data/life/panel/<confirmid>.json, data/life/maps/<name>.json
사용: python3 scripts/life_build.py --write [--report]
"""
import json
import os
import re
import sys
from urllib.parse import quote

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFE = os.path.join(BASE, "data", "life")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
KR = {"월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat", "일": "sun"}
KRN = {"mon": "월", "tue": "화", "wed": "수", "thu": "목", "fri": "금", "sat": "토", "sun": "일"}
REGION_OF = [("상당구", "sangdang"), ("서원구", "seowon"), ("흥덕구", "heungdeok"), ("청원구", "cheongwon")]
ALWAYS = ("경찰서", "지구대", "파출소", "소방서", "119안전센터")


def slug(s):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", s)[:60]


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/']", "", str(s or "")).lower()


def region_of(addr):
    for key, val in REGION_OF:
        if key in addr:
            return val
    return None


def dong_of(addr):
    m = re.search(r"청주시\s+\S+구\s+(\S+(?:읍|면|동))\s", addr + " ")
    if m:
        return m.group(1)
    m = re.search(r"청주시\s+(\S+(?:읍|면|동))", addr)
    return m.group(1) if m else ""


def load_maps(name):
    p = os.path.join(LIFE, "maps", slug(name) + ".json")
    if not os.path.exists(p):
        return {}
    return json.load(open(p, encoding="utf-8"))


def pick_kakao(m, spec):
    best = None
    for p in m.get("places", []):
        if p.get("source") != "Kakao Map":
            continue
        if spec.get("confirmid") and str(p.get("place_id")) == str(spec["confirmid"]):
            return p
        a = p.get("address") or ""
        if "청주" not in a:
            continue
        if norm(p.get("name")) == norm(spec["name"]) or norm(spec["name"]) in norm(p.get("name")) or norm(p.get("name")) in norm(spec["name"]):
            if best is None:
                best = p
    return best


def pick_google(m, spec):
    for p in m.get("places", []):
        if p.get("source") != "Google Maps":
            continue
        if norm(spec["name"]) and (norm(p.get("name")) == norm(spec["name"]) or norm(spec["name"]) in norm(p.get("name"))):
            return p
    return None


def parse_range(txt):
    t = txt.replace("\u202f", " ").replace("\u2009", " ")
    t = t.replace("~", "~")
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*~\s*(\d{1,2}):(\d{2})", txt)
    if not m:
        return None
    o = f"{int(m.group(1)):02d}:{m.group(2)}"
    c = f"{int(m.group(3)):02d}:{m.group(4)}"
    return [o, c]


def hours_from_panel(cid):
    p = os.path.join(LIFE, "panel", f"{cid}.json")
    if not cid or not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    oh = (d.get("open_hours") or {}).get("all") or {}
    periods = oh.get("periods") or []
    per = {k: None for k in DAYS}
    for period in periods:
        for day in period.get("days") or []:
            k = KR.get(str(day.get("day_of_the_week", "")).strip())
            if not k or per[k] is not None:
                continue
            on = day.get("on_days") or {}
            rng = on.get("start_end_time_desc") or ""
            if not rng:
                per[k] = []
                continue
            if "24시간" in rng:
                per[k] = ["00:00", "24:00"]
                continue
            r = parse_range(rng)
            if not r:
                per[k] = []
                continue
            brk = []
            for b in on.get("break_times_desc") or []:
                rb = parse_range(b)
                if rb:
                    brk = rb
                    break
            per[k] = r + brk
    if all(v is None for v in per.values()):
        return None
    if all(v and v[:2] == ["00:00", "24:00"] for v in per.values()):
        return "always"
    return {k: (per[k] or []) for k in DAYS}


def hours_from_google(g):
    if not g or not g.get("hours"):
        return None
    per = {}
    for line in g["hours"]:
        if ":" not in line:
            continue
        day, val = line.split(":", 1)
        k = {"Monday": "mon", "Tuesday": "tue", "Wednesday": "wed", "Thursday": "thu",
             "Friday": "fri", "Saturday": "sat", "Sunday": "sun"}.get(day.strip())
        if not k:
            continue
        if "Closed" in val or "closed" in val:
            per[k] = []
            continue
        m = re.search(r"(\d{1,2})(?::(\d{2}))?\s*([AP]M)\s*[–-]\s*(\d{1,2})(?::(\d{2}))?\s*([AP]M)", val.replace("\u202f", " ").replace("\u2009", " "))
        if not m:
            per[k] = []
            continue

        def conv(h, mm, ap):
            h = int(h) % 12
            if ap == "PM":
                h += 12
            return f"{h:02d}:{mm or '00'}"
        per[k] = [conv(m.group(1), m.group(2), m.group(3)), conv(m.group(4), m.group(5), m.group(6))]
    return per if len(per) == 7 else None


def default_hours(kind):
    if kind in ALWAYS:
        return "always"
    if kind == "도서관":
        return {k: ([] if k == "mon" else ["09:00", "18:00"]) for k in DAYS}
    return {k: (["09:00", "18:00"] if k in DAYS[:5] else []) for k in DAYS}


def summarize(hours):
    if hours == "always":
        return "24시간 연중무휴"
    groups = {}
    for k in DAYS:
        v = hours.get(k) or []
        groups.setdefault(tuple(v), []).append(k)
    parts = []
    for val, days in groups.items():
        idx = [DAYS.index(d) for d in days]
        if idx == list(range(idx[0], idx[0] + len(idx))):
            label = KRN[days[0]] + ("~" + KRN[days[-1]] if len(days) > 2 else ("·" + KRN[days[-1]] if len(days) == 2 else ""))
        else:
            label = "·".join(KRN[d] for d in days)
        parts.append(f"{label} " + ("휴무" if not val else f"{val[0]}~{val[1]}"))
    return ", ".join(parts)


def build_item(spec):
    name = spec["name"]
    kind = spec["kind"]
    m = load_maps(name)
    kk = pick_kakao(m, spec)
    gg = pick_google(m, spec)
    panel = {}
    if spec.get("confirmid"):
        pp = os.path.join(LIFE, "panel", f"{spec['confirmid']}.json")
        if os.path.exists(pp):
            panel = json.load(open(pp, encoding="utf-8")).get("summary") or {}
    addr = spec.get("addr") or (kk or {}).get("address") or (((panel.get("address") or {}).get("road")) or "")
    addr = re.sub(r"\s*\(.*?\)\s*$", "", addr).strip()
    addr = re.sub(r"\s+\d+(-\d+)?층$", "", addr).strip()
    if not addr:
        raise SystemExit(f"주소 없음: {name}")
    lat = (kk or {}).get("latitude")
    lng = (kk or {}).get("longitude")
    if not lat or not lng:
        pt = panel.get("point") or {}
        lat, lng = pt.get("lat"), pt.get("lon")
    if not lat or not lng:
        for p in m.get("places", []):
            a = p.get("address") or ""
            if "청주" in a and p.get("latitude"):
                lat, lng = p["latitude"], p["longitude"]
                break
    if not lat or not lng:
        lat, lng = (gg or {}).get("latitude"), (gg or {}).get("longitude")
    if not lat or not lng:
        raise SystemExit(f"좌표 없음: {name}")

    panel_phone = ((panel.get("phone_numbers") or [{}])[0] or {}).get("tel")
    phone = spec.get("phone") or (kk or {}).get("phone") or panel_phone or (gg or {}).get("phone") or ""
    phone = str(phone).replace("+82 ", "0").replace("+82-", "0").strip()
    if re.fullmatch(r"0\d{1,2}-\d{3,4}-\d{4}", phone) is None and phone not in ("182", "1301"):
        phone = phone

    hours = hours_from_panel(spec.get("confirmid"))
    g_hours = hours_from_google(gg)
    g_ok = bool(gg) and norm(gg.get("name")) == norm(name) and g_hours
    ADMIN = ("시청", "구청", "행정복지센터", "세무서", "고용복지", "교육지원청",
             "병무청", "국민연금", "건강보험", "법원", "등기", "공소청")
    if kind in ALWAYS:
        hours = "always"
    elif kind == "도서관":
        if hours in (None, "always"):
            hours = g_hours if g_ok else default_hours(kind)
    else:
        ok = hours not in (None, "always")
        if ok and kind in ADMIN:
            # 행정기관 등록 시간이 평일 마감 19시를 넘거나 16시 이전이면 잘못된 등록으로 본다
            ends = [hours[k][1] for k in DAYS[:5] if hours.get(k)]
            if any(e > "19:00" or e < "16:00" for e in ends):
                ok = False
        if not ok:
            hours = g_hours if g_ok else default_hours(kind)

    always = hours == "always"
    hours_obj = None if always else hours

    region = region_of(addr)
    if not region:
        raise SystemExit(f"권역 불명: {name} / {addr}")
    dong = dong_of(addr)
    tags = []
    for t in [kind] + spec.get("tags", []) + ([dong] if dong else []):
        if t and t not in tags:
            tags.append(t)
    sub = spec["sub"]
    note = spec.get("note") or ""
    htxt = "24시간 연중무휴" if always else summarize(hours)
    desc = f"{sub} · {addr} · {htxt}" + (f" · 전화 {phone}" if phone else "")
    if note:
        desc += f" · {note}"

    return {
        "id": name,
        "name": name,
        "cat": "life",
        "sub": sub,
        "region": region,
        "addr": addr,
        "phone": phone,
        "lat": round(float(lat), 6),
        "lng": round(float(lng), 6),
        "map": f"https://maps.google.com/?q={lat},{lng}",
        "hours": hours_obj,
        "always": always,
        "hoursNote": note,
        "tags": tags[:4],
        "desc": desc,
        "emergency": False,
        "free": kind == "도서관",
        "pick": False,
        "rating": None,
        "ratingCount": None,
        "ratingVotes": None,
        "ratingSource": None,
        "kakaoId": str(spec["confirmid"]) if spec.get("confirmid") else None,
    }


def main():
    spec = json.load(open(os.path.join(LIFE, "spec.json"), encoding="utf-8"))["items"]
    path = os.path.join(BASE, "data", "places.json")
    doc = json.load(open(path, encoding="utf-8"))
    items = doc["items"]
    by_id = {p["id"]: i for i, p in enumerate(items)}
    new_items = []
    for e in spec:
        new_items.append(build_item(e))

    replaced = added = 0
    for it in new_items:
        if it["id"] in by_id:
            i = by_id[it["id"]]
            keep = {k: items[i].get(k) for k in ("rating", "ratingCount", "ratingVotes", "ratingSource") if items[i].get(k) is not None}
            if keep:
                it.update(keep)
            it["kakaoId"] = it["kakaoId"] or items[i].get("kakaoId")
            items[i] = it
            replaced += 1
        else:
            items.append(it)
            added += 1

    life_n = sum(1 for p in items if p["cat"] == "life")
    if "--write" in sys.argv:
        doc["updated"] = "2026-12-04"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False)
        print(f"places.json 저장: 전체 {len(items)}곳 · 생활·행정 {life_n}곳 (교체 {replaced} · 추가 {added})")
    else:
        print(f"[dry] 생활·행정 {life_n}곳 (교체 {replaced} · 추가 {added})")

    if "--report" in sys.argv:
        for it in sorted(new_items, key=lambda x: (x["region"], x["id"])):
            print(f"{it['region']:10s} {it['name']:26s} {it['phone']:14s} {it['addr']}")
            print(f"           {summarize(it['hours']) if it['hours'] else '24시간'}")


if __name__ == "__main__":
    main()
