#!/usr/bin/env python3
"""내포픽 새 가게 후보 찾기 (카카오맵 공개 검색).

places.json 에 아직 없는 가게를 카카오맵 검색으로 모아 후기 수 순으로 보여 준다.
실제 추가는 naepo_append.py 로 한다(검증된 값만).

사용: python3 scripts/naepo_discover.py [--min-review 20] [--pages 3]
"""
import json
import os
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import naepo_collect as NC  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "rating3", "discover.json")

QUERIES = list(NC.QUERIES) + [
    # 내포신도시·홍성·예산 읍내 음식점 세분화
    "내포신도시 맛집", "내포신도시 식당", "내포신도시 한식", "내포신도시 고기", "내포신도시 국밥",
    "내포신도시 곱창", "내포신도시 족발", "내포신도시 보쌈", "내포신도시 감자탕", "내포신도시 순대",
    "내포신도시 칼국수", "내포신도시 중식", "내포신도시 마라탕", "내포신도시 일식", "내포신도시 돈까스",
    "내포신도시 초밥", "내포신도시 라멘", "내포신도시 우동", "내포신도시 양식", "내포신도시 파스타",
    "내포신도시 피자", "내포신도시 버거", "내포신도시 뷔페", "내포신도시 쌀국수", "내포신도시 떡볶이",
    "내포신도시 분식", "내포신도시 김밥", "내포신도시 치킨", "내포신도시 닭갈비", "내포신도시 해물",
    "내포신도시 회", "내포신도시 한정식", "내포신도시 백반", "내포신도시 정육식당", "내포신도시 샐러드",
    "내포신도시 카페", "내포신도시 디저트", "내포신도시 베이커리", "내포신도시 빵", "내포신도시 브런치",
    "내포신도시 스터디카페", "내포신도시 술집", "내포신도시 호프", "내포신도시 이자카야", "내포신도시 포차",
    "홍성읍 맛집", "홍성읍 식당", "홍성읍 국밥", "홍성읍 고기", "홍성읍 카페", "홍성읍 술집",
    "예산읍 맛집", "예산읍 식당", "예산읍 국밥", "예산읍 고기", "예산읍 카페", "예산읍 술집",
    "삽교읍 맛집", "삽교읍 식당", "삽교읍 카페", "홍북읍 맛집", "홍북읍 식당", "홍북읍 카페",
    "내포 마트", "내포 편의점", "내포 생활용품", "내포 세탁소", "내포 미용실", "내포 은행",
    "내포 노래방", "내포 PC방", "내포 독서실", "내포 헬스장", "내포 수영장", "내포 영화관",
]


def norm(s):
    return re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()


def main():
    args = sys.argv[1:]
    min_review = 20
    pages = 3
    if "--min-review" in args:
        min_review = int(args[args.index("--min-review") + 1])
    if "--pages" in args:
        pages = int(args[args.index("--pages") + 1])

    jobs = [(q, pg) for q in dict.fromkeys(QUERIES) for pg in range(1, pages + 1)]
    pool = {}

    def run(qp):
        q, pg = qp
        return q, pg, NC.search(q, pg)

    with ThreadPoolExecutor(max_workers=6) as ex:
        for q, pg, d in ex.map(run, jobs):
            if "__error__" in d:
                continue
            for p in d.get("place") or []:
                addr = p.get("new_address") or p.get("address") or ""
                if not NC.in_scope(addr, p.get("name")):
                    continue
                cid = str(p.get("confirmid") or "")
                if not cid or cid in pool:
                    continue
                cat = NC.cat_of(p)
                if not cat:
                    continue
                pool[cid] = {
                    "kakaoId": cid, "name": (p.get("name") or "").strip(), "cat": cat,
                    "sub": (p.get("last_cate_name") or p.get("cate_name_depth2") or "").strip(),
                    "region": NC.region_of(addr), "addr": addr,
                    "phone": (p.get("tel") or "").strip(),
                    "lat": float(p["lat"]), "lng": float(p["lon"]),
                    "reviewCount": int(p.get("reviewCount") or 0),
                    "query": q,
                }
            time.sleep(0.03)
    print(f"검색 풀 {len(pool)}곳", flush=True)

    doc = json.load(open(os.path.join(BASE, "data", "places.json"), encoding="utf-8"))
    items = doc["items"]
    have_id = {p.get("kakaoId") for p in items if p.get("kakaoId")}
    have_name = {norm(p["name"]) for p in items}
    have_geo = [(p["lat"], p["lng"], norm(p["name"])) for p in items]

    cands = []
    for p in pool.values():
        if p["kakaoId"] in have_id or norm(p["name"]) in have_name:
            continue
        # 같은 자리(30m)에 사실상 같은 이름이 이미 있으면 제외
        dup = False
        for la, ln, nn in have_geo:
            if abs(la - p["lat"]) < 0.0003 and abs(ln - p["lng"]) < 0.0003:
                if nn[:4] == norm(p["name"])[:4] and len(nn) >= 2:
                    dup = True
                    break
        if dup:
            continue
        cands.append(p)
    cands.sort(key=lambda x: -x["reviewCount"])
    keep = [c for c in cands if c["reviewCount"] >= min_review]
    out = {"updated": time.strftime("%Y-%m-%d"), "minReview": min_review,
           "pool": len(pool), "candidates": keep}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"기존에 없음 {len(cands)}곳 · 후기 {min_review}개 이상 {len(keep)}곳 -> {OUT}", flush=True)
    for c in keep[:80]:
        print(f"{c['reviewCount']:5d}  {c['cat']:6s} {c['name']}  [{c['sub']}] {c['addr']} {c['phone']}")


if __name__ == "__main__":
    main()
