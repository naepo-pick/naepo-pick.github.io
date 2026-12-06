#!/usr/bin/env python3
"""청주 후보 선별 → data/cj-select.json

data/raw-cj/*.json 에서 업종·동네별로 필요한 만큼만 골라 낸다.
"""
import glob, json, os, re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw-cj")

# (파일 슬러그, cat, 최대 개수)
FOOD_PLAN = [
    ("청주_성안길_맛집", "food", 3), ("청주_성안길_술집", "bar", 2), ("청주_성안길_카페", "cafe", 2),
    ("청주_율량동_맛집", "food", 2), ("청주_율량동_국밥", "food", 1), ("청주_율량동_술집", "bar", 2),
    ("청주_복대동_맛집", "food", 2), ("청주_지웰시티_맛집", "food", 2), ("청주_하복대_맛집", "food", 2),
    ("청주_복대동_술집", "bar", 2),
    ("청주_산남동_맛집", "food", 2), ("청주_산남동_카페", "cafe", 2), ("청주_산남동_술집", "bar", 1),
    ("청주_가경동_맛집", "food", 2), ("청주_가경터미널_맛집", "food", 2), ("청주_가경동_술집", "bar", 1),
    ("청주_충북대_중문_맛집", "food", 2), ("청주_충북대_술집", "bar", 2), ("청주_충북대_카페", "cafe", 2),
    ("청주_용암동_맛집", "food", 2), ("청주_용암동_카페", "cafe", 2),
    ("청주_봉명동_맛집", "food", 2), ("청주_봉명동_술집", "bar", 2),
    ("청주_사창동_맛집", "food", 2), ("청주_사창동_술집", "bar", 2),
    ("청주_수동_맛집", "food", 2), ("청주_우암동_맛집", "food", 1),
    ("청주_24시_해장국", "food", 2), ("청주_국밥", "food", 2), ("청주_콩나물국밥", "food", 1),
    ("청주_심야_술집", "bar", 2), ("청주_실내포차", "bar", 2), ("청주_이자카야", "bar", 2), ("청주_호프", "bar", 1),
    ("청주_대형_카페", "cafe", 3), ("청주_브런치_카페", "cafe", 2), ("청주_베이커리", "cafe", 2),
    ("청주_고기집", "food", 2), ("청주_삼겹살", "food", 1), ("청주_족발", "food", 1), ("청주_곱창", "food", 1),
    ("청주_닭발", "food", 1), ("청주_횟집", "food", 1), ("청주_냉면", "food", 1), ("청주_쌀국수", "food", 1),
    ("청주_파스타", "food", 1), ("청주_초밥", "food", 1), ("청주_치킨", "food", 1), ("청주_분식", "food", 1),
    ("청주_한정식", "food", 1),
]

MED_PLAN = [
    ("충북대학교병원", "medical", 1), ("청주의료원", "medical", 1), ("청주성모병원", "medical", 1),
    ("효성병원_청주", "medical", 1), ("하나병원_청주", "medical", 1), ("한국병원_청주", "medical", 1),
    ("청주_소아청소년과", "medical", 5), ("청주_이비인후과", "medical", 4), ("청주_치과의원", "medical", 3),
    ("청주_피부과", "medical", 3), ("청주_응급실", "medical", 1),
    ("청주_24시_약국", "pharmacy", 2), ("청주_심야약국", "pharmacy", 4),
]

MART_PLAN = [
    ("이마트_청주점", "mart", 1), ("홈플러스_청주점", "mart", 1), ("홈플러스_동청주점", "mart", 1),
    ("홈플러스_성안점", "mart", 1), ("롯데마트_청주점", "mart", 1), ("롯데마트_서청주점", "mart", 1),
    ("현대백화점_충청점", "mart", 1), ("농협_하나로마트_청주", "mart", 2),
    ("육거리종합시장", "mart", 1), ("가경터미널시장", "mart", 1),
]

LIFE_PLAN = [
    ("청주시청", "life", 1), ("상당구청", "life", 1), ("서원구청", "life", 1), ("흥덕구청", "life", 1),
    ("청원구청", "life", 1), ("청주시립도서관", "life", 1), ("오송역", "life", 1),
    ("청주고속버스터미널", "life", 1),
]

OUTING_PLAN = [
    ("청주동물원", 1), ("청남대", 1), ("국립청주박물관", 1), ("상당산성", 1), ("문암생태공원", 1),
    ("초정행궁", 1), ("명암유원지", 1), ("청주랜드", 1), ("청주고인쇄박물관", 1), ("수암골", 1),
    ("청주시립미술관", 1), ("옥화자연휴양림", 1),
]

BAD = re.compile(r"주차장|장례식장|응급실$|건강검진센터|약국.*약국|ATM|은행")


def load(slug):
    p = os.path.join(RAW, slug + ".json")
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding="utf-8"))
    return [x for x in (d.get("data", {}).get("places") or []) if x.get("source") == "Google Maps"]


def usable(p, need_phone=True):
    if not p.get("address") or "Cheongju" not in p["address"]:
        return False
    if p.get("business_status") not in (None, "OPERATIONAL"):
        return False
    if need_phone and not p.get("phone"):
        return False
    return True


def main():
    chosen, seen = [], set()

    def add(p, cat, need_phone=True):
        if p["name"] in seen or not usable(p, need_phone):
            return False
        seen.add(p["name"])
        chosen.append({"name": p["name"], "cat": cat, "google": p})
        return True

    for slug, cat, n in FOOD_PLAN:
        got = 0
        for p in sorted(load(slug), key=lambda x: -(x.get("rating_count") or 0)):
            if got >= n:
                break
            if p.get("hours") and add(p, cat):
                got += 1

    for slug, cat, n in MED_PLAN:
        got = 0
        for p in sorted(load(slug), key=lambda x: -(x.get("rating_count") or 0)):
            if got >= n:
                break
            if BAD.search(p["name"]):
                continue
            if add(p, cat, need_phone=False):
                got += 1

    for slug, cat, n in MART_PLAN + LIFE_PLAN:
        got = 0
        for p in load(slug):
            if got >= n:
                break
            if add(p, cat, need_phone=False):
                got += 1

    out = []
    for q, n in OUTING_PLAN:
        for p in load(q):
            if p["name"] in seen:
                continue
            seen.add(p["name"])
            out.append({"name": p["name"], "cat": "outing", "google": p})
            break

    sel = chosen + out
    from collections import Counter
    print(Counter(x["cat"] for x in sel), len(sel))
    json.dump(sel, open(os.path.join(BASE, "data", "cj-select.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for x in sel:
        print(x["cat"], "|", x["name"], "|", x["google"].get("address"), "|", x["google"].get("phone"),
              "|", len(x["google"].get("hours") or []))


if __name__ == "__main__":
    main()
