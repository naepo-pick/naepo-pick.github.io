#!/usr/bin/env python3
"""네이버 검색 HTML에서 장소 카드(주소·전화·업종·평점)를 뽑아 캐시한다.

사용: python3 scripts/cj_naver.py fetch   (data/cj-select.json 의 name 목록)
      python3 scripts/cj_naver.py parse   (캐시만 파싱해 결과 출력)
"""
import json, os, re, subprocess, sys, time, html, urllib.parse
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "data", "naver-cache")
os.makedirs(CACHE, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def slug(q):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", q)[:80]


def fetch_one(name):
    path = os.path.join(CACHE, slug(name) + ".html")
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return "skip"
    url = "https://search.naver.com/search.naver?query=" + urllib.parse.quote(f"{name} 청주")
    r = subprocess.run(["curl", "-sSL", "-m", "25", "-A", UA, "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                       capture_output=True, text=True)
    body = r.stdout or ""
    if len(body) < 5000:
        return "fail"
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    return "ok"


def text_of(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        s = f.read()
    s = re.sub(r"<script[\s\S]*?</script>", " ", s)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s)


ADDR_CHARS = r"가-힣0-9\-,·()~ "


ADDR_STRONG = re.compile(
    r"(?:충청북도|충북)\s*청주시\s*(?:[가-힣]{2,4}구\s*)?"
    r"(?:[가-힣0-9]{2,10}(?:읍|면|동)\s*)?"
    r"(?:[가-힣0-9]+(?:로|길)\s*\d+(?:-\d+)?"
    r"(?:\s*\([^)]{0,20}\))?"
    r"(?:\s*[가-힣0-9]{1,6}(?:층|호|동|번지)){0,2}"
    r"|[가-힣0-9]{2,10}동\s*\d+(?:-\d+)??)"
)


def parse(name, s):
    out = {}
    s = re.sub(r"\[\d{5}\]", " ", s)
    idx = s.find(name)
    cands = []
    for m in ADDR_STRONG.finditer(s):
        cands.append((m.start(), m.group(0).strip()))
    if not cands:
        return out
    if idx >= 0:
        after = [c for c in cands if 0 <= c[0] - idx <= 500]
        pick = after[0] if after else cands[0]
    else:
        pick = cands[0]
    out["addr"] = pick[1]
    m = re.search(r"전화번호\s+([0-9]{2,4}-[0-9]{3,4}-[0-9]{4})", s)
    if not m:
        m = re.search(r"전화\s*[:：]\s*([0-9]{2,4}-[0-9]{3,4}-[0-9]{4})", s)
    if not m:
        m = re.search(r"(?<![0-9])(0(?:43|50[0-9]?|2|31|32|33|41|42|43|44|51|52|53|54|55|61|62|63|64)-[0-9]{3,4}-[0-9]{4})", s)
    if m:
        out["phone"] = m.group(1)
    m = re.search(r"별점\s+([0-9.]+)\s+리뷰\s+([0-9,.만천]+)", s)
    if not m:
        m = re.search(r"평점\s*:\s*★?\s*([0-9.]+)\s*·\s*리뷰\s*([0-9,.만천]+)", s)
    if m:
        out["rating"] = m.group(1)
        out["reviews"] = m.group(2)
    idx = s.find(name)
    if idx >= 0:
        seg = s[idx + len(name): idx + len(name) + 60]
        m = re.match(r"\s*([가-힣A-Za-z0-9 ,·>&]{2,30}?)\s+(?:별점|리뷰|영업|주소|평점|한식|중식|일식|양식)", seg)
        if m:
            out["category"] = re.sub(r"\s+", " ", m.group(1)).strip()
    m = re.search(r"영업시간\s+(.{0,180}?)\s*(?:전화번호|지도|메뉴|편의)", s)
    if m:
        out["hoursText"] = m.group(1).strip()
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "parse"
    if mode == "fetch":
        names = json.load(open(os.path.join(BASE, "data", "cj-select.json"), encoding="utf-8"))
        print("fetch", len(names))
        with ThreadPoolExecutor(max_workers=1) as ex:
            res = list(ex.map(lambda n: (n, fetch_one(n.get("ko") or n["name"])), names))
        from collections import Counter
        print(Counter(r for _, r in res))
        print([n for n, r in res if r == "fail"][:30])
    elif mode == "parse":
        names = json.load(open(os.path.join(BASE, "data", "cj-select.json"), encoding="utf-8"))
        out = []
        for n in names:
            path = os.path.join(CACHE, slug(n.get("ko") or n["name"]) + ".html")
            if not os.path.exists(path):
                out.append({**n, "naver": None})
                continue
            out.append({**n, "naver": parse(n.get("ko") or n["name"], text_of(path))})
        json.dump(out, open(os.path.join(BASE, "data", "cj-enriched.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        miss = [o["name"] for o in out if not (o["naver"] or {}).get("addr")]
        print("total", len(out), "no addr", len(miss))
        print(miss[:20])
        for o in out[:5]:
            print(o["name"], o["naver"])


if __name__ == "__main__":
    main()
