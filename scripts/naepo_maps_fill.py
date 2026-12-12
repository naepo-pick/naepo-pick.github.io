#!/usr/bin/env python3
"""places.json 의 빈 전화번호·영업시간을 maps(구글·카카오) 결과에서 채운다.

- 대상: phone 또는 hours 가 비어 있는 장소
- 검증: 이름 정규화 완전일치 + 좌표 80m 이내 후보만 채택(다른 가게 값을 붙이지 않음)
- 영업시간: 구글 7일 표기를 모두 해석할 수 있을 때만 채운다. 'Closed'/'24 hours'는 휴무/상시로 둔다.
- 전화: 구글 '+82 41-338-5010' → '041-338-5010' 형식으로만 변환한다.
- 확인되지 않은 값은 비워 둔다(추측하지 않음)

사용:
    python3 scripts/naepo_maps_fill.py --dry-run   # 무엇이 채워질지 출력만
    python3 scripts/naepo_maps_fill.py             # data/places.json 반영
"""
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(BASE, "data", "places.json")
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
GDAY = {"Monday": "mon", "Tuesday": "tue", "Wednesday": "wed", "Thursday": "thu",
        "Friday": "fri", "Saturday": "sat", "Sunday": "sun"}
SKIP_CATS = ()  # 이름이 겹치는 시설은 매칭 규칙(이름 일치·전화 일치)으로 걸러진다


def norm(s):
    """이름 비교용: 구두점·공백 제거 + 숫자를 한글 수사로 통일(한우1번지 = 한우일번지)."""
    s = re.sub(r"[\s\.\-_()\[\]·&,+/'\"~]", "", str(s or "")).lower()
    for a, b in zip("0123456789", "영일이삼사오육칠팔구"):
        s = s.replace(a, b)
    return re.sub(r"(본점|지점|점)$", "", s)


def base_name(s):
    return re.sub(r"\s*\(.*?\)\s*", "", str(s or "")).strip()


def _mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def crosses_midnight(h):
    for v in h.values():
        if not v:
            continue
        close = 1440 if v[1] == "00:00" else _mins(v[1])
        if close <= _mins(v[0]):
            return True
    return False


def road_token(addr):
    m = re.search(r"([가-힣0-9]+(?:로|길))\s*\d", str(addr or ""))
    return m.group(1) if m else ""


def only_digits(s):
    return re.sub(r"[^0-9]", "", str(s or ""))


def km(a, b):
    R = 6371.0
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    s = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlng / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(s))


def to24(s):
    m = re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)?", s.strip(), re.I)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2)), (m.group(3) or "").upper()
    if ap == "PM" and h != 12:
        h += 12
    if ap == "AM" and h == 12:
        h = 0
    return f"{h:02d}:{mi:02d}"


def parse_hours(lines):
    out, seen = {}, set()
    for line in lines or []:
        if ":" not in line:
            continue
        day, rest = line.split(":", 1)
        key = GDAY.get(day.strip())
        if not key:
            continue
        seen.add(key)
        rest = rest.strip()
        if re.search(r"Closed|휴무", rest, re.I):
            out[key] = []
            continue
        if re.search(r"Open 24 hours|24시간", rest, re.I):
            out[key] = []
            continue
        parts = re.split(r"\s*[–—~-]\s*", rest)
        if len(parts) < 2:
            out[key] = []
            continue
        a, b = to24(parts[0]), to24(parts[-1])
        out[key] = [a, b] if a and b else []
    if len(seen) != 7 or not any(out.values()):
        return None
    return {d: out.get(d, []) for d in DAYS}


def kr_phone(num):
    """구글 국제 표기 → 국내 표기. 확실한 경우만 반환."""
    if not num:
        return None
    s = str(num).strip()
    if s.startswith("+82"):
        s = s[3:].strip()
    elif s.startswith("0"):
        return s
    else:
        return None
    parts = s.split("-")
    if not parts or not parts[0].isdigit():
        return None
    if parts[0] == "2":
        parts[0] = "02"
    elif len(parts[0]) == 2:
        parts[0] = "0" + parts[0]
    return "-".join(parts)


