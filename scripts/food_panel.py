#!/usr/bin/env python3
"""청주 식당·술집 후보의 카카오 장소 패널(영업시간·전화·상태·카테고리) 수집.

사용: python3 scripts/food_panel.py [--limit N] [--time-budget 초]
결과: data/food/panel/<confirmid>.json (이미 받은 곳은 건너뛰므로 이어서 실행 가능)
"""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "food", "panel")
os.makedirs(OUT, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
API = "https://place-api.map.kakao.com/places/panel3/"


def fetch(pid):
    path = os.path.join(OUT, f"{pid}.json")
    if os.path.exists(path) and os.path.getsize(path) > 300:
        return pid, "skip"
    url = API + str(pid)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": f"https://place.map.kakao.com/{pid}"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
            json.loads(body.decode("utf-8", "replace"))
            with open(path, "wb") as f:
                f.write(body)
            return pid, "ok"
        except Exception as e:
            if i == 2:
                return pid, f"fail {e}"
            time.sleep(1.0 * (i + 1))
    return pid, "fail"


def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    budget = 200.0
    if "--time-budget" in sys.argv:
        budget = float(sys.argv[sys.argv.index("--time-budget") + 1])
    rows = json.load(open(os.path.join(BASE, "data", "food", "candidates-sel.json"), encoding="utf-8"))
    ids = [str(c["confirmid"]) for c in rows if c.get("confirmid")]
    todo = [p for p in ids if not (os.path.exists(os.path.join(OUT, f"{p}.json")) and os.path.getsize(os.path.join(OUT, f"{p}.json")) > 300)]
    if limit:
        todo = todo[:limit]
    print(f"대상 {len(ids)} · 남음 {len(todo)}", flush=True)
    ok = fails = 0
    t0 = time.time()
    CH = 600
    for i in range(0, len(todo), CH):
        chunk = todo[i:i + CH]
        with ThreadPoolExecutor(max_workers=12) as ex:
            for pid, st in ex.map(fetch, chunk):
                if st == "ok":
                    ok += 1
                elif st.startswith("fail"):
                    fails += 1
                    if fails <= 5:
                        print(" ", pid, st, file=sys.stderr)
        print(f"  {min(i + CH, len(todo))}/{len(todo)} ok={ok} fail={fails} {time.time() - t0:.0f}s", flush=True)
        if time.time() - t0 > budget:
            break
    left = len([p for p in ids if not (os.path.exists(os.path.join(OUT, f"{p}.json")) and os.path.getsize(os.path.join(OUT, f"{p}.json")) > 300)])
    print("완료", ok, "실패", fails, "남음", left, f"{time.time() - t0:.0f}s · 캐시", len([f for f in os.listdir(OUT) if f.endswith(".json")]))


if __name__ == "__main__":
    main()
