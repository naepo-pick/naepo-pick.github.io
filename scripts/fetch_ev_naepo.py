#!/usr/bin/env python3
"""내포픽 전기차 충전소 데이터 수집 (카카오맵 장소 정보 = 환경부·한국환경공단 충전소 목록).

카카오맵 장소 검색이 쓰는 공개 웹 경로(search.map.kakao.com/mapsearch/map.daum)를 그대로 따라갑니다.
카카오맵은 한국환경공단(환경부) 전기자동차 충전소 정보를 장소로 등록해 두고, 장소마다
충전기 목록(충전기 타입·대수)을 함께 내려줍니다. 그래서 충전소명·주소·좌표·충전기 타입/
급속·완속 대수를 실제 값으로 받을 수 있습니다. 요금·실시간 빈자리·회원 전용 여부는 이 경로에
없으므로 지어내지 않고 표시하지 않습니다.

홍성군·예산군(내포신도시 생활권)의 읍·면별로 질의해 합치고, 같은 위치(도로명 주소+좌표)에
여러 건으로 등록된 충전기 묶음은 한 곳으로 합칩니다.

사용법:
    python3 scripts/fetch_ev_naepo.py            # data/ev.json 갱신
    python3 scripts/fetch_ev_naepo.py --build    # 캐시만으로 다시 만들기
"""
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_ev as E  # noqa: E402  (카카오맵 검색·타입 코드 공통 모듈)

BASE = E.BASE
OUT = os.path.join(BASE, "data", "ev.json")
KST = timezone(timedelta(hours=9))
CACHE = os.path.join(BASE, ".tmpserve", "ev-naepo-cache", datetime.now(KST).strftime("%Y-%m-%d"))

AREAS = [("홍성군", "hongseong"), ("예산군", "yesan")]
GU_KEY = dict(AREAS)
LAT = (36.45, 36.85)
LNG = (126.40, 126.95)

QUERIES = ["내포 전기차충전소"]
QUERIES += [f"{d} 전기차충전소" for d in [
    "홍성", "홍성읍", "홍북읍", "광천읍", "금마면", "홍동면", "장곡면", "은하면",
    "결성면", "서부면", "갈산면", "구항면",
    "예산", "예산읍", "삽교읍", "대술면", "신양면", "광시면", "대흥면", "응봉면",
    "덕산면", "봉산면", "고덕면", "신암면", "오가면",
]]


def log(m):
    print(m, flush=True)


def fetch(q, page):
    import urllib.parse
    from urllib.request import Request, urlopen
    url = ("https://search.map.kakao.com/mapsearch/map.daum?q=" + urllib.parse.quote(q) +
           f"&msFlag=A&sort=accuracy&page={page}")
    req = Request(url, headers={"User-Agent": E.UA, "Referer": "https://map.kakao.com/",
                                "Accept-Language": "ko-KR,ko;q=0.9"})
    try:
        with urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        log(f"  ! {q} p{page} {type(e).__name__}: {str(e)[:60]}")
        return None


