#!/usr/bin/env python3
"""카카오맵 place panel3(영업시간·전화·상태) 캐시 수집.

사용: python3 scripts/treats_panel.py <candidates.json> [--refresh]
결과: data/icecream/panel/<confirmid>.json
"""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "icecream", "panel")
os.makedirs(OUT, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
API = "https://place-api.map.kakao.com/places/panel3/"


def fetch(pid):
    path = os.path.join(OUT, f"{pid}.json")
    if os.path.exists(path) and os.path.getsize(path) > 500:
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
    src = sys.argv[1]
    rows = json.load(open(src, encoding="utf-8"))
    ids = [str(c["confirmid"]) for c in rows if c.get("confirmid")]
    print("대상", len(ids))
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n, (pid, st) in enumerate(ex.map(fetch, ids), 1):
            if st.startswith("fail"):
                print(" ", pid, st, file=sys.stderr)
            if n % 100 == 0:
                print(f"  {n}/{len(ids)}")
    print("완료", len([f for f in os.listdir(OUT) if f.endswith('.json')]))


if __name__ == "__main__":
    main()
