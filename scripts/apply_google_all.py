#!/usr/bin/env python3
"""google-all.json 의 확인된 구글 별점을 places.json 에 병합.

- 기존 googleRating 은 덮어쓰지 않는다.
- match 가 contain/near 이고 dist>120m 인 항목은 오매칭 위험이 있어 제외.
- match 가 loc(영문·번역 이름, 위치 일치) 이고 dist>12m 인 항목은 제외.
- 반영/제외 결과를 data/rating3/reject-all.json 에 남긴다.
"""
import json
import os
import re
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(BASE, "data", "rating3")

# 구글에 업종만 적힌 일반명·전혀 다른 상호가 같은 위치에 있는 경우는 오매칭으로 본다.
GENERIC = {"restaurant", "koreanrestaurant", "chineserestaurant", "japaneserestaurant",
           "cafe", "coffeeshop", "bar", "bakery", "food", "meal", "store", "shop",
           "식당", "음식점", "카페", "주점", "분식", "술집"}


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def name_ok(pname, gname):
    """위치만 같은 다른 가게를 걸러낸다.

    - 구글 이름이 일반 업종명이면 제외
    - 구글 이름이 한글이면 한글 상호 앞 3자가 서로 겹쳐야 함(영문·번역 이름은 통과)
    """
    gn = norm(gname)
    if not gn or gn in GENERIC:
        return False
    if not re.search(r"[가-힣]", gname or ""):
        return True
    a, b = norm(pname), gn
    head = a[:3] if len(a) >= 3 else a
    return head in b or (len(b) >= 3 and b[:3] in a)


def main():
    state = json.load(open(os.path.join(OUTDIR, "google-all.json"), encoding="utf-8"))
    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    arts = {"google": {}, "naver": {}}
    rp = os.path.join(OUTDIR, "reject-all.json")
    if os.path.exists(rp):
        old = json.load(open(rp, encoding="utf-8"))
        arts["google"].update(old.get("google") or {})
    cnt = added = overwrite_skipped = dropped = 0
    for p in doc["items"]:
        v = state.get(p["id"])
        if not v:
            continue
        st = v.get("status")
        if st == "ok":
            m, dist = v.get("match"), v.get("dist") or 0
            if (m in ("contain", "near") and dist > 120) or (m == "loc" and dist > 12):
                dropped += 1
                arts["google"][p["id"]] = f"구글 후보 '{v.get('googleName')}' 는 {dist}m 거리로 오매칭 위험, 제외"
                continue
            if m == "loc" and not name_ok(p["name"], v.get("googleName")):
                dropped += 1
                arts["google"][p["id"]] = (f"위치만 같은 다른 가게로 보임('{v.get('googleName')}' "
                                            f"{dist}m), 별점 제외")
                continue
            if p.get("googleRating"):
                overwrite_skipped += 1
                continue
            p["googleRating"] = round(float(v["rating"]), 1)
            if v.get("ratingCount") is not None:
                p["googleRatingCount"] = int(v["ratingCount"])
            cnt += 1
            arts["google"].pop(p["id"], None)
        elif st in ("no_match", "norating", "no_result"):
            if not p.get("googleRating"):
                arts["google"][p["id"]] = {
                    "no_match": "구글 지도에서 동일 가게를 확인하지 못함",
                    "norating": "구글 지도 항목은 있으나 별점 없음",
                    "no_result": "구글 지도 검색 결과 없음",
                }[st]
    doc["updated"] = time.strftime("%Y-%m-%d")
    with open(os.path.join(BASE, "data", "places.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    json.dump({"updated": time.strftime("%Y-%m-%d"), **arts},
              open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"구글 별점 신규 반영 {cnt}곳 / 거리 오매칭 제외 {dropped}곳 / 기존값 유지 {overwrite_skipped}곳")
    print(f"제외 기록 {len(arts['google'])}곳 -> {rp}")


if __name__ == "__main__":
    main()
