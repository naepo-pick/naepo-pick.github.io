#!/usr/bin/env python3
"""카카오에 전화번호가 없는 곳의 전화번호를 구글 지도 후보에서 보완.

같은 이름(또는 이름 포함) + 좌표 120m 이내일 때만 채택한다.
결과: data/icecream/google-phone.json  {confirmid: {phone, googleName, dist}}
"""
import json, math, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "icecream", "google-phone.json")
PANEL = os.path.join(BASE, "data", "icecream", "panel")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371
    dlat = math.radians(b["lat"] - a["lat"])
    dlng = math.radians(b["lng"] - a["lng"])
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a["lat"])) * math.cos(math.radians(b["lat"])) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


def phone_norm(p):
    p = (p or "").strip()
    if p.startswith("+82"):
        d = "0" + re.sub(r"[^0-9]", "", p[3:])
        if len(d) == 12:
            return f"{d[:4]}-{d[4:8]}-{d[8:]}"
        if len(d) == 11:
            return f"{d[:3]}-{d[3:7]}-{d[7:]}"
        if len(d) == 10:
            return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    return p


def job(args):
    pid, name, lat, lng, dong = args
    q = f"{name} {dong or '청주'} 청주"
    try:
        r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "3"],
                           capture_output=True, text=True, timeout=60)
        d = (json.loads(r.stdout).get("data") or {}).get("places") or []
    except Exception as e:
        return pid, {"error": str(e)[:80]}
    best = None
    for c in d:
        if not c.get("phone") or c.get("latitude") is None:
            continue
        dist = km({"lat": lat, "lng": lng}, {"lat": c["latitude"], "lng": c["longitude"]})
        if dist > 0.12:
            continue
        a, b = norm(name), norm(c.get("name"))
        ok = a == b or (len(b) >= 5 and b in a) or (len(a) >= 5 and a in b)
        if ok and (best is None or dist < best[0]):
            best = (dist, c)
    if not best:
        return pid, {"phone": None}
    dist, c = best
    return pid, {"phone": phone_norm(c["phone"]), "googleName": c["name"], "dist": round(dist * 1000),
                 "googleRating": c.get("rating"), "googleRatingCount": c.get("rating_count")}


def main():
    cands = json.load(open(os.path.join(BASE, "data", "icecream", "candidates.json"), encoding="utf-8"))
    cands += json.load(open(os.path.join(BASE, "data", "icecream", "bakery-candidates.json"), encoding="utf-8"))
    targets, seen = [], set()
    for c in cands:
        pid = str(c.get("confirmid"))
        if pid in seen:
            continue
        seen.add(pid)
        fp = os.path.join(PANEL, f"{pid}.json")
        if not os.path.exists(fp):
            continue
        p = json.load(open(fp, encoding="utf-8"))
        s = p.get("summary") or {}
        if (s.get("phone_numbers") or []) or c.get("tel"):
            continue
        pt = s.get("point") or {}
        lat = pt.get("lat") or c.get("lat")
        lng = pt.get("lon") or c.get("lon")
        if not lat:
            continue
        dong = ""
        for r in (s.get("regions") or []):
            nm = r.get("name") or ""
            if nm.endswith(("동", "읍", "면")):
                dong = nm
        targets.append((pid, s.get("name") or c["name"], lat, lng, dong))

    out = {}
    if os.path.exists(OUT):
        out = json.load(open(OUT, encoding="utf-8"))
    targets = [t for t in targets if t[0] not in out]
    print("조회 대상", len(targets))
    with ThreadPoolExecutor(max_workers=5) as ex:
        for n, (pid, res) in enumerate(ex.map(job, targets), 1):
            out[pid] = res
            if n % 25 == 0:
                print(f"  {n}/{len(targets)} · 전화 찾음 {sum(1 for v in out.values() if v.get('phone'))}")
                json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장", OUT, "· 전화 찾음", sum(1 for v in out.values() if v.get("phone")), "/", len(out))


if __name__ == "__main__":
    main()
