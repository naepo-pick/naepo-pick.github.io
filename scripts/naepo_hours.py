#!/usr/bin/env python3
"""내포픽 장소 영업시간·별점 보강 (카카오맵 장소 패널 공개 정보).

places.json 의 kakaoId 로 장소 패널을 받아 요일별 영업시간과 카카오 별점을 채운다.
값이 없는 곳은 비워 둔다(추측하지 않음).
"""
import json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(BASE, "data", "places.json")
CACHE = os.path.join(BASE, "data", "panel-cache")
os.makedirs(CACHE, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WK = {"월": "mon", "화": "tue", "수": "wed", "목": "thu", "금": "fri", "토": "sat", "일": "sun"}


def get(cid):
    path = os.path.join(CACHE, cid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        try:
            return json.load(open(path, encoding="utf-8"))
        except Exception:
            pass
    url = "https://place-api.map.kakao.com/places/panel3/" + cid
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://place.map.kakao.com/" + cid})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            return d
        except Exception:
            if i == 2:
                return {}
            time.sleep(0.7 * (i + 1))
    return {}


def _t(v):
    v = v.zfill(5)
    return "00:00" if v == "24:00" else v


def parse_range(txt):
    m = re.findall(r"(\d{1,2}:\d{2})\s*[~-]\s*(\d{1,2}:\d{2})", txt or "")
    if not m:
        return None
    if len(m) == 1:
        return [_t(m[0][0]), _t(m[0][1])]
    return [m[0][0].zfill(5), m[-1][1].zfill(5), m[-1][0].zfill(5), m[0][1].zfill(5)] if False else \
           [m[0][0].zfill(5), m[0][1].zfill(5), m[1][0].zfill(5), m[1][1].zfill(5)]


def parse_hours(panel):
    oh = panel.get("open_hours") or {}
    wk = (oh.get("week_from_today") or {}).get("week_periods") or []
    out, always = {}, False
    for period in wk:
        for d in period.get("days") or []:
            desc = d.get("day_of_the_week_desc") or ""
            key = WK.get(desc[:1])
            if not key:
                continue
            on = d.get("on_days") or {}
            txt = on.get("start_end_time_desc") or ""
            if "24시간" in txt or "24시간" in (d.get("off_days_desc") or ""):
                out[key] = []
                always = True
                continue
            rng = parse_range(txt)
            out[key] = rng if rng else []
    if not out:
        return None, False
    for d in DAYS:
        out.setdefault(d, [])
    return {d: out[d] for d in DAYS}, always


def one(p):
    cid = p.get("kakaoId")
    if not cid:
        return p, {}
    d = get(cid)
    h, always = parse_hours(d) if d else (None, False)
    rv = (d.get("kakaomap_review") or {}).get("score_set") or {}
    score = rv.get("average_score")
    cnt = rv.get("review_count")
    return p, {"hours": h, "always": always, "score": score, "cnt": cnt}


def main():
    data = json.load(open(PATH, encoding="utf-8"))
    items = data["items"]
    todo = [p for p in items if p.get("kakaoId")]
    got_h = got_r = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for p, info in ex.map(one, todo):
            if info.get("hours"):
                p["hours"] = info["hours"]
                got_h += 1
            if info.get("always"):
                p["always"] = True
            if info.get("score"):
                p["rating"] = round(float(info["score"]), 1)
                p["ratingSource"] = "kakao"
                got_r += 1
            if info.get("cnt"):
                p["ratingCount"] = int(info["cnt"])
            if p.get("ratingCount") and not p.get("rating"):
                p.pop("ratingCount", None)  # 별점 없이 후기 수만 두지 않는다
            desc = [p["addr"]]
            if p.get("phone"):
                desc.append("전화 " + p["phone"])
            p["desc"] = " · ".join(desc)
    data["items"] = items
    json.dump(data, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"영업시간 {got_h}곳 · 별점 {got_r}곳 / 전체 {len(items)}곳")


if __name__ == "__main__":
    main()
