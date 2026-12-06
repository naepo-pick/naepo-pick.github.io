#!/usr/bin/env python3
"""청주 아이스크림·젤라또·빙수 후보 수집 (카카오맵 검색).

질의어(지역 × 키워드, 브랜드)를 돌며 search.map.kakao.com 결과를 모아
data/icecream/candidates.json 에 중복 없이 저장한다.

사용: python3 scripts/icecream_collect.py
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "icecream")
os.makedirs(OUT, exist_ok=True)
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
API = "https://search.map.kakao.com/mapsearch/map.daum"

REGIONS = [
    "청주", "청주 상당구", "청주 서원구", "청주 흥덕구", "청주 청원구",
    "청주 성안길", "청주 사직동", "청주 금천동", "청주 용암동", "청주 용담동",
    "청주 우암동", "청주 문화동", "청주 수동", "청주 모충동", "청주 사창동",
    "청주 수곡동", "청주 분평동", "청주 산남동", "청주 개신동", "청주 죽림동",
    "청주 복대동", "청주 가경동", "청주 봉명동", "청주 비하동", "청주 강서동",
    "청주 송정동", "청주 운천동", "청주 내덕동", "청주 율량동", "청주 주성동",
    "청주 오근장동", "청주 내수읍", "청주 오창읍", "청주 오송읍", "청주 옥산면",
    "청주 강내면", "청주 문의면", "청주 남일면", "청주 남이면", "청주 미원면",
    "청주 낭성면", "청주 가덕면", "청주 현도면", "청주 북이면",
    "청주 테크노폴리스", "청주 지웰시티", "청주 충북대", "청주 청주대",
    "청주 오창과학단지", "청주 오송생명과학단지", "청주 터미널", "청주 육거리",
]

KEYWORDS = ["아이스크림", "젤라또", "빙수"]

BRANDS = [
    "배스킨라빈스 청주", "하겐다즈 청주", "나뚜루 청주", "라벨리 청주",
    "콜드스톤 청주", "벤앤제리스 청주", "요아정 청주", "31아이스크림 청주",
    "무인아이스크림 청주", "아이스크림할인점 청주", "수제아이스크림 청주",
    "젤라또 청주", "눈꽃빙수 청주", "팥빙수 청주", "셔벗 청주", "소르베 청주",
    "달콤 아이스크림 청주", "아이스크림카페 청주",
]


def fetch(q, page):
    url = API + "?" + urllib.parse.urlencode({"q": q, "msFlag": "A", "sort": "0", "page": page})
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://map.kakao.com/"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            if i == 2:
                print(f"  ! 실패 {q} p{page}: {e}", file=sys.stderr)
                return None
            time.sleep(1.2 * (i + 1))
    return None


def job(args):
    q, pages = args
    out = []
    for pg in range(1, pages + 1):
        d = fetch(q, pg)
        if not d:
            break
        rows = d.get("place") or []
        if not rows:
            break
        for c in rows:
            c["_query"] = q
            out.append(c)
        time.sleep(0.25)
    return q, out


def main():
    queries = [(r + " " + k, 2) for r in REGIONS for k in KEYWORDS] + [(b, 2) for b in BRANDS]
    path = os.path.join(OUT, "candidates.json")
    seen = {}
    if os.path.exists(path):
        for c in json.load(open(path, encoding="utf-8")):
            seen[str(c.get("confirmid"))] = c
        print("기존", len(seen))

    with ThreadPoolExecutor(max_workers=6) as ex:
        for q, rows in ex.map(job, queries):
            add = 0
            for c in rows:
                cid = str(c.get("confirmid") or "")
                if not cid:
                    continue
                if cid in seen:
                    continue
                seen[cid] = c
                add += 1
            print(f"{q:<30} +{add:<3} / {len(rows):<3} · 누적 {len(seen)}")

    json.dump(list(seen.values()), open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장", path, len(seen))


if __name__ == "__main__":
    main()
