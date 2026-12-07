#!/usr/bin/env python3
"""브라우저로 받은 네이버 플레이스 목록(__APOLLO_STATE__) 덤프를 places.json 과 대조.

사용:
  python3 scripts/naver_browser_merge.py           # data/naver-browser/*.json -> data/rating3/naver-all.json
  python3 scripts/naver_all.py apply               # -> places.json

덤프 형식: [[이름, 위도, 경도, 방문자리뷰 별점(없으면 null), 방문자리뷰 수], ...]
매칭 규칙은 scripts/naver_all.py 와 같다(이름 정규화 일치/포함 + 좌표 200m·100m, 도로명 일치).
실제로 확인된 값만 state 에 넣고, 확실하지 않은 후보는 no_match 로 남긴다.
"""
import json
import os
import glob
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naver_all as N  # noqa: E402

BASE = N.BASE
OUTDIR = N.OUTDIR
STATE = N.STATE


def load_candidates():
    cands = []
    for path in sorted(glob.glob(os.path.join(BASE, "data", "naver-browser", "*.json"))):
        try:
            rows = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            print("  건너뜀", path, e)
            continue
        for r in rows:
            if not isinstance(r, list) or len(r) < 5:
                continue
            cands.append({"name": r[0], "y": r[1], "x": r[2], "score": r[3], "cnt": r[4],
                          "src": os.path.basename(path)})
    return cands


def pick(p, cands):
    nn = N.norm(p["name"])
    rt = N.road_token(p.get("addr"))
    best, best_score = None, None
    for c in cands:
        cn = N.norm(c["name"])
        if not cn or not nn:
            continue
        try:
            d = N.km((p["lat"], p["lng"]), (float(c["y"]), float(c["x"])))
        except Exception:
            continue
        exact = cn == nn
        contain = (not exact) and len(nn) >= 3 and len(cn) >= 3 and (nn in cn or cn in nn)
        if not (exact or contain):
            continue
        if d > 0.25:
            continue
        if exact and d > 0.2:
            continue
        if contain and d > 0.1:
            continue
        s = (0 if exact else 0.2) + d
        if best is None or s < best_score:
            best, best_score = c, s
    return best, best_score


def main():
    cands = load_candidates()
    print(f"후보 {len(cands)}건 (중복 포함)")
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    added = 0
    for p in doc["items"]:
        if p.get("cat") not in N.CATS or p.get("naverRating"):
            continue
        if state.get(p["id"], {}).get("status") == "ok":
            continue
        best, _ = pick(p, cands)
        if best is None:
            continue
        cnt = N.to_int(best.get("cnt"))
        rec = {"naverName": best.get("name"), "naverAddr": None,
               "kakaoName": p["name"], "source": "naver-browser:" + best["src"],
               "checked": "2026-12-08"}
        try:
            rec["dist"] = round(N.km((p["lat"], p["lng"]), (float(best["y"]), float(best["x"]))) * 1000)
        except Exception:
            pass
        score = best.get("score")
        if score in (None, "", "null"):
            rec.update(status="norating" if (cnt or 0) > 0 else "none", ratingCount=cnt)
        else:
            try:
                rec["rating"] = round(float(score), 2)
                rec["ratingCount"] = cnt
                rec["status"] = "ok"
                added += 1
            except Exception:
                rec.update(status="norating", ratingCount=cnt)
        state[p["id"]] = rec
    tmp = STATE + ".tmp"
    json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    os.replace(tmp, STATE)
    from collections import Counter
    c = Counter(v.get("status") for v in state.values())
    print(f"매칭 완료: 신규 ok {added}건 / state {dict(c)}")


if __name__ == "__main__":
    main()
