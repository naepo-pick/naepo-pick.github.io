#!/usr/bin/env python3
"""영업시간이 비어 있는 식당·카페·술집만 카카오 장소 패널에서 다시 확인해 채운다.

- 대상: cat in food/cafe/bar 이고 hours 가 없는 곳
- 캐시(data/panel-cache)를 쓰지 않고 새로 받아 최신 값을 본다
- 요일 7개가 모두 해석되는 경우에만 채우고, 아니면 비워 둔다(추측하지 않음)
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naepo_hours as H  # noqa: E402

BASE = H.BASE
PATH = H.PATH
CATS = ("food", "cafe", "bar")


def fresh(cid):
    url = "https://place-api.map.kakao.com/places/panel3/" + cid
    req = urllib.request.Request(url, headers={"User-Agent": H.UA,
                                              "Referer": "https://place.map.kakao.com/" + cid})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"__error": str(e)[:80]}


def one(p):
    d = fresh(p["kakaoId"])
    if not d or d.get("__error"):
        return p["id"], None, d.get("__error") if isinstance(d, dict) else "error"
    h, always = H.parse_hours(d)
    return p["id"], (h, always), None


def main():
    data = json.load(open(PATH, encoding="utf-8"))
    todo = [p for p in data["items"]
            if p.get("cat") in CATS and not p.get("hours") and p.get("kakaoId")]
    print(f"영업시간 빈 곳 {len(todo)}곳 재확인")
    got = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for pid, res, err in ex.map(one, todo):
            if err:
                print(f"  ✗ {pid}: {err}")
                continue
            h, always = res
            if not h or len([d for d in h.values() if d]) == 0:
                print(f"  · {pid}: 카카오에도 영업시간 없음")
                continue
            for p in data["items"]:
                if p["id"] == pid:
                    p["hours"] = h
                    if always:
                        p["always"] = True
                    got += 1
                    print(f"  + {pid}: " + ", ".join(
                        f"{d} {'/'.join(v) if v else '휴무'}" for d, v in h.items()))
                    break
    data["updated"] = H.time.strftime("%Y-%m-%d")
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    left = sum(1 for p in data["items"] if p.get("cat") in CATS and not p.get("hours"))
    print(f"채움 {got}곳 / 남은 빈 곳 {left}곳")


if __name__ == "__main__":
    main()
