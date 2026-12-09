#!/usr/bin/env python3
"""내포픽 빈칸 채우기: 카카오 별점·영업시간이 비어 있는 장소만 보강.

- 대상: places.json items 중 rating 없음 / hours 없음 (기존 값은 덮어쓰지 않는다)
- 1차: 카카오맵 장소 패널 공개 정보(data/panel-cache 재사용)
- 2차(시간만): 구글 지도 places 응답의 요일별 영업시간 (이름 정규화 일치 + 80m 이내)
- 확인되지 않은 값은 비워 둔다(추측하지 않음)

사용: python3 scripts/naepo_gap_fill.py [--google-hours] [--limit N]
"""
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(BASE, "data", "places.json")
CACHE = os.path.join(BASE, "data", "panel-cache")
os.makedirs(CACHE, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WK = {"월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat", "일": "sun"}
GDAY = {"Monday": "mon", "Tuesday": "tue", "Wednesday": "wed", "Thursday": "thu",
        "Friday": "fri", "Saturday": "sat", "Sunday": "sun"}


def get_panel(cid):
    path = os.path.join(CACHE, cid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    url = "https://place-api.map.kakao.com/places/panel3/" + cid
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Referer": "https://place.map.kakao.com/" + cid})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            return d
        except Exception:
            if i == 2:
                return {}
            time.sleep(0.7 * (i + 1))
    return {}


def _t(v):
    v = v.zfill(5)
    return "00:00" if v == "24:00" else v


def parse_range(txt):
    m = re.findall(r"(\d{1,2}:\d{2})\s*[~-]\s*(\d{1,2}:\d{2})", txt or "")
    if not m:
        return None
    return [_t(m[0][0]), _t(m[0][1])]


def parse_hours(panel):
    """카카오 패널 -> 요일별 (open, close). 7일 모두 해석될 때만 채택."""
    oh = panel.get("open_hours") or {}
    wk = (oh.get("week_from_today") or {}).get("week_periods") or []
    out, always, seen = {}, False, set()
    for period in wk:
        for d in period.get("days") or []:
            key = WK.get((d.get("day_of_the_week_desc") or "")[:1])
            if not key:
                continue
            seen.add(key)
            on = d.get("on_days") or {}
            txt = on.get("start_end_time_desc") or ""
            off = d.get("off_days_desc") or ""
            if "24시간" in txt or "24시간" in off:
                out[key] = []
                always = True
                continue
            if off or not txt:
                out[key] = []
                continue
            rng = parse_range(txt)
            out[key] = rng or []
    if len(seen) != 7 or not any(out.values()):
        return None, False
    return {d: out.get(d, []) for d in DAYS}, always


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


def to24(s):
    m = re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)?", s.strip(), re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), (m.group(3) or "").upper()
    if ap == "PM" and h != 12:
        h += 12
    if ap == "AM" and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


def parse_google(hours):
    """구글 'Monday: 11:00 AM – 10:00 PM' -> 요일별 (open, close). 7일 모두 해석될 때만."""
    out, seen = {}, set()
    for line in hours or []:
        if ":" not in line:
            continue
        day, rest = line.split(":", 1)
        key = GDAY.get(day.strip())
        if not key:
            continue
        seen.add(key)
        rest = rest.strip()
        if re.search(r"Closed|휴무", rest, re.I):
            out[key] = []
            continue
        if re.search(r"Open 24 hours|24시간", rest, re.I):
            out[key] = []
            continue
        m = re.split(r"\s*[–—~-]\s*", rest)
        if len(m) < 2:
            out[key] = []
            continue
        a, b = to24(m[0]), to24(m[-1])
        out[key] = [a, b] if a and b else []
    if len(seen) != 7 or not any(out.values()):
        return None
    return {d: out.get(d, []) for d in DAYS}


def google_hours(p):
    hint = ""
    m = re.search(r"([가-힣0-9]+(?:동|읍|면))", p.get("addr") or "")
    if m:
        hint = m.group(1)
    sg = "홍성군" if "홍성" in (p.get("addr") or "") else ("예산군" if "예산" in (p.get("addr") or "") else "내포")
    q = f"{p['name']} {hint} {sg}".strip()
    try:
        r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                           capture_output=True, text=True, timeout=60)
        places = (json.loads(r.stdout).get("data") or {}).get("places") or []
    except Exception:
        return None
    nn = norm(p["name"])
    best = None
    for c in places:
        if c.get("source") != "Google Maps" or not c.get("latitude") or not c.get("hours"):
            continue
        if norm(c.get("name")) != nn:
            continue
        d = km((p["lat"], p["lng"]), (c["latitude"], c["longitude"]))
        if d > 0.08:
            continue
        if best is None or d < best[0]:
            best = (d, c)
    if not best:
        return None
    return parse_google(best[1]["hours"])


