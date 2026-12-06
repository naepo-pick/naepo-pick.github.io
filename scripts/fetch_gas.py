#!/usr/bin/env python3
"""청주 최저가 주유소 데이터 수집 (한국석유공사 오피넷 공시 기준).

오피넷(www.opinet.co.kr) '지역별 주유소 찾기'가 실제로 쓰는 공식 웹 경로를 그대로 따라갑니다.
 1) 대문(/user/main/mainView.do)에서 발급한 opinet_key + NetFunnel 대기열 키로 세션을 만든다.
 2) 지역(충북 청주시, SIGUN_CD=0401)으로 '주유소'와 '충전소'를 조회한다.
 3) 응답 HTML 안의 주유소별 변수(B027_P 휘발유, D047_P 경유, B034_P 고급휘발유, K015_P 부탄)를 읽는다.
 4) data/gas.json 으로 저장한다.

유료 오픈API 인증키 없이 동작하며, 값은 오피넷에 신고된 실제 판매가만 씁니다.
가격이 없는 유종(예: 고급휘발유 미판매)은 null 로 두고 추측하지 않습니다.

사용법:
    python3 scripts/fetch_gas.py            # data/gas.json 갱신
    python3 scripts/fetch_gas.py --dry-run  # 저장 없이 결과만 확인
"""
import json
import math
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "gas.json")
KST = timezone(timedelta(hours=9))

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
SIDO_NM, SIGUNGU_NM, SIDO_CD, SIGUN_CD = "충청북도", "청주시", "04", "0401"

PRODUCTS = [
    {"key": "gasoline", "label": "휘발유", "emoji": "⛽", "var": "B027_P", "dt": "B027_DT"},
    {"key": "diesel", "label": "경유", "emoji": "🚚", "var": "D047_P", "dt": "D047_DT"},
    {"key": "premium", "label": "고급휘발유", "emoji": "💎", "var": "B034_P", "dt": "B034_DT"},
    {"key": "lpg", "label": "LPG", "emoji": "🟠", "var": "K015_P", "dt": "K015_DT"},
]
GU_ORDER = ["상당구", "서원구", "흥덕구", "청원구"]
GU_KEY = {"상당구": "sangdang", "서원구": "seowon", "흥덕구": "heungdeok", "청원구": "cheongwon"}

BRANDS = {
    "SK에너지": ("SK", "sk"),
    "GS칼텍스": ("GS", "gs"),
    "S-OIL": ("S-OIL", "soil"),
    "HD현대오일뱅크": ("HD현대", "hd"),
    "알뜰주유소": ("알뜰", "alt"),
    "알뜰(ex)": ("알뜰", "alt"),
    "NH-OIL": ("NH", "nh"),
    "E1": ("E1", "e1"),
    "SK가스": ("SK가스", "skgas"),
    "자가상표": ("자가", "self"),
}


def log(msg):
    print(msg, flush=True)


def _retry(fn, label, tries=8, wait=1.3):
    last = None
    for _ in range(tries):
        try:
            out = fn()
            if out:
                return out
            last = "empty"
        except Exception as e:  # noqa: BLE001 - 네트워크 오류는 재시도
            last = f"{type(e).__name__}: {str(e)[:70]}"
        time.sleep(wait)
    raise RuntimeError(f"{label} 실패 ({last})")


