#!/usr/bin/env python3
"""청주 병의원·약국 후보의 카카오 장소 패널(영업시간·전화·상태·카테고리) 수집.

사용: python3 scripts/medical_panel.py [--limit N]
결과: data/medical/panel/<confirmid>.json
"""
import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "medical", "panel")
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
    rows = json.load(open(os.path.join(BASE, "data", "medical", "candidates.json"), encoding="utf-8"))
    ids = [str(c["confirmid"]) for c in rows if c.get("confirmid")]
    todo = [p for p in ids if not (os.path.exists(os.path.join(OUT, f"{p}.json")) and os.path.getsize(os.path.join(OUT, f"{p}.json")) > 300)]
    if limit:
        todo = todo[:limit]
    print(f"대상 {len(ids)} · 남음 {len(todo)}")
    ok = 0
    with ThreadPoolExecutor(max_workers=10) as ex:
        for n, (pid, st) in enumerate(ex.map(fetch, todo), 1):
            if st == "ok":
                ok += 1
            elif st.startswith("fail"):
                print(" ", pid, st, file=sys.stderr)
            if n % 200 == 0:
                print(f"  {n}/{len(todo)} ok={ok}", flush=True)
    print("완료", ok, "· 캐시", len([f for f in os.listdir(OUT) if f.endswith(".json")]))


if __name__ == "__main__":
    main()