def one(p):
    info = {}
    cid = p.get("kakaoId")
    if cid and (not p.get("rating") or not p.get("hours")):
        d = get_panel(cid)
        if d:
            if not p.get("rating"):
                rv = (d.get("kakaomap_review") or {}).get("score_set") or {}
                score, cnt = rv.get("average_score"), rv.get("review_count")
                if score:
                    info["rating"] = round(float(score), 1)
                    if cnt:
                        info["ratingCount"] = int(cnt)
            if not p.get("hours"):
                h, always = parse_hours(d)
                if h:
                    info["hours"] = h
                    info["always"] = always
    return p["id"], info


def main():
    args = sys.argv[1:]
    use_google = "--google-hours" in args
    limit = 10 ** 6
    if "--limit" in args:
        limit = int(args[args.index("--limit") + 1])

    doc = json.load(open(PATH, encoding="utf-8"))
    items = doc["items"]
    todo = [p for p in items if (not p.get("rating") or not p.get("hours"))
            and p.get("cat") in ("food", "cafe", "bar", "medical", "pharmacy", "mart", "life")][:limit]
    print(f"대상 {len(todo)}곳", flush=True)
    got_r = got_h = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for pid, info in ex.map(one, todo):
            p = next(x for x in items if x["id"] == pid)
            if info.get("rating") and not p.get("rating"):
                p["rating"] = info["rating"]
                p["ratingSource"] = "kakao"
                if info.get("ratingCount"):
                    p["ratingCount"] = info["ratingCount"]
                got_r += 1
            if info.get("hours") and not p.get("hours"):
                p["hours"] = info["hours"]
                if info.get("always"):
                    p["always"] = True
                got_h += 1
    print(f"카카오: 별점 {got_r}곳 · 영업시간 {got_h}곳", flush=True)

    if use_google:
        rest = [p for p in todo if p.get("cat") in ("food", "cafe", "bar") and not p.get("hours")]
        print(f"구글 영업시간 시도 {len(rest)}곳", flush=True)
        g_h = 0
        with ThreadPoolExecutor(max_workers=4) as ex:
            for p, h in zip(rest, ex.map(google_hours, rest)):
                if h:
                    p["hours"] = h
                    g_h += 1
        print(f"구글: 영업시간 {g_h}곳", flush=True)

    changed = [p for p in items if p.get("phone")]
    for p in changed:
        desc = [p["addr"]]
        if p.get("phone"):
            desc.append("전화 " + p["phone"])
        if p.get("desc") != " · ".join(desc):
            p["desc"] = " · ".join(desc)
    doc["updated"] = time.strftime("%Y-%m-%d")
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    fcb = [p for p in items if p.get("cat") in ("food", "cafe", "bar")]
    print(f"저장 완료 · 식당/카페/술집 별점 {sum(1 for p in fcb if p.get('rating'))}/{len(fcb)}"
          f" · 영업시간 {sum(1 for p in items if p.get('hours'))}/{len(items)}", flush=True)


if __name__ == "__main__":
    main()
