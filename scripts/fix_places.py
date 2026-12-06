#!/usr/bin/env python3
"""build_places.py 결과에 수동 보정을 적용하고 outing.json 을 만든다."""
import json, os, re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NAME_FIX = {
    "Chungbuk National University Hospital": "충북대학교병원",
    "Cheongju Medical Center": "청주의료원",
    "Hana General Hopsital": "하나병원",
    "Cheongju Hanguk Hospital": "청주한국병원",
    "Neogul Restaurant": None,  # 영문 상호만 있어 제외
}
ADDR_FIX = {
    "하나병원": "충북 청주시 흥덕구 2순환로 1262",
    "서울탑플란트치과 청주점": "충북 청주시 흥덕구 강서로 122 3층",
    "충북대학교병원": "충북 청주시 서원구 1순환로 776",
}

PROVINCE_MAP = {
    "seosan": "chungnam", "chungnam": "chungnam", "chungcheong": "chungbuk",
    "gyeonggi": "gyeonggi", "seoul": "seoul", "gangwon": "gangwon",
    "jeolla": "jeolla", "gyeongsang": "gyeongsang", "jeju": "jeju",
}


def clean_addr(a):
    a = re.sub(r"\s+\d{4}$", "", a)          # 끝에 붙은 연도 제거
    a = re.sub(r"\s*(복사하기|지번|로드뷰)$", "", a)
    return a.strip()


def main():
    p = os.path.join(BASE, "data", "places.json")
    d = json.load(open(p, encoding="utf-8"))
    items, out = d["items"], []
    for it in items:
        fix = NAME_FIX.get(it["name"], it["name"])
        if fix is None:
            continue
        it["name"] = fix
        it["addr"] = clean_addr(ADDR_FIX.get(it["name"], it["addr"]))
        if it["cat"] in ("medical", "pharmacy") and not it.get("phone"):
            it["phone"] = it.get("phone") or ""
        out.append(it)

    # 25시 해장국(24시간) — 서원구 분평동, 다음 지도 확인 주소
    manual = {
        "id": "25si-haejangguk", "name": "25시 해장국", "cat": "food",
        "sub": "분평동 · 해장국", "region": "seowon",
        "addr": "충북 청주시 서원구 1순환로1107번길 40", "phone": "043-285-2585",
        "lat": 36.608098, "lng": 127.489964,
        "map": "https://map.kakao.com/?q=25%EC%8B%9C%20%ED%95%B4%EC%9E%A5%EA%B5%AD%20%EC%B2%AD%EC%A3%BC",
        "hours": {d: ["06:00", "00:00"] for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")},
        "always": False, "hoursNote": "매일 06:00~24:00 (다음 날 자정까지)",
        "tags": ["해장국", "분평동", "심야"],
        "desc": "아침 6시부터 자정까지 여는 해장국집. 분평동 1순환로변.",
        "emergency": False, "free": False, "pick": True,
    }
    out = [i for i in out if i.get("id") != "25si-haejangguk"]
    out.append(dict(manual))
    keys = {i["name"] for i in out}
    if "25시 해장국" not in keys:
        out.append({
            "id": "25si-haejangguk", "name": "25시 해장국", "cat": "food",
            "sub": "분평동 · 해장국", "region": "seowon",
            "addr": "충북 청주시 서원구 1순환로1107번길 40", "phone": "043-285-2585",
            "lat": 36.608098, "lng": 127.489964,
            "map": "https://map.kakao.com/?q=25시%20해장국%20청주",
            "hours": {d: ["06:00", "00:00"] for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")},
            "always": False, "hoursNote": "매일 06:00~24:00 (다음 날 자정까지)",
            "tags": ["해장국", "분평동", "심야"], "desc": "아침 6시부터 자정까지 여는 해장국집. 분평동 1순환로변.",
            "emergency": False, "free": False, "pick": True,
        })
    json.dump({"updated": "2026-12-02", "items": out}, open(p, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("places", len(out))

    # ── outing.json ──
    old = json.load(open(os.path.join(BASE, "data", "places-outing.json"), encoding="utf-8"))["items"]
    outing = []
    for o in old:
        prov = PROVINCE_MAP.get(o.get("province"), "etc")
        item = {
            "id": o["id"], "name": o["name"], "cat": "outing", "province": prov,
            "region": "cheongju" if prov == "cheongju" else prov,
            "sub": o.get("sub", ""), "addr": o.get("addr", ""), "phone": o.get("phone") or "",
            "lat": o.get("lat"), "lng": o.get("lng"), "map": o.get("map") or "",
            "hours": o.get("hours"), "always": bool(o.get("always")),
            "hoursNote": o.get("hoursNote") or "", "tags": (o.get("tags") or [])[:6],
            "desc": o.get("desc") or "", "free": bool(o.get("free")),
            "pick": bool(o.get("pick")), "area": o.get("area") or "",
        }
        outing.append(item)

    # 청주 명소(places.json 에서 옮겨 온다)
    cj = [i for i in out if i["cat"] == "outing"]
    for c in cj:
        c["province"] = "cheongju"
        c["area"] = "청주"
        if not c.get("desc"):
            c["desc"] = c.get("sub", "")
    out = [i for i in out if i["cat"] != "outing"]
    outing = cj + outing
    json.dump({"updated": "2026-12-02", "items": outing},
              open(os.path.join(BASE, "data", "outing.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump({"updated": "2026-12-02", "items": out}, open(p, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    from collections import Counter
    print("places(local)", len(out), Counter(i["cat"] for i in out))
    print("outing", len(outing), Counter(i["province"] for i in outing))


if __name__ == "__main__":
    main()
