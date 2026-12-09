#!/usr/bin/env python3
"""내포픽 수소충전소 데이터 수집 (한국석유관리원 수소유통정보시스템).

수소유통정보시스템(h2nbiz.or.kr) '충전소 기초정보'의 공개 웹 경로를 그대로 따라갑니다.
 1) /rt/sts/inf/rtBsisInfo.do 로 전국 수소충전소 카드(검색결과 전체)를 읽는다.
 2) 주소에 '홍성군' 또는 '예산군'이 들어간 충전소만 고른다(내포신도시 권역).
 3) 충전소마다 /rt/sts/inf/getAjaxChrstn.do 로 상세(좌표·전화·판매가·운영시간·유형·이용차량·
    운영상태·편의시설·안내문)를 받는다.
 4) data/h2.json 으로 저장한다.

인증키 없이 동작하며, 값은 시스템에 등록된 실제 값만 씁니다. 확인되지 않은 값은 비워 두고
지어내지 않습니다.

사용법:
    python3 scripts/fetch_h2_naepo.py            # data/h2.json 갱신
    python3 scripts/fetch_h2_naepo.py --build    # 캐시만으로 다시 만들기
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_h2 as H  # noqa: E402  (수소유통정보시스템 수집·파싱 공통 모듈)

BASE = H.BASE
OUT = os.path.join(BASE, "data", "h2.json")
KST = timezone(timedelta(hours=9))

# 내포신도시가 걸쳐 있는 두 군
AREAS = [("홍성군", "hongseong"), ("예산군", "yesan")]
GU_KEY = dict(AREAS)


def log(msg):
    print(msg, flush=True)


def fmt_checked(raw):
    """'202612092037' → '2026-12-09 20:37' (형식이 다르면 원문 유지)"""
    d = re.sub(r"\D", "", str(raw or ""))
    if len(d) == 12:
        return f"{d[:4]}-{d[4:6]}-{d[6:8]} {d[8:10]}:{d[10:12]}"
    return str(raw or "")


def dong_of(addr):
    for t in addr.split():
        if t.endswith(("읍", "면", "동")):
            return t
    return ""


def build():
    build_only = "--build" in sys.argv
    now = datetime.now(KST)
    html = H.fetch_list(build_only)
    all_rows = H.parse_list(html)
    rows = [r for r in all_rows
            if any(name in r["addrRaw"] for name, _ in AREAS)]
    log(f"전체 목록 {len(all_rows)}곳 · 내포 권역(홍성·예산) {len(rows)}곳")

    items = []
    for r in rows:
        st = H.fetch_detail(r["id"], build_only)
        if not st:
            log(f"  ! 상세 없음: {r['name']}")
            continue
        g = re.search(r"POINT\(([\d.]+)\s+([\d.]+)\)", st.get("geom") or "")
        lng, lat = (float(g.group(1)), float(g.group(2))) if g else (None, None)
        addr = (st.get("chrstnAddr") or r["addrRaw"]).strip()
        gu = next((name for name, _ in AREAS if name in addr), "")
        hours, hours_text = H.hours_of(st)
        price = int(st["ntslPc"]) if str(st.get("ntslPc") or "").isdigit() else None
        bus_price = H.parse_bus_price(st.get("eventCn"))
        if bus_price == price:
            bus_price = None
        note = H.compact_note(st.get("eventCn"))
        type_nm = st.get("chrstnTyNm") or ""
        items.append({
            "id": r["id"],
            "name": st.get("chrstnNm") or r["name"],
            "gu": gu,
            "guKey": GU_KEY.get(gu, ""),
            "dong": dong_of(addr),
            "addr": addr,
            "road": "",
            "phone": H.fmt_phone(st.get("chrstnCttpc")),
            "price": price,
            "busPrice": bus_price,
            "type": type_nm,
            "typeKey": "combined" if "복합" in type_nm else "solo",
            "vehicles": st.get("vhcleKndNm") or "",
            "pressure": st.get("chrgrTyNm") or "",
            "hours": hours,
            "hoursText": hours_text,
            "break": (f"{st['restBgngHr']}~{st['restEndHr']}"
                      if st.get("restBgngHr") and st.get("restEndHr") else ""),
            "status": st.get("operSttusNm") or "",
            "note": note,
            "conv": [x for x in (st.get("conv") or "").split(",") if x],
            "lat": lat,
            "lng": lng,
            "checkedAt": fmt_checked(st.get("operLastMdfcnDt")),
        })
        log(f"  · {items[-1]['name']} / {gu} / {price if price else '가격확인'}원 / {hours_text}")

    if not items:
        raise RuntimeError("수집 결과 없음 — 수소유통정보시스템 주소 표기 확인 필요")

    items.sort(key=lambda x: (0 if x["price"] else 1, x["price"] or 0, x["name"]))
    priced = [x for x in items if x["price"]]
    lowest = None
    if priced:
        lo = priced[0]
        lowest = {"id": lo["id"], "name": lo["name"], "gu": lo["gu"], "price": lo["price"]}
    by_gu = {name: len([x for x in items if x["gu"] == name]) for name, _ in AREAS}
    data = {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now.strftime('%H:%M')}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": ("한국석유관리원 수소유통정보시스템(h2nbiz.or.kr) 충전소 기초정보·판매가 — "
                   f"{now.month}월 {now.day}일 {now.strftime('%H:%M')} 조회"),
        "sourceUrl": H.LIST_URL,
        "region": "충남 홍성군·예산군(내포신도시)",
        "note": ("판매가·운영시간·이용 차량·운영 상태는 수소유통정보시스템에 각 충전소가 등록·갱신한 값입니다. "
                 "가격은 승용 기준(원/kg)이고, 버스·트럭 요금이 따로인 곳은 카드에 함께 적었습니다. "
                 "방문 전 실시간 운영 상태를 한 번 더 확인하세요."),
        "gus": [{"key": key, "label": name} for name, key in AREAS if by_gu.get(name)],
        "counts": {"total": len(items), "priced": len(priced), "byGu": by_gu},
        "lowest": lowest,
        "items": items,
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"· 저장 {OUT} · {len(items)}곳 · 최저 {lowest['price'] if lowest else '-'}원/kg")


if __name__ == "__main__":
    build()