def collect(build_only=False):
    os.makedirs(CACHE, exist_ok=True)
    for qi, q in enumerate(QUERIES):
        pages = 0
        for page in range(1, 11):
            path = os.path.join(CACHE, f"{qi:02d}-{page}.json")
            data = None
            if os.path.exists(path):
                try:
                    data = json.load(open(path, encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    data = None
            if data is None:
                if build_only:
                    break
                data = fetch(q, page)
                time.sleep(0.15)
                if data is None:
                    break
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
            places = data.get("place") or []
            if not places:
                break
            pages += 1
            if len(places) < 15:
                break
        log(f"· {q}: {pages}쪽")


def dong_of(addr):
    for t in addr.split():
        if t.endswith(("읍", "면", "동")):
            return t
    return ""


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
            addr = ((p.get("new_address") or "") + " " + (p.get("address") or "")).strip()
            if not any(g in addr for g in GU_KEY):
                continue
            if p.get("last_cate_name") != "전기차 충전소":
                continue
            seen[cid] = p
    log(f"· 내포 권역(홍성·예산) 충전소 {len(seen)}곳 (중복 id 제거)")

    groups = {}
    for cid, p in seen.items():
        lat, lng = p.get("lat"), p.get("lon")
        if not (isinstance(lat, (int, float)) and isinstance(lng, (int, float))):
            continue
        if not (LAT[0] <= lat <= LAT[1] and LNG[0] <= lng <= LNG[1]):
            continue
        addr = (p.get("new_address") or p.get("address") or "").strip()
        disp = p.get("new_address_disp") or p.get("address_disp") or ""
        gu = next((g for g, _ in AREAS if g in addr or (disp and g in disp)), "")
        if not gu:
            continue
        info = ((p.get("mobility_charger_info") or {}).get("charger_info")) or []
        tmap = {}
        fast = slow = other = 0
        for c in info:
            code = str(c.get("charger_type") or "").zfill(2)
            _label, speed = E.TYPES.get(code, ("기타", None))
            tmap[code] = tmap.get(code, 0) + 1
            if speed == "fast":
                fast += 1
            elif speed == "slow":
                slow += 1
            else:
                other += 1
        name = (p.get("name") or "").strip()
        if not name or (fast + slow + other) == 0:
            continue
        key = (addr, round(float(lat), 4), round(float(lng), 4))
        it = groups.get(key)
        if it:
            it["fast"] += fast
            it["slow"] += slow
            it["other"] += other
            it["n"] += fast + slow + other
            for code, n in tmap.items():
                it["types"][code] = it["types"].get(code, 0) + n
            if len(name) < len(it["name"]):
                it["name"] = name
            continue
        groups[key] = {
            "id": str(cid),
            "name": name,
            "addr": addr,
            "gu": gu,
            "guKey": GU_KEY[gu],
            "dong": dong_of(addr),
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "fast": fast,
            "slow": slow,
            "other": other,
            "n": fast + slow + other,
            "types": tmap,
        }

    items = list(groups.values())
    if len(items) < 100:
        raise RuntimeError(f"수집 결과가 너무 적습니다 ({len(items)}곳) — 카카오맵 질의 확인 필요")

    items.sort(key=lambda x: (x["guKey"], -x["fast"], -x["n"], x["name"]))
    by_gu = {g: sum(1 for x in items if x["gu"] == g) for g, _ in AREAS}
    type_count = {}
    chargers = {"fast": 0, "slow": 0, "other": 0}
    for x in items:
        for code, n in x["types"].items():
            type_count[code] = type_count.get(code, 0) + n
        chargers["fast"] += x["fast"]
        chargers["slow"] += x["slow"]
        chargers["other"] += x["other"]

    now = datetime.now(KST)
    data = {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now:%H:%M}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": ("카카오맵 전기차 충전소 장소 정보(환경부·한국환경공단 충전소 목록) — "
                   f"{now.month}월 {now.day}일 {now:%H:%M} 조회"),
        "sourceUrl": "https://map.kakao.com/?q=%EC%A0%84%EA%B8%B0%EC%B0%A8%EC%B6%A9%EC%A0%84%EC%86%8C",
        "region": "충남 홍성군·예산군(내포신도시)",
        "note": ("충전기 타입과 대수는 카카오맵에 등록된 환경공단 자료 기준입니다. "
                 "이용요금·실시간 빈자리·회원 전용 여부는 표시하지 않으며, 방문 전 카카오맵이나 "
                 "무공해차 통합누리집(ev.or.kr)에서 확인하는 게 좋습니다."),
        "gus": [{"key": key, "label": gu} for gu, key in AREAS],
        "types": [{"code": c, "label": E.TYPES.get(c, ("기타", None))[0],
                   "speed": E.TYPES.get(c, ("기타", None))[1]} for c in sorted(type_count)],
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


def main():
    build_only = "--build" in sys.argv
    collect(build_only)
    data = build()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    c = data["counts"]
    log(f"· 저장 {OUT} · {c['total']}곳(홍성 {c['byGu']['홍성군']}·예산 {c['byGu']['예산군']}) · "
        f"충전기 {c['chargers']}기(급속 {c['fast']}·완속 {c['slow']}·기타 {c['other']})")


if __name__ == "__main__":
    main()