def nf_key(action_id="B1"):
    """NetFunnel 대기열 키. 대기열 서버(nfl.opinet.co.kr)는 파이썬 TLS 협상이 종종
    거절되어 curl 로 받는다(curl 이 없으면 requests 로 재시도)."""

    def via_curl():
        ts = int(time.time() * 1000)
        url = ("https://nfl.opinet.co.kr/ts.wseq?opcode=5101&nfid=0&prefix=NetFunnel.gRtype%3D5101%3B"
               f"&sid=service_1&aid={action_id}&js=yes&{ts}")
        p = subprocess.run(["curl", "-s", "-m", "10", "-A", UA["User-Agent"],
                            "-H", "Referer: https://www.opinet.co.kr/user/main/mainView.do", url],
                           capture_output=True, text=True)
        if p.returncode == 0 and "key=" in p.stdout:
            return p.stdout
        return None

    def via_requests():
        ts = int(time.time() * 1000)
        url = ("https://nfl.opinet.co.kr/ts.wseq?opcode=5101&nfid=0&prefix=NetFunnel.gRtype%3D5101%3B"
               f"&sid=service_1&aid={action_id}&js=yes&{ts}")
        r = requests.get(url, timeout=8, headers=UA)
        return r.text if "key=" in r.text else None

    txt = None
    try:
        txt = _retry(via_curl, "netfunnel")
    except Exception:
        txt = _retry(via_requests, "netfunnel(requests)", tries=4)
    m = re.search(r"key=([0-9A-Fa-f]+)", txt)
    if not m:
        raise RuntimeError("netfunnel 키를 받지 못했습니다: " + txt[:120])
    return m.group(1)


def _get(sess, url, ok_len=2000):
    def once():
        r = sess.get(url, timeout=15, headers=UA)
        r.encoding = "utf-8"
        return r if r.status_code == 200 and len(r.content) >= ok_len else None
    return _retry(once, "GET " + url)


def _post(sess, url, data, referer, ok_len):
    def once():
        r = sess.post(url, data=data, timeout=40, headers={**UA, "Referer": referer})
        r.encoding = "utf-8"
        return r if r.status_code == 200 and len(r.content) >= ok_len else None
    return _retry(once, "POST " + url)


def login():
    sess = requests.Session()
    page = _get(sess, "https://www.opinet.co.kr/user/main/mainView.do")
    keys = re.findall(r"opinet_key\.value\s*=\s*'([^']+)'", page.text)
    if not keys:
        raise RuntimeError("opinet_key 를 찾지 못했습니다 (오피넷 대문 구조 변경?)")
    entered = _post(sess, "https://www.opinet.co.kr/user/main/mainView.do",
                    {"netfunnel_key": nf_key("B1"), "opinet_key": keys[0]},
                    "https://www.opinet.co.kr/user/main/mainView.do", ok_len=20000)
    if "JSESSIONID" not in sess.cookies.get_dict():
        raise RuntimeError("오피넷 세션을 만들지 못했습니다")
    return sess


def search(sess, btn_div, lpg_yn):
    form = {
        "BTN_DIV": btn_div, "BTN_DIV_STR": "P_START", "POLL_ALL": "all",
        "SIDO_NM": SIDO_NM, "SIGUNGU_NM": SIGUNGU_NM, "SIDO_CD": SIDO_CD, "SIGUN_CD": SIGUN_CD,
        "MAP_CENTER_X": "", "MAP_CENTER_Y": "", "MAP_ZOOM": "", "MAP_FIRST_X": "", "MAP_FIRST_Y": "",
        "LPG_YN": lpg_yn, "SESSION_USER_ID": "",
        "netfunnel_key": nf_key("B2"),
    }
    r = _post(sess, "https://www.opinet.co.kr/searRgSelect.do", form,
              "https://www.opinet.co.kr/searRgSelect.do", ok_len=50000)
    return r.text


def _v(block, name):
    m = re.search(r'var\s+%s\s*=\s*"([^"]*)"' % re.escape(name), block)
    return m.group(1).strip() if m else ""


def _price(raw):
    if raw in ("", None, "99999", "0"):
        return None
    try:
        n = int(round(float(raw)))
    except ValueError:
        return None
    return n if 300 <= n <= 5000 else None


# ── KATEC(오피넷 GIS 좌표) → 위경도 ─────────────────────────
_A, _F = 6377397.155, 1 / 299.1528128          # Bessel 1841
_E2 = 2 * _F - _F * _F
_LAT0, _LON0 = math.radians(38.0), math.radians(128.0)


