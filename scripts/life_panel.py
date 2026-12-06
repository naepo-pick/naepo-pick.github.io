#!/usr/bin/env python3
"""청주 공공기관 장소 상세(panel3) 일괄 수집 → data/life/panel/<confirmid>.json

사용: python3 scripts/life_collect.py enrich
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFE = os.path.join(BASE, "data", "life")
PANEL = os.path.join(LIFE, "panel")
os.makedirs(PANEL, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PANEL_API = "https://place-api.map.kakao.com/places/panel3/"


def fetch_panel(cid):
    path = os.path.join(PANEL, f"{cid}.json")
    if os.path.exists(path) and os.path.getsize(path) > 300:
        return cid, "skip"
    url = PANEL_API + str(cid)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": f"https://place.map.kakao.com/{cid}"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read()
            json.loads(body.decode("utf-8", "replace"))
            with open(path, "wb") as f:
                f.write(body)
            return cid, "ok"
        except Exception as e:
            if i == 2:
                return cid, f"fail {e}"
            time.sleep(1.0 * (i + 1))
    return cid, "fail"


def enrich():
    spec = json.load(open(os.path.join(LIFE, "spec.json"), encoding="utf-8"))["items"]
    ids = sorted({str(e["confirmid"]) for e in spec if e.get("confirmid")})
    todo = [i for i in ids if not (os.path.exists(os.path.join(PANEL, f"{i}.json"))
                                   and os.path.getsize(os.path.join(PANEL, f"{i}.json")) > 300)]
    print(f"대상 {len(ids)} · 남음 {len(todo)}", flush=True)
    ok = fail = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for cid, st in ex.map(fetch_panel, todo):
            if st == "ok":
                ok += 1
            elif st.startswith("fail"):
                fail += 1
                print("  !", cid, st, file=sys.stderr)
    print("완료", ok, "실패", fail)


if __name__ == "__main__":
    enrich()
