#!/usr/bin/env python3
"""청주 톡톡 전체 가게(food/cafe/bar) 네이버 플레이스 별점 수집 (이어서 달리기).

사용:
  python3 scripts/naver_all.py run [--deadline HH:MM] [--workers 3] [--limit 800]
  python3 scripts/naver_all.py apply        # state -> places.json (naverRating 신규만)

방식: 네이버 플레이스 목록 API(모바일) 응답의 __APOLLO_STATE__ JSON 에서
      이름·주소·좌표·방문자리뷰 별점(visitorReviewScore)을 읽는다.
      - 이름(정규화) 일치 + 좌표 200m 이내(또는 도로명주소 일치)만 반영
      - 부분 일치는 좌표 100m 이내만 반영, 그 밖은 no_match 로 건너뛴다
원칙: 실제로 확인된 값만 저장. 기존 naverRating 은 덮어쓰지 않는다.
"""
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
STATE = os.path.join(OUTDIR, "naver-all.json")
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1")
CATS = ("food", "cafe", "bar")


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


def road_token(addr):
    """주소에서 '도로명+번호' 토큰 (예: 중고개로141번길 13-21)."""
    m = re.search(r"([가-힣0-9]+(?:대로|로|길)\s*\d+(?:-\d+)?)", addr or "")
    return re.sub(r"\s+", "", m.group(1)) if m else ""


def to_int(v):
    if v is None:
        return None
    s = str(v).replace(",", "").strip()
    m = re.match(r"([0-9.]+)\s*(만|천)?", s)
    if not m:
        return None
    n = float(m.group(1))
    if m.group(2) == "만":
        n *= 10000
    elif m.group(2) == "천":
        n *= 1000
    return int(round(n))


def load_targets(retry_errors=False):
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    rej = {}
    rp = os.path.join(OUTDIR, "reject-all.json")
    if os.path.exists(rp):
        rej = (json.load(open(rp, encoding="utf-8")).get("naver") or {})
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    out = []
    for p in doc["items"]:
        if p.get("cat") not in CATS or p.get("naverRating"):
            continue
        if p["id"] in rej or not p.get("lat") or not p.get("lng"):
            continue
        st = state.get(p["id"])
        if st and (not retry_errors or st.get("status") != "error"):
            continue
        out.append(p)
    # 카테고리 구분 없이 카카오 후기 수 상위부터 (노출이 큰 가게 먼저)
    out.sort(key=lambda p: (-(p.get("ratingCount") or 0), p["cat"], p["name"]))
    return out


HOSTS = ("pcmap.place.naver.com", "m.place.naver.com")


