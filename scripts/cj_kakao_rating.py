#!/usr/bin/env python3
"""카카오맵 실제 별점·후기 수를 조회해 data/kakao-ratings.json 에 모은다.

map.kakao.com 검색 API(search.map.kakao.com/mapsearch/map.daum)의 place 항목에서
rating_average(별점 평균), rating_count(별점 참여 수), reviewCount(후기 수)를 읽는다.
좌표 거리 + 이름 일치로 같은 장소인지 확인하고, 확인되지 않으면 null 로 남긴다.

사용: python3 scripts/cj_kakao_rating.py [--limit N] [--only places|outing]
결과: data/kakao-ratings.json  {id: {...}}
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://search.map.kakao.com/mapsearch/map.daum"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
OUT = os.path.join(BASE, "data", "kakao-ratings.json")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/']", "", str(s or "")).lower()


def query_for(p):
    name = p["name"]
    hint = ""
    if p.get("province") and p["province"] != "cheongju":
        hint = p.get("area") or ""
    else:
        hint = "청주"
    return f"{name} {hint}".strip()


def fetch(q, tries=3):
    url = API + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0"})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://map.kakao.com/"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                print(f"    ! 요청 실패 {q}: {e}", file=sys.stderr)
                return None
            time.sleep(1.5 * (i + 1))
    return None


def haversine(a_lat, a_lng, b_lat, b_lng):
    import math
    R = 6371000
    dlat = math.radians(b_lat - a_lat)
    dlng = math.radians(b_lng - a_lng)
    s = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a_lat)) * math.cos(math.radians(b_lat)) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(s))


BLACK = ("주차장", "진입로", "입구", "출구", "정류장", "화장실", "승강장", "매표소", "안내소", "주차타워",
         "경비실", "예정", "공사", "신축", "철거", "가설", "충전소", "휴게실", "호텔", "축제", "공연장", "산부인과", "별관", "분원", "예정")


def name_ok(pn, cn):
    """이름이 같은 장소로 볼 수 있는지. 같으면 0, 접두 포함이면 8, 아니면 None."""
    if not pn or not cn:
        return None
    if pn == cn:
        return 0
    if cn.startswith(pn):
        extra = cn[len(pn):]
        if len(extra) <= 6 and not any(b in extra for b in BLACK):
            return 8
        return None
    if pn.startswith(cn) and len(cn) >= 4:
        extra = pn[len(cn):]
        if len(extra) <= 8 and not any(b in extra for b in BLACK):
            return 8
    return None


def pick(p, data):
    """이름이 정확히 같은 장소를 먼지 고르고, 없을 때만 접두 일치까지 본다."""
    cands = (data or {}).get("place") or []
    pn = norm(p["name"])
    rows = []
    for c in cands:
        try:
            lat, lon = float(c.get("lat")), float(c.get("lon"))
        except (TypeError, ValueError):
            continue
        dist = haversine(p["lat"], p["lng"], lat, lon)
        np_ = name_ok(pn, norm(c.get("name")))
        same_phone = bool(p.get("phone") and c.get("tel")
                          and re.sub(r"\D", "", p["phone"])[-8:] == re.sub(r"\D", "", c["tel"])[-8:])
        rows.append((np_, dist, same_phone, c))

    exact = [(d, c) for np_, d, ph, c in rows if np_ == 0 and d <= 1500]
    if exact:
        d, c = min(exact, key=lambda t: t[0])
        return c, d
    near = [(d + (0 if np_ == 0 else 8), c) for np_, d, ph, c in rows
            if np_ is not None and d <= 250]
    if near:
        s, c = min(near, key=lambda t: t[0])
        return c, s
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    places = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))["items"]
    outing = json.load(open(os.path.join(BASE, "data", "outing.json"), encoding="utf-8"))["items"]
    targets = []
    if args.only != "outing":
        targets += [("places", p) for p in places]
    if args.only != "places":
        targets += [("outing", p) for p in outing]
    if args.limit:
        targets = targets[:args.limit]

    out = {}
    if os.path.exists(OUT):
        out = json.load(open(OUT, encoding="utf-8"))

    for i, (src, p) in enumerate(targets, 1):
        if p["id"] in out and not args.limit:
            continue
        q = query_for(p)
        data = fetch(q)
        c, score = pick(p, data)
        if c:
            avg = c.get("rating_average")
            cnt = c.get("rating_count")
            rev = c.get("reviewCount")
            rating = float(avg) if isinstance(avg, (int, float)) and avg else (float(avg) if isinstance(avg, str) and avg.replace('.', '', 1).isdigit() and float(avg) > 0 else None)
            votes = int(cnt) if str(cnt).isdigit() else None
            reviews = int(rev) if str(rev).isdigit() else None
            out[p["id"]] = {
                "name": p["name"], "source": src, "query": q,
                "kakaoName": c.get("name"), "kakaoPlaceId": c.get("confirmid"),
                "kakaoAddr": c.get("new_address") or c.get("address"),
                "dist": round(score, 1),
                "rating": round(rating, 1) if rating else None,
                "ratingVotes": votes,
                "reviewCount": reviews,
            }
        else:
            out[p["id"]] = {"name": p["name"], "source": src, "query": q,
                            "kakaoName": None, "kakaoPlaceId": None, "rating": None,
                            "ratingVotes": None, "reviewCount": None, "dist": None}
        r = out[p["id"]]
        print(f"[{i}/{len(targets)}] {p['name']:<22} → {str(r['kakaoName'])[:20]:<22} 별점 {r['rating']} 후기 {r['reviewCount']} 별점수 {r['ratingVotes']} ({r['dist']})")
        if i % 10 == 0:
            json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.5)

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    got = sum(1 for v in out.values() if v.get("rating"))
    print(f"\n저장 {OUT} · 별점 있음 {got}/{len(out)}")


if __name__ == "__main__":
    main()