def _meridian(phi):
    e2 = _E2
    return _A * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi
                 - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
                 + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi)
                 - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))


_M0 = _meridian(_LAT0)
_K0, _FE, _FN = 0.9999, 400000.0, 600000.0


def katec_to_wgs(x, y):
    """오피넷 GIS_X_COOR/GIS_Y_COOR(KATEC)를 위경도로 바꾼다. 오차 50m 안팎."""
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        return None, None
    M = _M0 + (y - _FN) / _K0
    mu = M / (_A * (1 - _E2 / 4 - 3 * _E2 ** 2 / 64 - 5 * _E2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - _E2)) / (1 + math.sqrt(1 - _E2))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
            + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    sinp, cosp, tanp = math.sin(phi1), math.cos(phi1), math.tan(phi1)
    C1 = _E2 * cosp ** 2 / (1 - _E2)
    T1 = tanp ** 2
    N1 = _A / math.sqrt(1 - _E2 * sinp ** 2)
    R1 = _A * (1 - _E2) / (1 - _E2 * sinp ** 2) ** 1.5
    D = (x - _FE) / (N1 * _K0)
    phi = phi1 - (N1 * tanp / R1) * (D ** 2 / 2
                                     - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * _E2) * D ** 4 / 24
                                     + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * _E2 - 3 * C1 ** 2) * D ** 6 / 720)
    lam = _LON0 + (D - (1 + 2 * T1 + C1) * D ** 3 / 6
                   + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * _E2 + 24 * T1 ** 2) * D ** 5 / 120) / cosp
    return round(math.degrees(phi), 6), round(math.degrees(lam), 6)


def parse(html, kind):
    """응답 HTML 의 주유소 1곳당 var 묶음을 읽는다."""
    starts = [m.start() for m in re.finditer(r"var\s+B027_P\s*=", html)]
    out = []
    for i, a in enumerate(starts):
        b = html[a:starts[i + 1] if i + 1 < len(starts) else len(html)]
        name = _v(b, "OS_NM")
        if not name:
            continue
        rec = {
            "id": _v(b, "UNI_ID") or None,
            "name": name,
            "brand_raw": _v(b, "POLL_DIV_NM"),
            "addr": _v(b, "RD_ADDR"),
            "phone": _v(b, "PHN_NO"),
            "self": _v(b, "SELF_DIV_CD") == "Y",
            "kind": kind,
            "prices": {},
            "dates": {},
        }
        lat, lng = katec_to_wgs(_v(b, "GIS_X_COOR"), _v(b, "GIS_Y_COOR"))
        rec["lat"], rec["lng"] = lat, lng
        for p in PRODUCTS:
            price = _price(_v(b, p["var"]))
            if price:
                rec["prices"][p["key"]] = price
                dt = _v(b, p["dt"])[:10]
                if dt:
                    rec["dates"][p["key"]] = dt
        if rec["prices"]:
            out.append(rec)
    return out


def gu_of(addr):
    for gu in GU_ORDER:
        if gu in addr:
            return gu
    return ""


def dong_of(addr):
    parts = addr.split()
    for i, t in enumerate(parts):
        if t in GU_ORDER and i + 1 < len(parts):
            nxt = parts[i + 1]
            return nxt if nxt.endswith(("읍", "면", "동")) else ""
    return ""