def fetch_places(p):
    q = urllib.parse.quote(p["name"])
    for attempt in range(3):
        host = HOSTS[attempt % len(HOSTS)]
        url = (f"https://{host}/place/list?query={q}"
               f"&x={p['lng']}&y={p['lat']}")
        try:
            r = subprocess.run(["curl", "-sSL", "-m", "25", "--compressed", "-A", UA,
                                "-H", f"Referer: https://{host}/",
                                "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                               capture_output=True, text=True)
            body = r.stdout or ""
            if len(body) < 3000:
                time.sleep(1.2 * (attempt + 1))
                continue
            m = re.search(r"window\.__APOLLO_STATE__ = (\{.*?\});\s*\n", body, re.S)
            if not m:
                time.sleep(1.2 * (attempt + 1))
                continue
            return json.loads(m.group(1)), body
        except Exception:
            time.sleep(1.2 * (attempt + 1))
    return None, None


def one(p):
    data, body = fetch_places(p)
    if data is None:
        return p["id"], {"status": "error", "checked": time.strftime("%Y-%m-%d")}
    cands = [v for k, v in data.items() if k.startswith("PlaceListBusinessesItem:")]
    nn = norm(p["name"])
    rt = road_token(p.get("addr"))
    best, best_score = None, None
    for c in cands:
        cn = norm(c.get("name"))
        if not cn or not nn:
            continue
        try:
            d = km((p["lat"], p["lng"]), (float(c["y"]), float(c["x"]))) if c.get("x") else None
        except Exception:
            d = None
        exact = cn == nn
        contain = (not exact) and len(nn) >= 3 and len(cn) >= 3 and (nn in cn or cn in nn)
        if not (exact or contain):
            continue
        same_road = bool(rt) and rt in re.sub(r"\s+", "", c.get("fullAddress") or "")
        ok = False
        if exact:
            ok = (d is not None and d <= 0.2) or (d is None and same_road) or same_road
        elif contain:
            ok = (d is not None and d <= 0.1) or same_road
        if not ok:
            continue
        s = (0 if exact else 0.2) + (d or 0) - (0.1 if same_road else 0)
        if best is None or s < best_score:
            best, best_score = c, s
    if best is None:
        return p["id"], {"status": "no_match", "checked": time.strftime("%Y-%m-%d"),
                         "candidates": len(cands)}
    score = best.get("visitorReviewScore")
    cnt = to_int(best.get("visitorReviewCount"))
    rec = {"naverPlaceId": best.get("id"), "naverName": best.get("name"),
           "naverAddr": best.get("fullAddress"), "kakaoName": p["name"],
           "checked": time.strftime("%Y-%m-%d")}
    try:
        rec["dist"] = round(km((p["lat"], p["lng"]), (float(best["y"]), float(best["x"]))) * 1000)
    except Exception:
        pass
    if score in (None, "", "null"):
        rec.update(status="norating" if (cnt or 0) > 0 else "none", ratingCount=cnt)
        return p["id"], rec
    try:
        rec["rating"] = round(float(score), 2)
    except Exception:
        rec.update(status="norating", ratingCount=cnt)
        return p["id"], rec
    rec["ratingCount"] = cnt
    rec["status"] = "ok"
    return p["id"], rec


def main():
    args = sys.argv[1:]
    deadline = time.time() + 12 * 60
    workers = 3
    limit = 800
    retry_errors = "--retry-errors" in args
    for i, a in enumerate(args):
        if a == "--deadline":
            hh, mm = args[i + 1].split(":")
            t = time.localtime()
            deadline = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, int(hh), int(mm), 0, 0, 0, -1))
        elif a == "--minutes":
            deadline = time.time() + float(args[i + 1]) * 60
        elif a == "--workers":
            workers = int(args[i + 1])
        elif a == "--limit":
            limit = int(args[i + 1])

    targets = load_targets(retry_errors)[:limit]
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    print(f"대상 {len(targets)}곳 (state {len(state)}건), workers={workers} "
          f"마감 {time.strftime('%H:%M:%S', time.localtime(deadline))}", flush=True)
    done = 0
    err_run = 0
    stop = False
    CH = workers * 3
    for s in range(0, len(targets), CH):
        if stop or time.time() >= deadline - 15:
            print("시간 상한 도달, 중단", flush=True)
            break
        chunk = targets[s:s + CH]
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(one, p) for p in chunk]
            for f in futs:
                try:
                    pid, val = f.result()
                except Exception:
                    continue
                state[pid] = val
                done += 1
                if val.get("status") == "error":
                    err_run += 1
                else:
                    err_run = 0
                if err_run >= 15:
                    print("연속 오류 15건 — 차단/한도로 보고 중단", flush=True)
                    stop = True
        ok = sum(1 for v in state.values() if v.get("status") == "ok")
        print(f"  {done}건 진행 / state {len(state)}건 (ok {ok}) {time.strftime('%H:%M:%S')}",
              flush=True)
        tmp = STATE + ".tmp"
        json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        os.replace(tmp, STATE)
        if stop:
            break
    tmp = STATE + ".tmp"
    json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, STATE)
    from collections import Counter
    c = Counter(v.get("status") for v in state.values())
    print("저장 완료:", dict(c), "->", STATE, flush=True)


def apply():
    state = json.load(open(STATE, encoding="utf-8"))
    path = os.path.join(BASE, "data", "places.json")
    doc = json.load(open(path, encoding="utf-8"))
    added = kept = 0
    for p in doc["items"]:
        if p.get("naverRating"):
            kept += 1
            continue
        v = state.get(p["id"]) or {}
        if v.get("status") != "ok" or not v.get("rating"):
            continue
        p["naverRating"] = round(float(v["rating"]), 2)
        if v.get("ratingCount") is not None:
            p["naverRatingCount"] = int(v["ratingCount"])
        added += 1
    doc["updated"] = time.strftime("%Y-%m-%d")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    have = sum(1 for p in doc["items"] if p.get("cat") in CATS and p.get("naverRating"))
    total = sum(1 for p in doc["items"] if p.get("cat") in CATS)
    print(f"신규 반영 {added}곳 (기존 유지 {kept}곳) / 네이버 별점 보유 {have} / {total}곳")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "apply":
        apply()
    else:
        main()
