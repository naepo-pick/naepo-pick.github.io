#!/usr/bin/env python3
"""data/festivals.json · data/benefits.json 에서 기간이 지난 항목을 덜어낸다.

- 축제: end(YYYY-MM-DD) 가 오늘보다 이전인 항목만 제거(진행 중·예정은 유지)
- 혜택: period 문구에 적힌 날짜를 모두 모아 가장 늦은 날짜가 오늘보다 이전일 때만 제거한다.
  ('상시', '소진 시', '매주 금요일'처럼 끝이 정해지지 않은 문구는 그대로 둔다)
  연도가 적히지 않은 '12월 9일'은 앞에 나온 연도를 따른다.

사용:
    python3 scripts/prune_expired.py --dry-run   # 무엇이 빠질지 출력만
    python3 scripts/prune_expired.py
"""
import json
import os
import re
import sys
from datetime import date, datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.now().date()

FULL = re.compile(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일")
MD = re.compile(r"(\d{1,2})\s*월\s*(\d{1,2})\s*일")
YEAR = re.compile(r"(\d{4})\s*년")


def load(name):
    with open(os.path.join(BASE, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def save(name, doc):
    indent = 1 if name in ("festivals", "benefits") else 2
    with open(os.path.join(BASE, "data", name + ".json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=indent)
        f.write("\n")


def period_label(now=None):
    """'12월 13일 저녁' 처럼 기준 시각을 우리말로 적는다."""
    t = now or datetime.now()
    h = t.hour
    part = "새벽" if h < 6 else ("아침" if h < 11 else ("낮" if h < 17 else ("저녁" if h < 21 else "밤")))
    return f"{t.month}월 {t.day}일 {part}"


def dates_in(text):
    """문구에 적힌 날짜들을 date 로 모은다. 연도 없는 표기는 직전 연도를 쓴다."""
    out = []
    for m in re.finditer(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일|(\d{1,2})\s*월\s*(\d{1,2})\s*일",
                         str(text or "")):
        try:
            if m.group(1):
                out.append(date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
            elif out:
                out.append(date(out[-1].year, int(m.group(4)), int(m.group(5))))
            else:
                out.append(date(TODAY.year, int(m.group(4)), int(m.group(5))))
        except ValueError:
            continue
    return out


def benefit_expired(it):
    """끝 날짜를 확실히 알 때만 만료로 본다. 모르면 그대로 둔다."""
    txt = str(it.get("period") or "").replace("\u00a0", " ")
    if re.search(r"상시|소진|내내|매주|연중", txt):
        return False
    if "까지" in txt:
        ds = dates_in(txt)
        return bool(ds) and max(ds) < TODAY
    head = txt.split("·")[0]
    if "~" in txt:
        ds = dates_in(head)
        return bool(ds) and max(ds) < TODAY
    ds = dates_in(txt)
    if len(ds) == 1 and len(re.sub(r"\s", "", txt)) <= 18:
        return ds[0] < TODAY
    return False


def main():
    dry = "--dry-run" in sys.argv

    fest = load("festivals")
    keep, drop = [], []
    for it in fest["items"]:
        try:
            end = date.fromisoformat(it.get("end") or it.get("start") or "")
        except ValueError:
            keep.append(it)
            continue
        (drop if end < TODAY else keep).append(it)
    for it in drop:
        print(f"  [축제] {it['name']} ({it.get('start')}~{it.get('end')})")
    if drop and not dry:
        fest["items"] = keep
        fest["count"] = len(keep)
        fest["updated"] = TODAY.isoformat()
        fest["updatedLabel"] = period_label()
        save("festivals", fest)

    ben = load("benefits")
    bkeep, bdrop = [], []
    for it in ben["items"]:
        (bdrop if benefit_expired(it) else bkeep).append(it)
    for it in bdrop:
        print(f"  [혜택] {it['brand']} — {it['title']} ({it.get('period')})")
    if bdrop and not dry:
        ben["items"] = bkeep
        ben["updated"] = TODAY.isoformat()
        ben["updatedLabel"] = period_label()
        save("benefits", ben)

    print(f"만료 제거: 축제 {len(drop)}건 · 혜택 {len(bdrop)}건"
          f" → 남은 축제 {len(keep)}건 · 혜택 {len(bkeep)}건{' (dry-run)' if dry else ''}")


if __name__ == "__main__":
    main()
