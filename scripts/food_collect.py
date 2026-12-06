#!/usr/bin/env python3
"""청주 식당·맛집·술집·야식 후보 수집 (카카오맵 검색).

시 전체 업종·음식 키워드와 구·동·읍면 × (맛집/식당/술집/야식) 질의를 돌며
search.map.kakao.com 결과를 모아 data/food/candidates.json 에
confirmid 기준 중복 없이 저장한다.

검색 결과는 페이지당 15건이고 깊은 페이지는 잘리므로 지역을 잘게 쪼개 질의한다.
진행 상황은 data/food/queries.json 에 남겨 중단 후 이어서 돌릴 수 있다.

사용: python3 scripts/food_collect.py [--time-budget 초] [--restart]
"""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "food")
os.makedirs(OUT, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
API = "https://search.map.kakao.com/mapsearch/map.daum"
MAX_PAGE = 45

GU = ["상당구", "서원구", "흥덕구", "청원구"]
DONG = [
    # 상당구
    "중앙동", "성안동", "탑대성동", "영운동", "금천동", "용담동", "명암동", "산성동",
    "용암동", "용정동", "방서동", "평촌동", "지북동", "월오동", "운동동", "수동", "우암동",
    "남일면", "낭성면", "미원면", "가덕면", "문의면",
    # 서원구
    "사직동", "사창동", "모충동", "수곡동", "산남동", "분평동", "성화동", "개신동", "죽림동",
    "남이면", "현도면",
    # 흥덕구
    "복대동", "가경동", "봉명동", "송정동", "강서동", "운천동", "신봉동", "비하동", "석곡동",
    "오송읍", "강내면", "옥산면",
    # 청원구
    "내덕동", "율량동", "사천동", "오근장동", "주성동", "내수읍", "오창읍", "북이면",
]

# 시 전체 업종·음식 키워드
CITY_KW = [
    "맛집", "식당", "음식점", "한식", "한정식", "백반", "국밥", "순대국", "해장국", "감자탕",
    "찌개", "전골", "삼겹살", "고기", "구이", "갈비", "곱창", "막창", "닭갈비", "찜닭",
    "닭발", "족발", "보쌈", "칼국수", "국수", "냉면", "쌀국수", "중식", "중국집", "짬뽕",
    "마라탕", "양꼬치", "일식", "초밥", "라멘", "돈까스", "덮밥", "양식", "파스타", "스테이크",
    "피자", "햄버거", "분식", "김밥", "떡볶이", "치킨", "뷔페", "도시락", "아시안", "커리",
    "베트남", "태국", "멕시코", "샤브샤브", "오리", "장어", "회", "조개구이", "두부", "비빔밥",
    "죽", "브런치", "술집", "호프", "이자카야", "포차", "와인바", "칵테일", "요리주점",
    "야식", "막걸리", "실내포차", "하이볼", "주점", "24시", "심야",
]

DONG_KW = ["맛집", "식당", "술집", "야식"]


def build_queries():
    qs = []
    qs += [f"청주 {k}" for k in CITY_KW]
    for r in GU:
        qs += [f"청주 {r} {k}" for k in ("맛집", "식당", "술집")]
    for d in DONG:
        qs += [f"청주 {d} {k}" for k in DONG_KW]
    seen, out = set(), []
    for q in qs:
        if q not in seen:
            seen.add(q)
            out.append(q)
    return out


def fetch(term, page):
    url = API + "?" + urllib.parse.urlencode({"q": term, "msFlag": "A", "sort": "0", "page": page})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://map.kakao.com/"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:
            time.sleep(1.0 * (i + 1))
    return None


def job(term):
    rows, pages, total = [], 0, 0
    for pg in range(1, MAX_PAGE + 1):
        d = fetch(term, pg)
        if not d:
            break
        if pg == 1:
            total = d.get("place_totalcount") or 0
        batch = d.get("place") or []
        if not batch:
            break
        pages += 1
        for c in batch:
            c["_query"] = term
            rows.append(c)
        if total and pages * 15 >= total:
            break
        time.sleep(0.05)
    return term, rows, pages, total


def main():
    budget = 240.0
    if "--time-budget" in sys.argv:
        budget = float(sys.argv[sys.argv.index("--time-budget") + 1])
    cpath = os.path.join(OUT, "candidates.json")
    ppath = os.path.join(OUT, "queries.json")

    cands = {}
    if os.path.exists(cpath) and "--restart" not in sys.argv:
        for c in json.load(open(cpath, encoding="utf-8")):
            cands[str(c["confirmid"])] = c
    done = {}
    if os.path.exists(ppath) and "--restart" not in sys.argv:
        done = json.load(open(ppath, encoding="utf-8"))
    if "--restart" in sys.argv:
        done, cands = {}, {}

    queries = build_queries()
    todo = [q for q in queries if q not in done]
    print(f"질의 전체 {len(queries)} · 남음 {len(todo)} · 후보 {len(cands)}", flush=True)
    t0 = time.time()

    CHUNK = 12
    for i in range(0, len(todo), CHUNK):
        chunk = todo[i:i + CHUNK]
        with ThreadPoolExecutor(max_workers=6) as ex:
            results = list(ex.map(job, chunk))
        for term, rows, pages, total in results:
            add = 0
            for c in rows:
                addr = (c.get("new_address") or c.get("address") or "")
                if "청주" not in addr:
                    continue
                cid = str(c.get("confirmid") or "")
                if not cid:
                    continue
                if cid in cands:
                    if term not in cands[cid].get("_queries", []):
                        cands[cid].setdefault("_queries", []).append(term)
                    continue
                c.pop("_query", None)
                c["_queries"] = [term]
                cands[cid] = c
                add += 1
            done[term] = {"pages": pages, "total": total, "add": add}
        print(f"  {i + len(chunk)}/{len(todo)} 질의 · 후보 {len(cands)} · {time.time() - t0:.0f}s", flush=True)
        if time.time() - t0 > budget:
            break

    json.dump(list(cands.values()), open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(done, open(ppath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    left = len([q for q in queries if q not in done])
    print(f"저장 후보 {len(cands)} · 완료 질의 {len(done)}/{len(queries)} · 남음 {left} · {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
