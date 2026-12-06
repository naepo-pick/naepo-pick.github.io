#!/usr/bin/env python3
"""청주 후보 수집: maps places 로 검색해 data/raw-cj/*.json 에 저장한다.

사용: python3 scripts/cj_collect.py foods|cats|nearby|outing [...]
"""
import json, os, re, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "raw-cj")
os.makedirs(OUT, exist_ok=True)

FOOD = [
    "청주 성안길 맛집", "청주 성안길 술집", "청주 성안길 카페",
    "청주 율량동 맛집", "청주 율량동 국밥", "청주 율량동 술집",
    "청주 복대동 맛집", "청주 지웰시티 맛집", "청주 하복대 맛집", "청주 복대동 술집",
    "청주 산남동 맛집", "청주 산남동 카페", "청주 산남동 술집",
    "청주 가경동 맛집", "청주 가경터미널 맛집", "청주 가경동 술집",
    "청주 충북대 중문 맛집", "청주 충북대 술집", "청주 충북대 카페",
    "청주 용암동 맛집", "청주 용암동 카페",
    "청주 봉명동 맛집", "청주 봉명동 술집",
    "청주 사창동 맛집", "청주 사창동 술집",
    "청주 수동 맛집", "청주 우암동 맛집",
    "청주 24시 해장국", "청주 국밥", "청주 콩나물국밥",
    "청주 심야 술집", "청주 실내포차", "청주 이자카야", "청주 호프",
    "청주 대형 카페", "청주 브런치 카페", "청주 베이커리",
    "청주 고기집", "청주 삼겹살", "청주 족발", "청주 곱창", "청주 닭발",
    "청주 횟집", "청주 냉면", "청주 쌀국수", "청주 파스타", "청주 초밥",
    "청주 치킨", "청주 분식", "청주 한정식",
]

NAMED = [
    "충북대학교병원", "청주의료원", "청주성모병원", "효성병원 청주", "하나병원 청주",
    "한국병원 청주", "청주 소아청소년과", "청주 이비인후과", "청주 치과의원",
    "청주 피부과", "청주 24시 약국", "청주 심야약국", "청주 응급실",
    "이마트 청주점", "홈플러스 청주점", "홈플러스 동청주점", "홈플러스 성안점",
    "롯데마트 청주점", "롯데마트 서청주점", "현대백화점 충청점",
    "농협 하나로마트 청주", "육거리종합시장", "가경터미널시장",
    "청주시청", "상당구청", "서원구청", "흥덕구청", "청원구청",
    "청주시립도서관", "오송역", "청주고속버스터미널",
]

OUTING = [
    "청주동물원", "청남대", "국립청주박물관", "상당산성", "문암생태공원",
    "초정행궁", "명암유원지", "청주랜드", "청주고인쇄박물관", "수암골",
    "청주시립미술관", "옥화자연휴양림", "무심천", "청주공예비엔날레",
]


def slug(q):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", q)


def run(q):
    path = os.path.join(OUT, slug(q) + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return "skip"
    r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                       capture_output=True, text=True, timeout=90)
    if not r.stdout.strip():
        print("fail", q, r.stderr[:200])
        return "fail"
    try:
        d = json.loads(r.stdout)
    except Exception as e:
        print("bad json", q, e)
        return "fail"
    if not d.get("ok"):
        print("notok", q, d.get("message"))
        return "fail"
    with open(path, "w", encoding="utf-8") as f:
        f.write(r.stdout)
    n = len(d["data"].get("places") or [])
    print("ok", n, q)
    return "ok"


def main():
    groups = {"foods": FOOD, "named": NAMED, "outing": OUTING}
    which = sys.argv[1:] or ["foods"]
    for w in which:
        qs = groups[w]
        print(f"== {w} {len(qs)} queries")
        for q in qs:
            run(q)
            time.sleep(0.4)


if __name__ == "__main__":
    main()