def build():
    now = datetime.now(KST)
    sess = login()
    log("· 오피넷 세션 확인")
    stations = parse(search(sess, "os_btn", ""), "station")
    log(f"· 주유소 {len(stations)}곳 수집")
    chargers = parse(search(sess, "lpg_btn", "Y"), "lpg")
    log(f"· LPG 충전소 {len(chargers)}곳 수집")

    items, by_id = [], {}
    for rec in stations + chargers:
        rid = rec["id"] or (rec["name"] + rec["addr"])
        if rid in by_id:
            # 주유소/충전소 겸업: 앞서 받은 주유소 기록에 LPG 가격을 합친다
            prev = by_id[rid]
            prev["prices"].update(rec["prices"])
            prev["dates"].update(rec["dates"])
            prev["lpgStation"] = True
            continue
        label, bkey = BRANDS.get(rec["brand_raw"], (rec["brand_raw"] or "기타", "etc"))
        addr = rec["addr"]
        item = {
            "id": rid,
            "name": rec["name"],
            "brand": label,
            "brandKey": bkey,
            "gu": gu_of(addr),
            "guKey": GU_KEY.get(gu_of(addr), ""),
            "dong": dong_of(addr),
            "addr": addr,
            "phone": rec["phone"],
            "self": rec["self"],
            "kind": rec["kind"],
            "lat": rec["lat"],
            "lng": rec["lng"],
            "prices": rec["prices"],
            "dates": rec["dates"],
            "lpgStation": False,
        }
        by_id[rid] = item
        items.append(item)

    if len(items) < 30:
        raise RuntimeError(f"수집 결과가 너무 적습니다 ({len(items)}곳) — 오피넷 응답 확인 필요")

    counts = {"total": len(items),
              "station": sum(1 for x in items if x["kind"] == "station"),
              "lpg": sum(1 for x in items if x["kind"] == "lpg"),
              "lpgPriced": sum(1 for x in items if "lpg" in x["prices"]),
              "byProduct": {}}
    lowest = {}
    for p in PRODUCTS:
        have = [x for x in items if p["key"] in x["prices"]]
        counts["byProduct"][p["key"]] = len(have)
        if have:
            top = sorted(have, key=lambda x: (x["prices"][p["key"]], x["name"]))[0]
            lowest[p["key"]] = {
                "id": top["id"], "name": top["name"], "brand": top["brand"],
                "gu": top["gu"], "price": top["prices"][p["key"]],
                "date": top["dates"].get(p["key"], ""),
            }

    fresh = sorted({d for x in items for d in x["dates"].values()})
    data = {
        "updated": now.strftime("%Y-%m-%d"),
        "updatedLabel": f"{now.month}월 {now.day}일 {now:%H:%M}",
        "checkedAt": now.isoformat(timespec="seconds"),
        "source": f"한국석유공사 오피넷(www.opinet.co.kr) 지역별 주유소·충전소 가격 — {now.month}월 {now.day}일 {now:%H:%M} 조회",
        "sourceUrl": "https://www.opinet.co.kr/searRgSelect.do",
        "region": "충북 청주시",
        "note": ("가격은 각 주유소가 오피넷에 마지막으로 신고한 값입니다(카드에 신고일 표시). "
                 "고급휘발유·LPG를 팔지 않는 곳은 해당 가격이 없습니다."),
        "products": [{"key": p["key"], "label": p["label"], "emoji": p["emoji"]} for p in PRODUCTS],
        "gus": [{"key": GU_KEY[g], "label": g} for g in GU_ORDER],
        "counts": counts,
        "lowest": lowest,
        "priceDates": fresh,
        "items": items,
    }
    return data


def main(argv):
    dry = "--dry-run" in argv
    data = build()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    if dry:
        log(payload[:600] + " …")
    else:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(payload)
        os.replace(tmp, OUT)
        log(f"· 저장 {os.path.relpath(OUT, BASE)} ({os.path.getsize(OUT):,} bytes)")
    c = data["counts"]
    log(f"· 주유소 {c['station']}곳 + LPG 충전소 {c['lpg']}곳 = {c['total']}곳")
    for p in PRODUCTS:
        lo = data["lowest"].get(p["key"])
        if lo:
            log(f"  {p['label']:<6} 최저 {lo['price']:,}원/L · {lo['name']} ({lo['gu']}) · {c['byProduct'][p['key']]}곳")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # noqa: BLE001
        log(f"ERROR {exc}")
        sys.exit(1)
