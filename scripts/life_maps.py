#!/usr/bin/env python3
"""spec.json 의 기관마다 `maps places` 로 장소 후보를 받아 저장한다 (data/life/maps/*.json).

- 카카오 후보의 도로명 주소·전화·좌표, 구글 후보의 운영시간을 함께 남겨 교차 확인에 쓴다.
사용: python3 scripts/life_maps.py [--limit 5]
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFE = os.path.join(BASE, "data", "life")
OUT = os.path.join(LIFE, "maps")
os.makedirs(OUT, exist_ok=True)


def slug(s):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", s)[:60]


def run(entry):
    name = entry["name"]
    q = entry["query"]
    if "청주" not in q:
        q = q + " 청주"
    path = os.path.join(OUT, slug(name) + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return name, "skip"
    r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                       capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return name, "fail"
    if not d.get("ok"):
        return name, "fail"
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"query": q, "places": d["data"]["places"]}, f, ensure_ascii=False, indent=1)
    return name, "ok"


def main():
    spec = json.load(open(os.path.join(LIFE, "spec.json"), encoding="utf-8"))["items"]
    ok = fail = skip = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for name, st in ex.map(run, spec):
            if st == "ok":
                ok += 1
            elif st == "skip":
                skip += 1
            else:
                fail += 1
                print("  !", name, file=sys.stderr)
    print(f"maps 완료 ok={ok} skip={skip} fail={fail}")


if __name__ == "__main__":
    main()
