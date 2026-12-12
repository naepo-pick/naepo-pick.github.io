#!/usr/bin/env python3
"""data/deals.json 을 청주픽이 공개한 전국 쿠팡 특가로 맞춘다.

내포픽의 특가는 처음부터 청주픽 `data/deals.json`(전국 공통 쿠팡 특가)을 그대로 쓰는 구성이다.
이 스크립트는 그 값을 오늘자로 다시 받아와 내포픽 스키마(id·date·cat·name·price·original·
discount·emoji·features·link·hot)로 옮겨 담는다. 쿠팡 링크는 원본에 실린 값을 그대로 쓴다
(내포픽 전용 파트너스 링크로 바꾸는 일은 하지 않는다).

검증: updated·items 형식이 맞고, 모든 항목에 id·name·price·link 가 있을 때만 저장한다.
실패하면 기존 data/deals.json 을 그대로 둔다.

사용:
    python3 scripts/fetch_deals_naepo.py --dry-run
    python3 scripts/fetch_deals_naepo.py
"""
import json
import os
import sys

import requests

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "data", "deals.json")
SRC = "https://cheongju-pick.github.io/data/deals.json"
CATS = ("living", "food", "baby", "appliance")
UA = {"User-Agent": "Mozilla/5.0 (compatible; naepo-pick data sync)"}


def log(m):
    print(m, flush=True)


def fetch():
    r = requests.get(SRC, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()


def build(src):
    items = []
    for it in src.get("items") or []:
        if not all(it.get(k) for k in ("id", "name", "price", "link")):
            continue
        cat = it.get("cat")
        items.append({
            "id": it["id"],
            "date": it.get("date"),
            "cat": cat if cat in CATS else "living",
            "name": it["name"],
            "price": it["price"],
            "original": it.get("original"),
            "discount": it.get("discount"),
            "emoji": it.get("emoji") or "🛍️",
            "features": (it.get("features") or [])[:3],
            "link": it["link"],
            "hot": bool(it.get("hot")),
        })
    if not items:
        raise RuntimeError("원본에 쓸 수 있는 항목이 없습니다")
    label = src.get("updatedLabel") or src.get("updated") or ""
    return {
        "updated": src["updated"],
        "updatedLabel": label,
        "disclosure": "이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
        "priceNote": f"{label} 쿠팡 화면에서 확인한 값입니다. 할인은 수량 소진·시간 경과에 따라 바뀔 수 있으니 결제 화면에서 최종 금액을 확인하세요.",
        "items": items,
    }


def main():
    dry = "--dry-run" in sys.argv
    src = fetch()
    if not src.get("updated") or not src.get("items"):
        raise SystemExit("원본 형식이 바뀐 것 같습니다 — 저장하지 않았습니다")
    new = build(src)
    old = json.load(open(OUT, encoding="utf-8"))
    log(f"원본 {src['updated']} · {len(src['items'])}건 → 내포픽 {len(new['items'])}건")
    log(f"기존 {old.get('updated')} · {len(old.get('items') or [])}건")
    if old.get("updated") == new["updated"] and len(old.get("items") or []) == len(new["items"]):
        log("이미 같은 회차입니다 — 저장 생략")
        return
    if dry:
        log("dry-run: 저장하지 않음")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, separators=(",", ":"))
    log("저장 완료")


if __name__ == "__main__":
    main()
