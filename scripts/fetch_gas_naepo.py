#!/usr/bin/env python3
"""내포픽 주유소·충전소 유가 수집 (한국석유공사 오피넷 공시).

충남 홍성군(0513)·예산군(0514) 두 지역을 각각 조회해 data/gas.json 으로 합친다.
실제 신고가만 쓰고, 없는 유종은 비워 둔다.
"""
import json, os, sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_gas as G  # noqa: E402

BASE = G.BASE
OUT = os.path.join(BASE, "data", "gas.json")
KST = timezone(timedelta(hours=9))
AREAS = [("홍성군", "0513", "hongseong"), ("예산군", "0514", "yesan")]


def log(m):
    print(m, flush=True)


def build():
    now = datetime.now(KST)
    G.SIDO_NM, G.SIDO_CD = "충청남도", "05"
    sess = G.login()
    log("· 오피넷 세션 확인")
    items, by_id = [], {}
    for name, code, key in AREAS:
        G.SIGUNGU_NM, G.SIGUN_CD = name, code
        st = G.parse(G.search(sess, "os_btn", ""), "station")
        lp = G.parse(G.search(sess, "lpg_btn", "Y"), "lpg")
        log(f"· {name}: 주유소 {len(st)} · LPG {len(lp)}")
        for rec in st + lp:
            rid = rec["id"] or (rec["name"] + rec["addr"])
            if rid in by_id:
                prev = by_id[rid]
                prev["prices"].update(rec["prices"])
                prev["dates"].update(rec["dates"])
                prev["lpgStation"] = True
                continue
            label, bkey = G.BRANDS.get(rec["brand_raw"], (rec["brand_raw"] or "기타", "etc"))
            parts = rec["addr"].split()
            dong = ""
            for t in parts:
                if t.endswith(("읍", "면", "동")):
                    dong = t
                    break
            item = {
                "id": rid, "name": rec["name"], "brand": label, "brandKey": bkey,
                "gu": name, "guKey": key, "dong": dong, "addr": rec["addr"],
                "phone": rec["phone"], "self": rec["self"], "kind": rec["kind"],
                "lat": rec["lat"], "lng": rec["lng"], "prices": rec["prices"],
                "dates": rec["dates"], "lpgStation": False,
            }
            by_id[rid] = item
            items.append(item)
    if not items:
        raise RuntimeError("수집 결과 없음 — 오피넷 지역 코드 확인 필요")

    counts = {"total": len(items),
              "station": sum(1 for x in items if x["kind"] == "station"),
              "lpg": sum(1 for x in items if x["kind"] == "lpg"),
              "lpgPriced": sum(1 for x in items if "lpg" in x["prices"]),
              "byProduct": {}}
    lowest = {}
    for p in G.PRODUCTS:
        have = [x for x in items if p["key"] in x["prices"]]
        counts["byProduct"][p["key"]] = len(have)
        if have:
            top = sorted(have, key=lambda x: (x["prices"][p["key"]], x["name"]))[0]
            lowest[p["key"]] = {"id": top["id"], "name": top["name"], "brand": top["brand"],
                                "gu": top["gu"], "price": top["prices"][p["key"]],
                                "date": top["dates"].get(p["key"], "")}
    fresh = sorted({d for x in items for d in x["dates"].values()})
    return {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now:%H:%M}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": f"한국석유공사 오피넷(www.opinet.co.kr) 지역별 주유소·충전소 가격 — {now.month}월 {now.day}일 {now:%H:%M} 조회",
        "sourceUrl": "https://www.opinet.co.kr/searRgSelect.do",
        "region": "충남 홍성군·예산군",
        "note": ("가격은 각 주유소가 오피넷에 마지막으로 신고한 값입니다(카드에 신고일 표시). "
                 "고급휘발유·LPG를 팔지 않는 곳은 해당 가격이 없습니다."),
        "products": [{"key": p["key"], "label": p["label"], "emoji": p["emoji"]} for p in G.PRODUCTS],
        "gus": [{"key": k, "label": n} for n, c, k in AREAS],
        "counts": counts, "lowest": lowest, "priceDates": fresh, "items": items,
    }


if __name__ == "__main__":
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    if "--dry-run" in sys.argv:
        print(payload[:500])
    else:
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(payload)
        os.replace(tmp, OUT)
        log(f"· 저장 data/gas.json ({os.path.getsize(OUT):,} bytes, {data['counts']['total']}곳)")
