#!/usr/bin/env python3
"""청주 톡톡 전체 가게(food/cafe/bar) 구글 별점 수집 (이어서 달리기).

사용:
  python3 scripts/google_all.py run [--deadline HH:MM] [--workers 5] [--limit 3000]

- 대상: places.json items 중 cat in food/cafe/bar, googleRating 없음,
  data/rating3/reject.json 의 google 제외 항목 아님, state 에 아직 없음.
- 확인된 값만 저장. 못 찾으면 status=no_match, 오류면 status=error 로 기록하고
  다음 실행에서 no_match/norating 은 건너뛰고 error 만 재시도한다(--retry-errors).
"""
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(BASE, "data", "rating3")
os.makedirs(OUTDIR, exist_ok=True)
STATE = os.path.join(OUTDIR, "google-all.json")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


def hint_of(addr):
    """검색어 보강용 지역 힌트: 동/읍/면 > 도로명 > 구."""
    a = addr or ""
    m = re.search(r"([가-힣0-9]+(?:동|읍|면)\d?가?)", a)
    if m and not re.match(r"^충[북남]", m.group(1)):
        return m.group(1)
    m = re.search(r"([가-힣0-9]+(?:로|길)\s*\d+(?:-\d+)?)", a)
    if m:
        return m.group(1).replace(" ", "")
    m = re.search(r"([가-힣]+구)", a)
    return m.group(1) if m else ""


def load_targets(retry_errors=False):
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    rej = {}
    rp = os.path.join(OUTDIR, "reject.json")
    if os.path.exists(rp):
        rej = (json.load(open(rp, encoding="utf-8")).get("google") or {})
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    out = []
    for p in doc["items"]:
        if p.get("cat") not in ("food", "cafe", "bar"):
            continue
        if p.get("googleRating"):
            continue
        if p["id"] in rej:
            continue
        st = state.get(p["id"])
        if st and (not retry_errors or st.get("status") != "error"):
            continue
        if not p.get("lat") or not p.get("lng"):
            continue
        out.append(p)
    out.sort(key=lambda p: (p["cat"], -(p.get("ratingCount") or 0), p["name"]))
    return out


def sigungu_of(addr):
    """검색어 보강용 시군: 홍성군 / 예산군."""
    a = addr or ""
    for g in ("홍성군", "예산군"):
        if g in a:
            return g
    return "내포"


def query_of(p):
    h = hint_of(p.get("addr"))
    sg = sigungu_of(p.get("addr"))
    q = f"{p['name']} {h} {sg}" if h else f"{p['name']} {sg}"
    return re.sub(r"\s+", " ", q).strip()


def one(p):
    q = query_of(p)
    places = None
    last_err = ""
    for attempt in range(3):
        try:
            r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                               capture_output=True, text=True, timeout=60)
            data = json.loads(r.stdout)
            if not data.get("ok"):
                last_err = str(data.get("message"))[:120]
            else:
                places = (data.get("data") or {}).get("places") or []
                break
        except Exception as e:
            last_err = str(e)[:120]
        time.sleep(1.5 + attempt * 2)
    if places is None:
        return p["id"], {"status": "error", "error": last_err, "q": q,
                         "checked": time.strftime("%Y-%m-%d")}
    nn = norm(p["name"])
    best, best_score = None, None
    near = None
    any_google = False
    for c in places:
        if c.get("source") != "Google Maps":
            continue
        any_google = True
        if not c.get("latitude"):
            continue
        d = km((p["lat"], p["lng"]), (c["latitude"], c["longitude"]))
        cn = norm(c.get("name"))
        cand = {"dist": round(d * 1000), "rating": c.get("rating"),
                "ratingCount": c.get("rating_count"), "googleName": c.get("name"),
                "googlePlaceId": c.get("place_id"),
                "cid": (re.sub(r".*cid=(\d+).*", r"\1", c.get("maps_url") or "") or None),
                "address": c.get("address")}
        if d > 0.25 or not cn:
            continue
        if cn == nn:
            score = d
            match = "exact"
        elif len(nn) >= 3 and len(cn) >= 3 and (nn in cn or cn in nn):
            score = d + 0.05
            match = "contain"
        else:
            if d <= 0.06 and SequenceMatcher(None, nn, cn).ratio() >= 0.6:
                if near is None or d < near[0]:
                    near = (d, dict(cand, match="near"))
            continue
        if best is None or score < best_score:
            best, best_score = dict(cand, match=match), score
    if best is None and near:
        best = near[1]
    if best is None:
        return p["id"], {"status": "no_match" if any_google else "no_result",
                         "q": q, "checked": time.strftime("%Y-%m-%d")}
    best["checked"] = time.strftime("%Y-%m-%d")
    best["q"] = q
    if best.get("rating"):
        best["status"] = "ok"
    else:
        best["status"] = "norating"
    return p["id"], best


def load_recover(maxdist_m=20, cat_allow=("food", "cafe", "bar")):
    """no_match 로 남은 항목 중, 같은 위치의 구글 후보(영문·번역 이름)를 되살릴 대상."""
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    state = json.load(open(STATE, encoding="utf-8"))
    out = []
    for p in doc["items"]:
        if p.get("cat") not in cat_allow or p.get("googleRating"):
            continue
        if state.get(p["id"], {}).get("status") != "no_match":
            continue
        out.append(p)
    out.sort(key=lambda p: -(p.get("ratingCount") or 0))
    return out


