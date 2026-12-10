#!/usr/bin/env python3
"""내포픽 네이버 별점 넓은 검색어 풀 수집.

가게 하나씩 조회하는 대신, 지역+업종 넓은 검색어(예: '홍북읍 맛집')의 목록 응답
(__APOLLO_STATE__)에 담긴 후보를 한 번에 모아 내포픽 장소와 엄격히 대조한다.
요청 수가 적어 차단 위험이 낮다.

사용:
  python3 scripts/naepo_naver_pool.py run [--gap 4]
  python3 scripts/naepo_naver_pool.py apply   # data/rating3/naver-pool.json -> places.json (신규만)
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naver_all as N  # noqa: E402
import naepo_rating_gapfill as G  # noqa: E402

BASE = N.BASE
OUTDIR = N.OUTDIR
POOL = os.path.join(OUTDIR, "naver-pool.json")
CAND = os.path.join(OUTDIR, "naver-pool-cand.json")
DONE = os.path.join(OUTDIR, "naver-pool-done.json")

AREAS = [
    ("홍북읍", 36.6600, 126.6800),
    ("삽교읍", 36.6850, 126.7400),
    ("내포신도시", 36.6700, 126.6800),
    ("홍성읍", 36.6010, 126.6600),
    ("예산읍", 36.6790, 126.8450),
]
KINDS = ["맛집", "카페", "술집", "국밥", "고기", "치킨", "분식", "일식",
         "베이커리", "피자"]


def fetch_pool(query, y, x):
    for attempt in range(2):
        host = N.HOSTS[attempt % len(N.HOSTS)]
        url = (f"https://{host}/place/list?query={urllib.parse.quote(query)}"
               f"&x={x}&y={y}")
        try:
            r = subprocess.run(["curl", "-sSL", "-m", "30", "--compressed", "-A", N.UA,
                                "-H", f"Referer: https://{host}/",
                                "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                               capture_output=True, text=True)
            body = r.stdout or ""
            m = re.search(r"window\.__APOLLO_STATE__ = (\{.*?\});\s*\n", body, re.S)
            if len(body) < 3000 or not m:
                time.sleep(2 + attempt * 2)
                continue
            data = json.loads(m.group(1))
            items = [v for k, v in data.items() if k.startswith("PlaceListBusinessesItem:")]
            return items
        except Exception:
            time.sleep(2 + attempt * 2)
    return None


def main():
    args = sys.argv[1:]
    gap_s = 4.0
    for i, a in enumerate(args):
        if a == "--gap":
            gap_s = float(args[i + 1])
    cands = {}
    fails = 0
    done = set()
    if os.path.exists(CAND):
        cands = json.load(open(CAND, encoding="utf-8"))
    if os.path.exists(DONE):
        done = set(json.load(open(DONE, encoding="utf-8")))
    for area, y, x in AREAS:
        for kind in KINDS:
            q = f"{area} {kind}"
            if q in done:
                continue
            items = fetch_pool(q, y, x)
            if items is None:
                fails += 1
                print(f"  ✗ {q} 실패", flush=True)
                time.sleep(gap_s * 3)
                if fails >= 5:
                    print("연속 실패 — 중단", flush=True)
                    return
                continue
            fails = 0
            n = 0
            for it in items:
                pid = it.get("id")
                if not pid:
                    continue
                cands[pid] = {"id": pid, "name": it.get("name"), "x": it.get("x"), "y": it.get("y"),
                              "score": it.get("visitorReviewScore"),
                              "count": it.get("visitorReviewCount"),
                              "addr": it.get("fullAddress") or it.get("roadAddress"),
                              "fullAddress": it.get("fullAddress") or "",
                              "roadAddress": it.get("roadAddress") or "",
                              "cat": it.get("category"), "q": q}
                n += 1
            print(f"  {q}: {len(items)}곳 (누적 후보 {len(cands)}) {time.strftime('%H:%M:%S')}",
                  flush=True)
            json.dump(cands, open(CAND, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            done.add(q)
            json.dump(sorted(done), open(DONE, "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(gap_s)
    print("풀 수집 완료:", len(cands), "후보", flush=True)


def match_all():
    cands = list(json.load(open(CAND, encoding="utf-8")).values())
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    gap = json.load(open(G.GAP, encoding="utf-8")) if os.path.exists(G.GAP) else {}
    out = json.load(open(POOL, encoding="utf-8")) if os.path.exists(POOL) else {}
    added = 0
    for p in doc["items"]:
        if p.get("cat") not in N.CATS or p.get("naverRating"):
            continue
        if gap.get(p["id"], {}).get("status") in ("ok", "norating"):
            continue
        best, m, dm = G.pick(p, cands)
        if best is None:
            continue
        rec = {"naverPlaceId": best.get("id") if "id" in best else None,
               "naverName": best.get("name"), "naverAddr": best.get("addr"),
               "kakaoName": p["name"], "match": m, "dist": dm,
               "source": "pool:" + (best.get("q") or ""),
               "checked": time.strftime("%Y-%m-%d")}
        score = best.get("score")
        cnt = N.to_int(best.get("count"))
        if score not in (None, "", "null"):
            try:
                if float(score) > 0:
                    rec.update(status="ok", rating=round(float(score), 2), ratingCount=cnt)
                    out[p["id"]] = rec
                    added += 1
                    print(f"  + {p['name']} {rec['rating']} ({m}, {dm}m) ← {best.get('name')}")
                    continue
            except Exception:
                pass
        rec.update(status="norating", ratingCount=cnt)
        out[p["id"]] = rec
    json.dump(out, open(POOL, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("풀 매칭: 신규 별점", added, "건 ->", POOL)


def apply():
    pool = json.load(open(POOL, encoding="utf-8"))
    path = os.path.join(BASE, "data", "places.json")
    doc = json.load(open(path, encoding="utf-8"))
    added = 0
    for p in doc["items"]:
        if p.get("naverRating"):
            continue
        v = pool.get(p["id"]) or {}
        if v.get("status") != "ok" or not v.get("rating") or float(v["rating"]) <= 0:
            continue
        if G.name_sim(p["name"], v.get("naverName")) < 0.45:
            print("  제외(이름 불일치):", p["name"], "<->", v.get("naverName"))
            continue
        p["naverRating"] = round(float(v["rating"]), 2)
        if v.get("ratingCount") is not None:
            p["naverRatingCount"] = int(v["ratingCount"])
        added += 1
    doc["updated"] = time.strftime("%Y-%m-%d")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    have = sum(1 for p in doc["items"] if p.get("cat") in N.CATS and p.get("naverRating"))
    total = sum(1 for p in doc["items"] if p.get("cat") in N.CATS)
    print(f"네이버 별점 신규 반영 {added}곳 / 보유 {have} / {total}곳")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        main()
    elif cmd == "match":
        match_all()
    elif cmd == "apply":
        apply()
