#!/usr/bin/env python3
"""청주 공공기관(생활·행정) 후보 수집 + 장소 상세(panel3) 수집.

사용:
  python3 scripts/life_collect.py discover      # 카카오맵 검색으로 후보 모으기 (data/life/pool.json)
  python3 scripts/life_collect.py enrich        # 선별 목록(spec.json)의 장소 상세 받기 (data/life/panel/<id>.json)
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFE = os.path.join(BASE, "data", "life")
PANEL = os.path.join(LIFE, "panel")
os.makedirs(PANEL, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
SEARCH = "https://search.map.kakao.com/mapsearch/map.daum"
PANEL_API = "https://place-api.map.kakao.com/places/panel3/"

SEED_QUERIES = [
    ("행정복지센터", "청주 행정복지센터", 9),
    ("행정복지센터", "청주 읍사무소", 2),
    ("행정복지센터", "청주 면사무소", 4),
    ("지구대", "청주 지구대", 3),
    ("파출소", "청주 파출소", 3),
    ("119", "청주 119안전센터", 2),
    ("도서관", "청주 도서관", 6),
    ("경찰서", "청주 경찰서", 2),
    ("소방서", "청주 소방서", 2),
    ("세무서", "청주 세무서", 1),
    ("기관", "청주 국민연금공단", 1),
    ("기관", "청주 국민건강보험공단", 1),
    ("기관", "청주 고용복지플러스센터", 1),
    ("기관", "청주교육지원청", 1),
    ("기관", "충북지방병무청", 1),
    ("기관", "청주지방법원", 1),
    ("기관", "청주지방검찰청", 1),
    ("기관", "청주등기소", 1),
    ("기관", "청주시청", 2),
    ("기관", "청주 구청", 2),
]


def get_json(url, headers, tries=3):
    req = urllib.request.Request(url, headers=headers)
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == tries - 1:
                return {"__error__": str(e)}
            time.sleep(1.0 * (i + 1))


def search(q, page):
    url = SEARCH + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0", "page": page})
    return get_json(url, {"User-Agent": UA, "Referer": "https://map.kakao.com/"})


def discover():
    pool = {}
    for kind, q, pages in SEED_QUERIES:
        for pg in range(1, pages + 1):
            d = search(q, pg)
            if "__error__" in d:
                print(f"  ! {q} p{pg} {d['__error__']}", file=sys.stderr)
                continue
            places = d.get("place") or []
            added = 0
            for p in places:
                addr = p.get("new_address") or p.get("address") or ""
                if "청주" not in addr:
                    continue
                cid = str(p.get("confirmid") or p.get("id") or "")
                if not cid:
                    continue
                if cid not in pool:
                    pool[cid] = {
                        "confirmid": cid,
                        "name": p.get("name"),
                        "addr": addr,
                        "jibun": p.get("address") or "",
                        "tel": p.get("tel"),
                        "lat": p.get("lat"),
                        "lng": p.get("lon") or p.get("lng"),
                        "cat": (p.get("category") or ""),
                        "kind": kind,
                        "queries": [],
                    }
                    added += 1
                if q not in pool[cid]["queries"]:
                    pool[cid]["queries"].append(q)
            print(f"  {q} p{pg}: {len(places)}곳 (신규 {added})", flush=True)
            if len(places) < 15:
                break
            time.sleep(0.25)
    out = os.path.join(LIFE, "pool.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(list(pool.values()), f, ensure_ascii=False, indent=1)
    print("후보", len(pool), "→", out)


def load_spec():
    path = os.path.join(LIFE, "spec.json")
    return json.load(open(path, encoding="utf-8"))


def fetch_panel(cid):
    path = os.path.join(PANEL, f"{cid}.json")
    if os.path.exists(path) and os.path.getsize(path) > 300:
        return cid, "skip"
    d = get_json(PANEL_API + str(cid), {"User-Agent": UA, "Referer": f"https://place.map.kakao.com/{cid}"})
    if "__error__" in d:
        return cid, "fail " + d["__error__"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    return cid, "ok"


def enrich():
    spec = load_spec()
    ids = sorted({str(e["confirmid"]) for e in spec if e.get("confirmid")})
    todo = [i for i in ids if not (os.path.exists(os.path.join(PANEL, f"{i}.json")) and os.path.getsize(os.path.join(PANEL, f"{i}.json")) > 300)]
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
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "discover":
        discover()
    elif cmd == "enrich":
        enrich()
    else:
        print(__doc__)
