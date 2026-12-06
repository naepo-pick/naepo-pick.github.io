#!/usr/bin/env python3
"""카카오·네이버·구글 3종 별점 수집 (시범 대상 약 150곳).

사용:
  python3 scripts/rating3.py select            # 대상 선정 -> data/rating3/targets.json
  python3 scripts/rating3.py google [--retry]  # 구글 지도 별점 -> data/rating3/google.json
  python3 scripts/rating3.py naver  [--retry]  # 네이버 플레이스 별점 -> data/rating3/naver.json
  python3 scripts/rating3.py apply             # places.json 에 필드 반영

원칙: 실제로 확인된 값만 넣는다. 확인 안 되면 파일에 항목이 없다 -> apply 에서 null.
"""
import html
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(BASE, "data", "rating3")
os.makedirs(OUTDIR, exist_ok=True)
CACHE = os.path.join(BASE, "data", "naver-cache")
os.makedirs(CACHE, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

# 시범 대상: 업종별 인기(카카오 후기 수) 상위
QUOTA = {"food": 100, "cafe": 25, "bar": 25}


def load_places():
    with open(os.path.join(BASE, "data", "places.json"), encoding="utf-8") as f:
        return json.load(f)


def select():
    doc = load_places()
    items = [p for p in doc["items"] if p.get("cat") in QUOTA]
    picked = []
    for cat, n in QUOTA.items():
        pool = [p for p in items if p["cat"] == cat]
        pool.sort(key=lambda p: (-(p.get("ratingCount") or 0), p["name"]))
        picked += pool[:n]
    # pick:true 는 후기 수와 무관하게 포함
    have = {p["id"] for p in picked}
    for p in items:
        if p.get("pick") and p["id"] not in have:
            picked.append(p)
            have.add(p["id"])
    picked.sort(key=lambda p: (p["cat"], -(p.get("ratingCount") or 0)))
    out = {
        "updated": time.strftime("%Y-%m-%d"),
        "rule": "cat food/cafe/bar 별 카카오 후기 수 상위 100/25/25곳 + pick:true",
        "targets": [
            {"id": p["id"], "name": p["name"], "cat": p["cat"], "addr": p["addr"],
             "lat": p["lat"], "lng": p["lng"], "kakaoRating": p.get("rating"),
             "kakaoCount": p.get("ratingCount")}
            for p in picked
        ],
    }
    path = os.path.join(OUTDIR, "targets.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"대상 {len(picked)}곳 -> {path}")


def dong_of(addr):
    """주소에서 동/읍/면 이름 추출 (검색어 보강용)."""
    m = re.search(r"([가-힣0-9]+(?:동|읍|면))(?:\s|$)", addr or "")
    return m.group(1) if m else ""


def road_of(addr):
    m = re.search(r"([가-힣0-9]+(?:로|길)\s*\d+(?:-\d+)?)", addr or "")
    return m.group(1) if m else ""


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


# ── 구글 ─────────────────────────────────────────────
def google_one(t):
    q = f"{t['name']} {dong_of(t['addr'])} 청주"
    try:
        r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                           capture_output=True, text=True, timeout=90)
        places = (json.loads(r.stdout).get("data") or {}).get("places") or []
    except Exception as e:
        return t["id"], {"error": str(e)[:100]}
    # 1) 이름이 같은 후보(250m 이내) 우선, 2) 이름이 로마자 표기여도 60m 이내 동일 지점이면 채택
    nn = norm(t["name"])
    best, best_near = None, None
    for c in places:
        if c.get("source") != "Google Maps":
            continue
        if not c.get("rating") or not c.get("latitude"):
            continue
        d = km((t["lat"], t["lng"]), (c["latitude"], c["longitude"]))
        cn = norm(c.get("name"))
        cand = {"dist": round(d * 1000), "rating": c.get("rating"),
                "ratingCount": c.get("rating_count"), "googleName": c.get("name"),
                "googlePlaceId": c.get("place_id"),
                "cid": re.sub(r".*cid=(\d+).*", r"\1", c.get("maps_url") or "") or None,
                "address": c.get("address")}
        if (nn == cn or (len(cn) > 1 and (nn in cn or cn in nn))) and d <= 0.25:
            score = d + (0 if nn == cn else 0.05)
            if best is None or score < best["_score"]:
                best = dict(cand, _score=score, match="name")
        if d <= 0.06:
            if best_near is None or d < best_near[0]:
                best_near = (d, cand)
    if best is None and best_near:
        best = dict(best_near[1], match="near")
    if not best:
        return t["id"], {"error": "no match", "candidates": [{"name": c.get("name"), "src": c.get("source")} for c in places[:5]]}
    best.pop("_score", None)
    best["checked"] = time.strftime("%Y-%m-%d")
    return t["id"], best


def run_google(retry=False):
    targets = json.load(open(os.path.join(OUTDIR, "targets.json"), encoding="utf-8"))["targets"]
    path = os.path.join(OUTDIR, "google.json")
    result = {}
    if os.path.exists(path):
        result = json.load(open(path, encoding="utf-8"))
    bad = {k for k, v in result.items() if v.get("error")}
    todo = [t for t in targets if t["id"] not in result or (retry and t["id"] in bad)]
    print(f"구글 조회 {len(todo)}곳 (이미 {len(result)}곳)")
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, (pid, val) in enumerate(ex.map(google_one, todo), 1):
            result[pid] = val
            if i % 20 == 0:
                print(f"  {i}/{len(todo)}", flush=True)
                json.dump(result, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(result, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for v in result.values() if v.get("rating"))
    print(f"구글 별점 {ok}곳 / {len(result)}곳 -> {path}")


# ── 네이버 ────────────────────────────────────────────
def slug(q):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", q)[:80]


def fetch_naver(t):
    q = f"{t['name']} {dong_of(t['addr']) or (road_of(t['addr']) or '청주')} 청주"
    path = os.path.join(CACHE, "r3_" + slug(q) + ".html")
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return open(path, encoding="utf-8", errors="ignore").read()
    url = "https://search.naver.com/search.naver?query=" + urllib.parse.quote(q)
    r = subprocess.run(["curl", "-sSL", "-m", "30", "-A", UA,
                        "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                       capture_output=True, text=True)
    body = r.stdout or ""
    if len(body) < 5000:
        return None
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    return body


def strip_tags(s):
    s = re.sub(r"<script[\s\S]*?</script>", " ", s)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s))


def parse_cards(body):
    """플레이스 카드 목록 -> {name, rating, count, gdid, text}"""
    cards = []
    for chunk in body.split('class="api_subject_bx place_pcnx_detail')[1:]:
        chunk = chunk[:25000]
        m = re.search(r'role="button" class="PbnXW"[^>]*>([^<]{1,80})</a>', chunk)
        if not m:
            continue
        name = html.unescape(m.group(1)).strip()
        rm = re.search(r'place_blind">별점</span><span>([0-9.]+)</span>', chunk)
        cm = re.search(r'리뷰\s*([0-9,]+)', chunk)
        gm = re.search(r"gdid&quot;:&quot;(\d+)", chunk)
        cards.append({
            "name": name,
            "rating": float(rm.group(1)) if rm else None,
            "count": int(cm.group(1).replace(",", "")) if cm else None,
            "naverPlaceId": gm.group(1) if gm else None,
            "text": strip_tags(chunk),
        })
    return cards


def naver_one(t):
    try:
        body = fetch_naver(t)
    except Exception as e:
        return t["id"], {"error": str(e)[:100]}
    if not body:
        return t["id"], {"error": "fetch fail"}
    cards = parse_cards(body)
    if not cards:
        cards = [{"name": "", "rating": None, "count": None, "naverPlaceId": None, "text": strip_tags(body)}]
        m = re.search(r"별점\s+([0-9.]+)\s+리뷰\s+([0-9,]+)", cards[0]["text"])
        if m:
            cards[0]["rating"] = float(m.group(1))
            cards[0]["count"] = int(m.group(2).replace(",", ""))
            cards[0]["name"] = t["name"]
    nn = norm(t["name"])
    dong = dong_of(t["addr"])
    best, best_score = None, None
    for c in cards:
        if not c.get("rating"):
            continue
        cn = norm(c["name"])
        if not cn:
            continue
        if cn == nn:
            name_score = 0
        elif nn in cn or cn in nn:
            name_score = 0.2
        else:
            continue
        s = name_score
        if dong and dong in c["text"]:
            s -= 0.3
        if best is None or s < best_score:
            best, best_score = c, s
    if best is None or best_score > 0.25:
        return t["id"], {"error": "no match", "cards": [{"name": c["name"], "rating": c["rating"]} for c in cards[:4]]}
    return t["id"], {"rating": best["rating"], "ratingCount": best["count"],
                     "naverName": best["name"], "naverPlaceId": best["naverPlaceId"],
                     "checked": time.strftime("%Y-%m-%d")}


def run_naver(retry=False):
    targets = json.load(open(os.path.join(OUTDIR, "targets.json"), encoding="utf-8"))["targets"]
    path = os.path.join(OUTDIR, "naver.json")
    result = {}
    if os.path.exists(path):
        result = json.load(open(path, encoding="utf-8"))
    bad = {k for k, v in result.items() if v.get("error")}
    todo = [t for t in targets if t["id"] not in result or (retry and t["id"] in bad)]
    print(f"네이버 조회 {len(todo)}곳 (이미 {len(result)}곳)")
    for i, t in enumerate(todo, 1):
        pid, val = naver_one(t)
        result[pid] = val
        if i % 10 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
            json.dump(result, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.8)
    json.dump(result, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for v in result.values() if v.get("rating"))
    print(f"네이버 별점 {ok}곳 / {len(result)}곳 -> {path}")


# ── 반영 ─────────────────────────────────────────────
def apply():
    gpath = os.path.join(OUTDIR, "google.json")
    npath = os.path.join(OUTDIR, "naver.json")
    g = json.load(open(gpath, encoding="utf-8")) if os.path.exists(gpath) else {}
    n = json.load(open(npath, encoding="utf-8")) if os.path.exists(npath) else {}
    rpath = os.path.join(OUTDIR, "reject.json")
    rej = json.load(open(rpath, encoding="utf-8")) if os.path.exists(rpath) else {}
    rej_g = set((rej.get("google") or {}).keys())
    rej_n = set((rej.get("naver") or {}).keys())
    doc = load_places()
    cnt = {"google": 0, "naver": 0}
    for p in doc["items"]:
        gv = {} if p["id"] in rej_g else (g.get(p["id"]) or {})
        nv = {} if p["id"] in rej_n else (n.get(p["id"]) or {})
        # 확인된 값만 키를 남긴다 (파일 크기를 늘리지 않기 위해 null 키는 삭제)
        for k in ("googleRating", "googleRatingCount", "naverRating", "naverRatingCount"):
            p.pop(k, None)
        if gv.get("rating"):
            p["googleRating"] = round(float(gv["rating"]), 1)
            if gv.get("ratingCount") is not None:
                p["googleRatingCount"] = int(gv["ratingCount"])
            cnt["google"] += 1
        if nv.get("rating"):
            p["naverRating"] = round(float(nv["rating"]), 2)
            if nv.get("ratingCount") is not None:
                p["naverRatingCount"] = int(nv["ratingCount"])
            cnt["naver"] += 1
    doc["updated"] = time.strftime("%Y-%m-%d")
    # 저장소 규약: places.json 은 한 줄 압축 JSON (페이지 로딩 용량 절약)
    with open(os.path.join(BASE, "data", "places.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(f"반영: 구글 {cnt['google']}곳, 네이버 {cnt['naver']}곳 / 전체 {len(doc['items'])}곳")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    retry = "--retry" in sys.argv
    if cmd == "select":
        select()
    elif cmd == "google":
        run_google(retry)
    elif cmd == "naver":
        run_naver(retry)
    elif cmd == "apply":
        apply()
    else:
        print(__doc__)