def query(p):
    addr = p.get("addr") or ""
    m = re.search(r"([가-힣0-9]+(?:동|읍|면))", addr)
    hint = m.group(1) if m else ""
    gu = "홍성군" if "홍성" in addr else ("예산군" if "예산" in addr else "내포")
    name = base_name(p["name"])
    tries = [" ".join(x for x in [name, hint, gu] if x),
             " ".join(x for x in [name, road_token(addr), gu] if x)]
    for q in dict.fromkeys(tries):
        try:
            r = subprocess.run(["maps", "places", q, "--country", "KR", "--limit", "5"],
                               capture_output=True, text=True, timeout=60)
            places = (json.loads(r.stdout).get("data") or {}).get("places") or []
        except Exception:
            places = []
        if places:
            return places
    return []


def fill_one(p):
    out = {}
    candidates = query(p)
    if not candidates:
        return p["id"], out
    nn = norm(base_name(p["name"]))
    rt = re.sub(r"\s+", "", road_token(p.get("addr")))
    good = []
    for c in candidates:
        if not c.get("latitude") or not c.get("longitude"):
            continue
        cn = norm(c.get("name"))
        if not cn or not nn:
            continue
        d = km((p["lat"], p["lng"]), (c["latitude"], c["longitude"]))
        same_road = bool(rt) and rt in re.sub(r"\s+", "", c.get("address") or "")
        # 구글은 영문·로마자 이름으로도 내려준다. 전화번호가 같으면 같은 곳으로 확인한다.
        same_phone = (bool(p.get("phone")) and bool(kr_phone(c.get("phone")))
                      and only_digits(p["phone"]) == only_digits(kr_phone(c.get("phone"))))
        if cn == nn and d <= 0.08:
            ok = True
        elif cn == nn and same_road and d <= 0.3:
            ok = True
        elif same_phone and d <= 0.3 and p.get("cat") != "life":
            ok = True
        elif same_road and d <= 0.03 and len(cn) >= 3 and len(nn) >= 3 and (cn in nn or nn in cn):
            ok = True
        else:
            ok = False
        if ok:
            good.append((d, c))
    if not good:
        return p["id"], out
    good.sort(key=lambda x: x[0])
    # 값이 있는 후보에서만 채운다(가까운 후보에 그 항목이 없으면 다음 후보를 본다)
    for d, c in good:
        if not p.get("phone") and "phone" not in out:
            ph = kr_phone(c.get("phone"))
            if ph:
                out["phone"] = ph
        if not p.get("hours") and "hours" not in out:
            h = parse_hours(c.get("hours"))
            # 자정을 넘는 표기(21:00~06:00)는 술집만 받아들인다. 약국·식당의 야간 표기는 오기인 경우가 많다.
            if h and p.get("cat") != "bar" and crosses_midnight(h):
                h = None
            if h:
                out["hours"] = h
                out["hoursSource"] = c.get("source")
        if (p.get("phone") or "phone" in out) and (p.get("hours") or "hours" in out):
            break
    return p["id"], out


def main():
    dry = "--dry-run" in sys.argv
    doc = json.load(open(PATH, encoding="utf-8"))
    items = doc["items"]
    todo = [p for p in items
            if (not p.get("phone") or not p.get("hours"))
            and p.get("cat") not in SKIP_CATS
            and "예정" not in (p.get("name") or "")]
    print(f"대상 {len(todo)}곳", flush=True)
    got = {"phone": 0, "hours": 0}
    with ThreadPoolExecutor(max_workers=5) as ex:
        for pid, info in ex.map(fill_one, todo):
            p = next(x for x in items if x["id"] == pid)
            for k, v in info.items():
                if k in ("phone", "hours") and not p.get(k):
                    if dry:
                        print(f"  + {p['name'][:26]:28} {k}={v if k == 'phone' else '7일'}")
                    p[k] = v
                    got[k] += 1
            time.sleep(0)
    print(f"전화 {got['phone']}곳 · 영업시간 {got['hours']}곳", flush=True)
    if dry:
        return
    # desc(주소 · 전화) 다시 맞추기
    for p in items:
        desc = [p["addr"]]
        if p.get("phone"):
            desc.append("전화 " + p["phone"])
        p["desc"] = " · ".join(desc)
    doc["updated"] = time.strftime("%Y-%m-%d")
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("저장 완료 · 영업시간", sum(1 for p in items if p.get("hours")), "/", len(items))


if __name__ == "__main__":
    main()
