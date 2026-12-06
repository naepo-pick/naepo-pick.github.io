#!/usr/bin/env python3
"""청주시 수소충전소 데이터 수집 (한국석유관리원 수소유통정보시스템·공식 자료).

수소유통정보시스템(h2nbiz.or.kr) '충전소 기초정보'가 실제로 쓰는 공개 웹 경로를 그대로 따라갑니다.
 1) /rt/sts/inf/rtBsisInfo.do 를 받아 전국 수소충전소 카드(검색결과 전체)를 읽는다.
 2) 주소에 '청주시'가 들어간 충전소만 고른다.
 3) 충전소마다 /rt/sts/inf/getAjaxChrstn.do 로 상세(좌표·전화·판매가·운영시간·유형·이용차량·
    운영상태·편의시설·안내문)를 받는다.
 4) data/h2.json 으로 저장한다.

인증키 없이 동작하며, 값은 시스템에 등록된 실제 값만 씁니다. 확인되지 않은 값은 비워 두고
지어내지 않습니다.

사용법:
    python3 scripts/fetch_h2.py            # data/h2.json 갱신 (원문은 날짜별 캐시)
    python3 scripts/fetch_h2.py --build    # 캐시만으로 다시 만들기
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "h2.json")
KST = timezone(timedelta(hours=9))
CACHE = os.path.join(BASE, ".tmpserve", "h2-cache", datetime.now(KST).strftime("%Y-%m-%d"))
LIST_URL = "https://www.h2nbiz.or.kr/rt/sts/inf/rtBsisInfo.do"
ONE_URL = "https://www.h2nbiz.or.kr/rt/sts/inf/getAjaxChrstn.do"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

GU_ORDER = ["상당구", "서원구", "흥덕구", "청원구"]
GU_KEY = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}


def log(msg):
    print(msg, flush=True)


def http(url, data=None):
    headers = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9",
               "Referer": LIST_URL}
    if data is not None:
        headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    else:
        req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def fetch_list(build_only=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "list.html")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    if build_only:
        raise SystemExit("캐시가 없어 --build 로는 만들 수 없습니다. 먼저 한 번 실행하세요.")
    html = http(LIST_URL)
    open(path, "w", encoding="utf-8").write(html)
    time.sleep(0.3)
    return html


def parse_list(html):
    rows = []
    for body in html.split('<a href="#" title="충전소 검색결과"')[1:]:
        cid = re.search(r'id="([^"]+)"', body)
        name = re.search(r'<div class="txt01"[^>]*>(.*?)</div>', body, re.S)
        addr = re.search(r'<span class="line_blk">(.*?)</span>', body, re.S)
        price = re.search(r'<div class="price">(.*?)</div>', body, re.S)
        if not (cid and name and addr):
            continue
        rows.append({
            "id": cid.group(1),
            "name": unescape(name.group(1)).strip(),
            "addrRaw": unescape(addr.group(1)).strip(),
            "priceText": unescape(price.group(1)).strip() if price else "",
        })
    return rows


def unescape(s):
    import html as _html
    return _html.unescape(re.sub(r"<[^>]+>", "", s))


def fetch_detail(mno, build_only=False):
    path = os.path.join(CACHE, f"{mno}.json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    if build_only:
        return None
    payload = json.dumps({"chrstnMno": mno, "operYn": "", "bgDate": bg_date(), "endDate": today()}).encode()
    raw = http(ONE_URL, data=payload)
    st = json.loads(raw)[0][0]
    json.dump(st, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    time.sleep(0.4)
    return st


def today():
    return datetime.now(KST).strftime("%Y%m%d")


def bg_date():
    return (datetime.now(KST) - timedelta(days=7)).strftime("%Y%m%d")


def fmt_phone(p):
    if not p:
        return ""
    d = re.sub(r"\D", "", p)
    if len(d) == 10 and d.startswith("02"):
        return f"{d[:2]}-{d[2:6]}-{d[6:]}"
    if len(d) == 10:
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    if len(d) == 11:
        return f"{d[:3]}-{d[4:7]}-{d[7:]}"
    return p.strip()


def split_addr(raw, name):
    """'충북 청주시 흥덕구 신대동 685 (미호로 521번길 23)' → 본번지 / 도로명"""
    addr = raw.strip()
    road = ""
    m = re.search(r"\(([^)]+)\)\s*$", addr)
    if m:
        road = m.group(1).strip()
        addr = addr[:m.start()].strip()
    if name and addr.endswith(name):
        addr = addr[: -len(name)].strip()
    return addr, road


def hours_of(st):
    """요일별 운영시간 → {mon..sun/holiday} 와 사람이 읽는 문구"""
    days = [("mon", "Mon"), ("tue", "Tues"), ("wed", "Wed"), ("thu", "Thur"), ("fri", "Fri"),
            ("sat", "Sat"), ("sun", "Sun"), ("holiday", "Hldy")]
    h = {}
    for key, sfx in days:
        o = (st.get("usebhrHr" + sfx) or "").strip()
        c = (st.get("useehrHr" + sfx) or "").strip()
        if o and c:
            h[key] = [o, c]
    wd = [h.get(k) for k in ("mon", "tue", "wed", "thu", "fri")]
    wd = wd[0] if wd and all(x == wd[0] for x in wd) else None
    we = [h.get(k) for k in ("sat", "sun")]
    we = we[0] if we and all(x == we[0] for x in we) else None
    parts = []
    hol = h.get("holiday")
    if wd and we and wd == we and (not hol or hol == wd):
        parts.append(f"매일 {wd[0]}~{wd[1]}")
    else:
        if wd:
            parts.append(f"평일 {wd[0]}~{wd[1]}")
        if we:
            label = "주말·공휴일" if hol == we else "주말"
            parts.append(f"{label} {we[0]}~{we[1]}")
        elif any(h.get(k) for k in ("sat", "sun")):
            for k, lab in (("sat", "토"), ("sun", "일")):
                if h.get(k):
                    parts.append(f"{lab} {h[k][0]}~{h[k][1]}")
    if not parts and h:
        k = next(iter(h))
        parts.append(f"{h[k][0]}~{h[k][1]}")
    return h, " · ".join(parts)


def parse_bus_price(text):
    if not text:
        return None
    m = re.search(r"(?:상용[^:：\n]*|버스\s*/\s*트럭[^:：\n]*)\s*[:：]\s*([\d,]+)\s*원", text)
    if m:
        return int(m.group(1).replace(",", ""))
    return None


def compact_note(text):
    if not text:
        return ""
    t = text.replace("※", " ")
    t = re.sub(r"\s+", " ", t)
    # 카드에 따로 표시하는 가격·운영시간 안내는 안내문에서 덜어낸다
    t = re.sub(r"[-–·]?\s*(?:승용\([^)]*\)|승용외|상용\([^)]*\)|버스\s*/\s*트럭|승용)\s*[:：]\s*[\d,]+\s*원(?:\s*/\s*kg)?", " ", t)
    t = re.sub(r"주말 및 공휴일 운영 시간 안내", " ", t)
    t = re.sub(r"주말 및 공휴일\s*[:：]\s*\d{1,2}:\d{2}\s*[~-]\s*\d{1,2}:\d{2}", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" -–·")
    return t


def main():
    build_only = "--build" in sys.argv
    now = datetime.now(KST)
    html = fetch_list(build_only)
    rows = [r for r in parse_list(html) if "청주시" in r["addrRaw"]]
    log(f"전체 목록 {len(parse_list(html))}곳 · 청주시 {len(rows)}곳")

    items = []
    for r in rows:
        st = fetch_detail(r["id"], build_only)
        if not st:
            log(f"  ! 상세 없음: {r['name']}")
            continue
        g = re.search(r"POINT\(([\d.]+)\s+([\d.]+)\)", st.get("geom") or "")
        lng, lat = (float(g.group(1)), float(g.group(2))) if g else (None, None)
        addr, road = split_addr(st.get("chrstnAddr") or r["addrRaw"], st.get("chrstnNm") or r["name"])
        gu = next((x for x in GU_ORDER if x in addr), "")
        dong = ""
        md = re.search(r"(?:청주시\s+" + (gu or "") + r"\s+)(\S+(?:읍|면|동))", addr)
        if md:
            dong = md.group(1)
        if not gu:
            # 주소에 구가 없으면 좌표로 가까운 구에 넣는다 (드묾)
            centers = {"상당구": (36.6340, 127.4890), "서원구": (36.6070, 127.4410),
                       "흥덕구": (36.6300, 127.4200), "청원구": (36.6850, 127.5000)}
            if lat and lng:
                gu = min(centers, key=lambda k: (centers[k][0] - lat) ** 2 + (centers[k][1] - lng) ** 2)
        hours, hours_text = hours_of(st)
        price = int(st["ntslPc"]) if str(st.get("ntslPc") or "").isdigit() else None
        bus_price = parse_bus_price(st.get("eventCn"))
        if bus_price == price:
            bus_price = None
        note = compact_note(st.get("eventCn"))
        type_nm = st.get("chrstnTyNm") or ""
        items.append({
            "id": r["id"],
            "name": st.get("chrstnNm") or r["name"],
            "gu": gu,
            "guKey": GU_KEY.get(gu, ""),
            "dong": dong,
            "addr": addr,
            "road": road,
            "phone": fmt_phone(st.get("chrstnCttpc")),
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
            "checkedAt": st.get("operLastMdfcnDt") or "",
        })
        log(f"  · {items[-1]['name']} / {gu}{(' ' + dong) if dong else ''} / "
            f"{price if price else '가격확인'}원 / {hours_text}")

    items.sort(key=lambda x: (0 if x["price"] else 1, x["price"] or 0, x["name"]))
    priced = [x for x in items if x["price"]]
    lowest = None
    if priced:
        lo = priced[0]
        lowest = {"id": lo["id"], "name": lo["name"], "gu": lo["gu"], "price": lo["price"]}
    by_gu = {g: len([x for x in items if x["gu"] == g]) for g in GU_ORDER}
    data = {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now.strftime('%H:%M')}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": ("한국석유관리원 수소유통정보시스템(h2nbiz.or.kr) 충전소 기초정보·실시간 판매가 — "
                   f"{now.month}월 {now.day}일 {now.strftime('%H:%M')} 조회"),
        "sourceUrl": LIST_URL,
        "region": "충북 청주시",
        "note": ("판매가·운영시간·이용 차량·운영 상태는 수소유통정보시스템에 각 충전소가 등록·갱신한 값입니다. "
                 "가격은 승용 기준(원/kg)이고, 버스·트럭 요금이 따로인 곳은 카드에 함께 적었습니다. "
                 "방문 전 실시간 운영 상태를 한 번 더 확인하세요."),
        "gus": [{"key": GU_KEY[g], "label": g} for g in GU_ORDER],
        "counts": {"total": len(items), "priced": len(priced), "byGu": by_gu},
        "lowest": lowest,
        "items": items,
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(f"저장: {OUT} · {len(items)}곳 · 최저 {lowest['price'] if lowest else '-'}원/kg ({lowest['name'] if lowest else '-'})")


if __name__ == "__main__":
    main()
