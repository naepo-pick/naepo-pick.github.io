#!/usr/bin/env python3
"""data/news.json 에서 기간이 끝난 공연·행사·전시 소식을 덜어낸다.

- 각 항목의 `end`(YYYY-MM-DD)가 오늘보다 이전이면 제거한다.
- 한 번 열리는 공연도 `end`를 그 날짜로 적어 두었고, 기간이 확인되지 않은 항목
  (예: 운영 기간을 충남도 공지로 확인해야 하는 성탄트리)은 `end`가 없으므로 그대로 둔다.
- 개발·청약·분양처럼 계속 유효한 소식은 대상이 아니다(`end` 없음).

사용:
    python3 scripts/prune_news.py --dry-run
    python3 scripts/prune_news.py
"""
import json
import os
import sys
from datetime import date, datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "news.json")
TODAY = datetime.now().date()


def main():
    dry = "--dry-run" in sys.argv
    with open(OUT, encoding="utf-8") as f:
        doc = json.load(f)
    keep, drop = [], []
    for it in doc["items"]:
        end = it.get("end")
        try:
            expired = bool(end) and date.fromisoformat(end) < TODAY
        except ValueError:
            expired = False
        (drop if expired else keep).append(it)
    for it in drop:
        print(f"  [소식] {it.get('title', '')[:60]} ({it.get('date')}~{it.get('end')})")
    if drop and not dry:
        doc["items"] = keep
        doc["updated"] = TODAY.isoformat()
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print(f"만료 제거: 소식 {len(drop)}건 → 남은 소식 {len(keep)}건{' (dry-run)' if dry else ''}")


if __name__ == "__main__":
    main()