def one_recover(p, maxdist_m=20):
    q = query_of(p)
    places = None
    for attempt in range(3):
        try:
            r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                               capture_output=True, text=True, timeout=60)
            data = json.loads(r.stdout)
            if data.get("ok"):
                places = (data.get("data") or {}).get("places") or []
                break
        except Exception:
            pass
        time.sleep(1.5)
    if places is None:
        return p["id"], {"status": "no_match", "q": q, "checked": time.strftime("%Y-%m-%d")}
    cands = []
    for c in places:
        if c.get("source") != "Google Maps" or not c.get("latitude"):
            continue
        d = km((p["lat"], p["lng"]), (c["latitude"], c["longitude"]))
        if d * 1000 <= maxdist_m:
            cands.append((d * 1000, c))
    cands.sort(key=lambda x: x[0])
    if not cands:
        return p["id"], {"status": "no_match", "q": q, "checked": time.strftime("%Y-%m-%d")}
    d, c = cands[0]
    if not c.get("rating"):
        return p["id"], {"status": "norating", "q": q, "checked": time.strftime("%Y-%m-%d")}
    return p["id"], {"status": "ok", "match": "loc", "dist": round(d),
                     "rating": c.get("rating"), "ratingCount": c.get("rating_count"),
                     "googleName": c.get("name"), "googlePlaceId": c.get("place_id"),
                     "address": c.get("address"), "q": q,
                     "checked": time.strftime("%Y-%m-%d")}


def main():
    args = sys.argv[1:]
    deadline = None
    workers = 5
    limit = 100000
    retry_errors = "--retry-errors" in args
    for i, a in enumerate(args):
        if a == "--deadline":
            hh, mm = args[i + 1].split(":")
            t = time.localtime()
            deadline = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, int(hh), int(mm), 0, 0, 0, -1))
        if a == "--workers":
            workers = int(args[i + 1])
        if a == "--limit":
            limit = int(args[i + 1])
    if deadline is None:
        deadline = time.time() + 45 * 60

    targets = load_targets(retry_errors)[:limit]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    print(f"대상 {len(targets)}곳 (state {len(state)}건), workers={workers}", flush=True)
    done = 0
    consecutive_err = 0
    stop = False
    CH = workers * 3
    for s in range(0, len(targets), CH):
        if stop or time.time() >= deadline - 20:
            print("시간 상한 도달, 중단", flush=True)
            break
        chunk = targets[s:s + CH]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(one, p) for p in chunk]
            for f in futs:
                try:
                    pid, val = f.result()
                except Exception as e:
                    continue
                state[pid] = val
                done += 1
                if val.get("status") == "error":
                    consecutive_err += 1
                else:
                    consecutive_err = 0
                if consecutive_err >= 12:
                    print("연속 오류 12건 — 차단/한도로 보고 중단", flush=True)
                    stop = True
        ok = sum(1 for k in state if state[k].get("status") == "ok")
        print(f"  {done}건 진행 / state {len(state)}건 (ok {ok}) "
              f"{time.strftime('%H:%M:%S')}", flush=True)
        tmp = STATE + ".tmp"
        json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        os.replace(tmp, STATE)
        if stop:
            break
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    from collections import Counter
    c = Counter(v.get("status") for v in state.values())
    print("저장 완료:", dict(c), "->", STATE, flush=True)


def main_recover():
    args = sys.argv[1:]
    deadline = time.time() + 5 * 60
    workers = 3
    limit = 100000
    maxdist = 20
    for i, a in enumerate(args):
        if a == "--deadline":
            hh, mm = args[i + 1].split(":")
            t = time.localtime()
            deadline = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, int(hh), int(mm), 0, 0, 0, -1))
        if a == "--workers":
            workers = int(args[i + 1])
        if a == "--limit":
            limit = int(args[i + 1])
        if a == "--maxdist":
            maxdist = int(args[i + 1])
    targets = load_recover()[:limit]
    state = json.load(open(STATE, encoding="utf-8"))
    print(f"no_match 재확인 {len(targets)}곳 (maxdist {maxdist}m)", flush=True)
    done = gained = 0
    CH = workers * 3
    for s in range(0, len(targets), CH):
        if time.time() >= deadline - 20:
            print("시간 상한 도달, 중단", flush=True)
            break
        chunk = targets[s:s + CH]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(one_recover, p, maxdist) for p in chunk]
            for f in futs:
                try:
                    pid, val = f.result()
                except Exception:
                    continue
                if val.get("status") == "ok":
                    gained += 1
                state[pid] = val
                done += 1
        print(f"  {done}건 / 되살린 별점 {gained}건 {time.strftime('%H:%M:%S')}", flush=True)
        tmp = STATE + ".tmp"
        json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        os.replace(tmp, STATE)
    json.dump(state, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"재확인 완료: {done}건 중 {gained}건 위치 매칭으로 회수", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "recover":
        sys.argv = [sys.argv[0]] + sys.argv[2:]
        main_recover()
    else:
        main()
