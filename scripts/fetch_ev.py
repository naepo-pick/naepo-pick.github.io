#!/usr/bin/env python3
"""청주시 전기차 충전소 데이터 수집 (무료·인증키 없이).

카카오맵 장소 검색이 쓰는 공개 웹 경로(search.map.kakao.com/mapsearch/map.daum)를 그대로 따라갑니다.
카카오맵은 한국환경공단(환경부) 전기자동차 충전소 정보를 장소로 등록해 두고, 장소마다
충전기 목록(충전기ID·충전기타입)을 함께 내려줍니다. 그래서 충전소명·주소·좌표·충전기 타입/
급속·완속 개수를 실제 값으로 받을 수 있습니다. 요금·실시간 빈자리·회원 전용 여부는 이 경로에
없으므로 지어내지 않고 표시하지 않습니다.

검색 결과는 한 질의당 500곳까지만 나오므로, 구별·읍면동별로 나눠 질의해 합칩니다.

사용법:
    python3 scripts/fetch_ev.py            # data/ev.json 갱신
    python3 scripts/fetch_ev.py --build    # 캐시만으로 다시 만들기
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "ev.json")
KST = timezone(timedelta(hours=9))
# 캐시는 날짜별로 따로 둔다 — 다음 날 다시 돌리면 그날 자료를 새로 받는다.
CACHE = os.path.join(BASE, ".tmpserve", "ev-cache", datetime.now(KST).strftime("%Y-%m-%d"))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

GU_ORDER = ["상당구", "서원구", "흥덕구", "청원구"]
GU_KEY = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}
# 주소에 구가 빠진 충전기를 좌표로 가까운 구에 넣을 때 쓰는 구청 좌표
GU_CENTER = {"상당구": (36.6340, 127.4890), "서원구": (36.6070, 127.4410),
             "흥덕구": (36.6300, 127.4200), "청원구": (36.6850, 127.5000)}

# 환경공단 충전기 타입 코드
TYPES = {
    "01": ("DC차데모", "fast"),
    "02": ("AC완속", "slow"),
    "03": ("DC차데모+AC3상", "fast"),
    "04": ("DC콤보", "fast"),
    "05": ("DC차데모+DC콤보", "fast"),
    "06": ("DC차데모+AC3상+DC콤보", "fast"),
    "07": ("AC3상", "fast"),
    "08": ("DC콤보(완속)", "slow"),
    "09": ("NACS", "fast"),
    "10": ("DC콤보+NACS", "fast"),
    "11": ("NACS(테슬라)", "fast"),
    "12": ("기타(12)", None),
    "18": ("기타(18)", None),
}

QUERIES = ["청주 전기차충전소"]
for g in GU_ORDER:
    QUERIES.append(f"청주시 {g} 전기차충전소")
# 한 질의당 500곳까지만 나오므로, 설치 장소·운영기관을 바꿔 가며 빠진 충전소를 더 받는다.
# (앞의 10개 순서는 캐시 파일 번호와 맞물려 있으니 바꾸지 말 것)
for d in ["오송읍", "옥산면", "강내면", "복대동", "가경동"]:
    QUERIES.append(f"청주 {d} 전기차충전소")
for extra in ["아파트 전기차충전소", "공영주차장 전기차충전소", "주차장 전기차충전소",
              "행정복지센터 전기차충전소", "관공서 전기차충전소", "테슬라 전기차충전소",
              "E-pit 전기차충전소", "환경부 전기차충전소", "에버온 전기차충전소",
              "차지비 전기차충전소", "한국전력 전기차충전소", "SK일렉링크 전기차충전소",
              "이지차저 전기차충전소", "브라이트 전기차충전소", "휴게소 전기차충전소",
              "주유소 전기차충전소", "충전소", "빌라 전기차충전소", "오피스텔 전기차충전소",
              "상가 전기차충전소", "공원 전기차충전소", "관리사무소 전기차충전소",
              "주민센터 전기차충전소", "도서관 전기차충전소", "학교 전기차충전소",
              "병원 전기차충전소", "마트 전기차충전소", "산업단지 전기차충전소",
              "충북 청주 전기차충전소", "청주시 전기차충전소"]:
    QUERIES.append("청주 " + extra)


def log(msg):
    print(msg, flush=True)


def fetch(q, page):
    import urllib.parse
    from urllib.request import Request, urlopen
    url = ("https://search.map.kakao.com/mapsearch/map.daum?q=" + urllib.parse.quote(q) +
           f"&msFlag=A&sort=accuracy&page={page}")
    req = Request(url, headers={"User-Agent": UA, "Referer": "https://map.kakao.com/",
                                "Accept-Language": "ko-KR,ko;q=0.9"})
    try:
        with urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        log(f"  ! {q} p{page} {type(e).__name__}: {str(e)[:60]}")
        return None


def collect_one(args):
    qi, q = args
    pages = 0
    for page in range(1, 35):
        path = os.path.join(CACHE, f"{qi:02d}-{page}.json")
        if os.path.exists(path):
            try:
                data = json.load(open(path, encoding="utf-8"))
            except Exception:  # noqa: BLE001
                data = None
        else:
            data = None
        if data is None:
            data = fetch(q, page)
            time.sleep(0.1)
            if data is None:
                break
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        places = data.get("place") or []
        if not places:
            break
        pages += 1
    return q, pages


def collect():
    os.makedirs(CACHE, exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as ex:
        for q, pages in ex.map(collect_one, list(enumerate(QUERIES))):
            log(f"· {q}: {pages}쪽")


def gu_of_addr(addr):
    for g in GU_ORDER:
        if g in addr:
            return g
    return ""


def dong_of(addr, disp):
    if disp:
        parts = disp.split("|")
        if len(parts) > 2:
            d = parts[2].strip()
            if d and (d.endswith("동") or d.endswith("읍") or d.endswith("면") or d.endswith("가")):
                return d
    m = re.search(r"청주시\s+(?:[가-힣]+구\s+)?([가-힣0-9]+(?:동|읍|면))", addr)
    return m.group(1) if m else ""


def nearest_gu(lat, lng):
    best, bd = "", 1e9
    for g, (glat, glng) in GU_CENTER.items():
        d = (lat - glat) ** 2 + (lng - glng) ** 2
        if d < bd:
            best, bd = g, d
    return best


def build():
    seen = {}
    for name in sorted(os.listdir(CACHE)) if os.path.exists(CACHE) else []:
        if not name.endswith(".json"):
            continue
        try:
            data = json.load(open(os.path.join(CACHE, name), encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        for p in data.get("place") or []:
            cid = p.get("confirmid")
            if not cid or cid in seen:
                continue
            addr = (p.get("address") or "").strip()
            if "청주시" not in addr:
                continue
            seen[cid] = p
    log(f"· 청주시 충전소 {len(seen)}곳 (중복 제거)")

    items = []
    by_gu = {g: 0 for g in GU_ORDER}
    chargers = {"fast": 0, "slow": 0, "other": 0}
    type_count = {}
    for cid, p in seen.items():
        lat, lng = p.get("lat"), p.get("lon")
        if not (isinstance(lat, (int, float)) and isinstance(lng, (int, float))):
            continue
        if not (36.0 <= lat <= 37.1 and 127.1 <= lng <= 127.9):
            continue
        addr = p.get("address") or ""
        g = gu_of_addr(addr)
        if not g:
            g = gu_of_addr(p.get("new_address") or "")
        if not g:
            g = nearest_gu(lat, lng)
        info = ((p.get("mobility_charger_info") or {}).get("charger_info")) or []
        tmap = {}
        fast = slow = other = 0
        for c in info:
            code = str(c.get("charger_type") or "").zfill(2)
            label, speed = TYPES.get(code, ("기타", None))
            tmap[code] = tmap.get(code, 0) + 1
            type_count[code] = type_count.get(code, 0) + 1
            if speed == "fast":
                fast += 1
            elif speed == "slow":
                slow += 1
            else:
                other += 1
        name = (p.get("name") or "").strip()
        if not name or (fast + slow + other) == 0:
            continue
        items.append({
            "id": str(cid),
            "name": name,
            "addr": addr,
            "gu": g,
            "guKey": GU_KEY[g],
            "dong": dong_of(addr, p.get("address_disp") or ""),
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "fast": fast,
            "slow": slow,
            "other": other,
            "n": fast + slow + other,
            "types": tmap,
        })
        by_gu[g] += 1
        chargers["fast"] += fast
        chargers["slow"] += slow
        chargers["other"] += other

    # 같은 이름·주소로 카카오에 여러 건 등록된 충전소(충전기 묶음이 나뉜 경우)는 하나로 합친다.
    merged = {}
    for it in items:
        key = (it["name"], it["addr"])
        if key in merged:
            m = merged[key]
            m["fast"] += it["fast"]
            m["slow"] += it["slow"]
            m["other"] += it["other"]
            m["n"] += it["n"]
            for code, n in it["types"].items():
                m["types"][code] = m["types"].get(code, 0) + n
            continue
        merged[key] = it
    items = list(merged.values())
    # 합친 결과로 구별·충전기 합계를 다시 센다
    by_gu = {g: 0 for g in GU_ORDER}
    chargers = {"fast": 0, "slow": 0, "other": 0}
    for it in items:
        by_gu[it["gu"]] += 1
        chargers["fast"] += it["fast"]
        chargers["slow"] += it["slow"]
        chargers["other"] += it["other"]

    items.sort(key=lambda x: (x["guKey"], -x["fast"], -x["n"], x["name"]))
    if len(items) < 200:
        raise RuntimeError(f"수집 결과가 너무 적습니다 ({len(items)}곳)")

    now = datetime.now(KST)
    data = {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now:%H:%M}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": ("카카오맵 전기차 충전소 장소 정보(환경부·한국환경공단 충전소 목록) — "
                   f"{now.month}월 {now.day}일 {now:%H:%M} 조회"),
        "sourceUrl": "https://map.kakao.com/?q=%EC%A0%84%EA%B8%B0%EC%B0%A8%EC%B6%A9%EC%A0%84%EC%86%8C",
        "region": "충북 청주시",
        "note": ("충전기 타입과 대수는 카카오맵에 등록된 환경공단 자료 기준입니다. "
                 "이용요금·실시간 빈자리·회원 전용 여부는 표시하지 않으며, 방문 전 카카오맵이나 "
                 "무공해차 통합누리집(ev.or.kr)에서 확인하는 게 좋습니다."),
        "gus": [{"key": GU_KEY[g], "label": g} for g in GU_ORDER],
        "types": [{"code": c, "label": TYPES.get(c, ("기타", None))[0],
                   "speed": TYPES.get(c, ("기타", None))[1]}
                  for c in sorted(type_count)],
        "counts": {
            "total": len(items),
            "fastStations": sum(1 for x in items if x["fast"]),
            "slowOnly": sum(1 for x in items if not x["fast"]),
            "chargers": chargers["fast"] + chargers["slow"] + chargers["other"],
            "fast": chargers["fast"],
            "slow": chargers["slow"],
            "other": chargers["other"],
            "byGu": by_gu,
        },
        "items": items,
    }
    return data


def main(argv):
    if "--build" not in argv:
        collect()
    data = build()
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    os.replace(tmp, OUT)
    c = data["counts"]
    log(f"· 저장 data/ev.json ({os.path.getsize(OUT):,} bytes)")
    log(f"· 충전소 {c['total']}곳 · 충전기 {c['chargers']}기 (급속 {c['fast']} / 완속 {c['slow']})")
    log(f"· 구별 {c['byGu']}")
    log(f"· 타입 {[t['code'] for t in data['types']]}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # noqa: BLE001
        log(f"ERROR {exc}")
        sys.exit(1)
