#!/usr/bin/env python3
"""내포픽 네이버 별점 빈자리 재확인 (no_match / norating / none).

사용:
  python3 scripts/naepo_rating_gapfill.py plan        # 대상·검색어만 확인 (네트워크 없음)
  python3 scripts/naepo_rating_gapfill.py run [--workers 3] [--limit N] [--minutes M]
  python3 scripts/naepo_rating_gapfill.py apply       # state -> places.json (신규만)

방식
 1) 네이버 플레이스 모바일 목록 API(pcmap/m.place) __APOLLO_STATE__ 를 검색어를 바꿔가며 조회
    - 검색어 1: 가게 이름 그대로 (기존 방식)
    - 검색어 2: 상호 첫 낱말(지점명 제거) + 읍/면/동 힌트
    - 검색어 3: 도로명주소 토큰만
 2) 후보 매칭은 엄격하게: 이름 정규화 일치 + 200m / 이름 포함 + 100m /
    상호 앞낱말 일치 + 60m / 같은 도로명 + 150m
 3) 점수는 목록 응답 visitorReviewScore, 없으면 상세 페이지 PlaceDetailBase.visitorReviewsScore
    (권위값)로 확인. 둘 다 없으면 norating(네이버가 별점 비공개)로 기록.
 4) 확인된 값만 저장. 기존 naverRating 은 덮어쓰지 않는다.
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naver_all as N  # noqa: E402

BASE = N.BASE
OUTDIR = N.OUTDIR
STATE = os.path.join(OUTDIR, "naver-all.json")
GAP = os.path.join(OUTDIR, "naver-gap.json")
UA = N.UA
CATS = N.CATS


def norm(s):
    return N.norm(s)


def km(a, b):
    return N.km(a, b)


def hint_of(addr):
    m = re.search(r"([가-힣0-9]+(?:동|읍|면))", addr or "")
    return m.group(1) if m else ""


def brand_of(name):
    """'겐로쿠우동 충남내포신도시점' -> '겐로쿠우동'."""
    t = str(name or "").strip().split()
    return t[0] if t else ""


def queries(p):
    qs = [p["name"]]
    b = brand_of(p["name"])
    h = hint_of(p.get("addr"))
    if b and b != p["name"]:
        qs.append(f"{b} {h}".strip() if h else b)
    rt = N.road_token(p.get("addr"))
    if rt:
        qs.append(rt)
    out = []
    for q in qs:
        if q and q not in out:
            out.append(q)
    return out


def fetch(query, p):
    """검색어 하나로 목록 API 조회 -> PlaceListBusinessesItem 목록."""
    import urllib.parse
    for attempt in range(2):
        host = N.HOSTS[attempt % len(N.HOSTS)]
        url = (f"https://{host}/place/list?query={urllib.parse.quote(query)}"
               f"&x={p['lng']}&y={p['lat']}")
        try:
            r = subprocess.run(["curl", "-sSL", "-m", "25", "--compressed", "-A", UA,
                                "-H", f"Referer: https://{host}/",
                                "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                               capture_output=True, text=True)
            body = r.stdout or ""
            m = re.search(r"window\.__APOLLO_STATE__ = (\{.*?\});\s*\n", body, re.S)
            if len(body) < 3000 or not m:
                time.sleep(1.0)
                continue
            data = json.loads(m.group(1))
            return [v for k, v in data.items() if k.startswith("PlaceListBusinessesItem:")]
        except Exception:
            time.sleep(1.0)
    return None


def detail_score(pid):
    """상세 리뷰 탭의 PlaceDetailBase.visitorReviewsScore (권위값). 없으면 (None, None)."""
    for host in ("m.place.naver.com", "pcmap.place.naver.com"):
        url = f"https://{host}/place/{pid}/review/visitor"
        try:
            r = subprocess.run(["curl", "-sSL", "-m", "30", "--compressed", "-A", UA,
                                "-H", f"Referer: https://{host}/",
                                "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                               capture_output=True, text=True)
            body = r.stdout or ""
            m = re.search(r"window\.__APOLLO_STATE__ = (\{.*?\});\s*\n", body, re.S)
            if not m:
                continue
            data = json.loads(m.group(1))
            for k, v in data.items():
                if k.startswith("PlaceDetailBase:") and v.get("id") == str(pid):
                    return v.get("visitorReviewsScore"), v.get("visitorReviewsTotal")
            return None, None
        except Exception:
            continue
    return None, None


def name_sim(a, b):
    """이름 유사도(정규화 기준). 도로명·위치만 같은 다른 가게를 걸러낸다."""
    from difflib import SequenceMatcher
    x, y = norm(a), norm(b)
    if not x or not y:
        return 0.0
    if x in y or y in x:
        return 1.0
    best = SequenceMatcher(None, x, y).ratio()
    if len(x) >= 3 and (x[:3] in y or y[:3] in x):
        best = max(best, 0.6)
    return best


def pick(p, cands):
    """엄격 매칭. (cand, match, dist_m) 또는 (None, None, None)."""
    nn = norm(p["name"])
    nb = norm(brand_of(p["name"]))
    rt = N.road_token(p.get("addr"))
    best, best_score, best_m = None, None, None
    for c in cands:
        cn = norm(c.get("name"))
        if not cn or not nn:
            continue
        try:
            d = km((p["lat"], p["lng"]), (float(c["y"]), float(c["x"])))
        except Exception:
            continue
        dm = round(d * 1000)
        exact = cn == nn
        contain = (not exact) and len(nn) >= 3 and len(cn) >= 3 and (nn in cn or cn in nn)
        brand = (not exact and not contain and len(nb) >= 3
                 and (cn == nb or cn.startswith(nb) or nb.startswith(cn)))
        same_road = bool(rt) and rt in re.sub(r"\s+", "", (c.get("fullAddress") or "")
                                              + (c.get("roadAddress") or ""))
        if exact and dm <= 200:
            m, s = "exact", dm
        elif contain and dm <= 100:
            m, s = "contain", dm + 5
        elif brand and dm <= 60:
            m, s = "brand", dm + 10
        elif same_road and dm <= 150 and (
                name_sim(p["name"], c.get("name")) >= 0.70
                or (nn and nn in norm((c.get("fullAddress") or "") + (c.get("roadAddress") or "")))):
            m, s = "road", dm + 20
        else:
            continue
        if best is None or s < best_score:
            best, best_score, best_m = c, s, m
    if best is None:
        return None, None, None
    try:
        dm = round(km((p["lat"], p["lng"]), (float(best["y"]), float(best["x"]))) * 1000)
    except Exception:
        dm = None
    return best, best_m, dm


def load_targets(only=None):
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    state = json.load(open(STATE, encoding="utf-8"))
    gap = json.load(open(GAP, encoding="utf-8")) if os.path.exists(GAP) else {}
    out = []
    for p in doc["items"]:
        if p.get("cat") not in CATS or p.get("naverRating"):
            continue
        st = state.get(p["id"]) or {}
        if only == "nomatch":
            if st.get("status") not in ("no_match", "none"):
                continue
        elif only == "bare":
            # 브라우저 덤프로 들어와 placeId 가 없는 norating — 한 번만 재확인
            if st.get("status") != "norating" or st.get("naverPlaceId"):
                continue
        if p["id"] in gap and gap[p["id"]].get("status") != "no_match":
            continue
        out.append(p)
    # 카카오 후기 많은(노출 큰) 곳부터
    out.sort(key=lambda p: (-(p.get("ratingCount") or 0), p["cat"], p["name"]))
    return out, state, gap


def one(p):
    tried = []
    for q in queries(p):
        cands = fetch(q, p)
        if cands is None:
            tried.append((q, "fetch_fail", 0))
            continue
        rec_c, m, dm = pick(p, cands)
        tried.append((q, m or f"no_match({len(cands)})", dm or 0))
        if rec_c is None:
            continue
        pid = rec_c.get("id")
        score = rec_c.get("visitorReviewScore")
        cnt = N.to_int(rec_c.get("visitorReviewCount"))
        src = "list:" + q
        if score in (None, "", "null"):
            score, total = detail_score(pid)
            src = "detail"
            if total is not None:
                cnt = total
        rec = {"naverPlaceId": pid, "naverName": rec_c.get("name"),
               "naverAddr": rec_c.get("fullAddress"), "kakaoName": p["name"],
               "match": m, "dist": dm, "source": src, "tried": tried,
               "checked": time.strftime("%Y-%m-%d")}
        if score not in (None, "", "null"):
            try:
                if float(score) > 0:
                    rec["rating"] = round(float(score), 2)
                    rec["ratingCount"] = cnt
                    rec["status"] = "ok"
                    return p["id"], rec
            except Exception:
                pass
        rec.update(status="norating", ratingCount=cnt,
                   note="네이버가 방문자리뷰 별점을 비공개(showVisitorReviewScore=false) 또는 별점 없음")
        return p["id"], rec
    return p["id"], {"status": "no_match", "tried": tried,
                     "checked": time.strftime("%Y-%m-%d")}


def main():
    args = sys.argv[1:]
    workers, limit, minutes = 2, 100000, 25.0
    for i, a in enumerate(args):
        if a == "--workers":
            workers = int(args[i + 1])
        elif a == "--limit":
            limit = int(args[i + 1])
        elif a == "--minutes":
            minutes = float(args[i + 1])
    deadline = time.time() + minutes * 60
    only = None
    for i, a in enumerate(args):
        if a == "--only":
            only = args[i + 1]
    targets, state, gap = load_targets(only)
    targets = targets[:limit]
    print(f"대상 {len(targets)}곳 / 기존 state {len(state)}건 / gap {len(gap)}건, "
          f"workers={workers}", flush=True)
    done = gained = 0
    stop = False
    CH = workers * 4
    for s in range(0, len(targets), CH):
        if stop or time.time() >= deadline - 20:
            print("시간 상한 도달, 중단", flush=True)
            break
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(one, p) for p in targets[s:s + CH]]
            for f in futs:
                try:
                    pid, rec = f.result()
                except Exception:
                    continue
                if pid in gap and gap[pid].get("status") in ("ok", "norating"):
                    continue
                gap[pid] = rec
                done += 1
                if rec.get("status") == "ok":
                    gained += 1
                    print(f"  + {pid} {rec.get('rating')} ({rec.get('match')}, "
                          f"{rec.get('dist')}m, {rec.get('source')})", flush=True)
        print(f"  {done}건 처리 / 신규 별점 {gained}건 {time.strftime('%H:%M:%S')}", flush=True)
        tmp = GAP + ".tmp"
        json.dump(gap, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        os.replace(tmp, GAP)
    tmp = GAP + ".tmp"
    json.dump(gap, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, GAP)
    from collections import Counter
    print("저장:", dict(Counter(v.get("status") for v in gap.values())), "->", GAP, flush=True)


def apply():
    gap = json.load(open(GAP, encoding="utf-8"))
    path = os.path.join(BASE, "data", "places.json")
    doc = json.load(open(path, encoding="utf-8"))
    added = skipped = 0
    for p in doc["items"]:
        if p.get("naverRating"):
            continue
        v = gap.get(p["id"]) or {}
        if v.get("status") != "ok" or not v.get("rating"):
            continue
        if float(v["rating"]) <= 0:
            skipped += 1
            continue
        if (v.get("match") in ("road", "brand", "contain", "exact")
                and name_sim(p["name"], v.get("naverName")) < 0.45):
            skipped += 1
            print(f"  제외(이름 불일치): {p['name']} <-> {v.get('naverName')}")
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
    print(f"네이버 별점 신규 반영 {added}곳 / 보유 {have} / {total}곳")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "apply":
        apply()
    elif cmd == "plan":
        targets, state, gap = load_targets()
        print(f"대상 {len(targets)}곳")
        for p in targets[:12]:
            print(" ", p["name"], "|", p["cat"], "|", queries(p))
    else:
        main()
