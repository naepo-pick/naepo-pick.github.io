#!/usr/bin/env python3
"""data/kakao-ratings.json 의 카카오맵 별점을 places.json / outing.json 에 반영한다.

- rating  = 카카오맵 별점 평균 (없으면 null)
- ratingCount = 카카오맵 후기 수(reviewCount), 후기가 0이면 별점 참여 수
- ratingVotes = 별점 참여 수 (참고용)
- ratingSource = "kakao" (별점이 있을 때), 없으면 null
- kakaoId = 카카오 장소 ID (있을 때)
기존 구글 별점 값은 남기지 않는다.
"""
import json
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rat = json.load(open(os.path.join(BASE, "data", "kakao-ratings.json"), encoding="utf-8"))

summary = {"kakao": 0, "null": 0, "missing": 0}


def apply(path):
    doc = json.load(open(path, encoding="utf-8"))
    for p in doc["items"]:
        r = rat.get(p["id"])
        if r is None:
            summary["missing"] += 1
            p["rating"] = None
            p["ratingCount"] = None
            p["ratingVotes"] = None
            p["ratingSource"] = None
            continue
        rating = r.get("rating")
        if rating:
            votes = r.get("ratingVotes")
            reviews = r.get("reviewCount")
            p["rating"] = round(float(rating), 1)
            p["ratingCount"] = int(reviews) if reviews else (int(votes) if votes else None)
            p["ratingVotes"] = int(votes) if votes else None
            p["ratingSource"] = "kakao"
            if r.get("kakaoPlaceId"):
                p["kakaoId"] = str(r["kakaoPlaceId"])
            summary["kakao"] += 1
        else:
            p["rating"] = None
            p["ratingCount"] = None
            p["ratingVotes"] = None
            p["ratingSource"] = None
            summary["null"] += 1
    json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(path, "a", encoding="utf-8").write("\n")


apply(os.path.join(BASE, "data", "places.json"))
apply(os.path.join(BASE, "data", "outing.json"))
print(f"카카오 별점 {summary['kakao']}곳 · 별점 없음 {summary['null']}곳 · 조회 누락 {summary['missing']}곳")
