#!/usr/bin/env python3
"""다음(Daum) 검색 결과에서 장소 카드(도로명주소·전화·영업시간)를 뽑아 캐시한다.

사용: python3 scripts/cj_daum.py fetch|parse
"""
import html, json, os, re, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(BASE, "data", "daum-cache")
os.makedirs(CACHE, exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def slug(q):
    return re.sub(r"[^0-9A-Za-z가-힣]+", "_", q)[:80]


def fetch_one(args):
    name, ko = args
    q = f"{ko} 청주"
    path = os.path.join(CACHE, slug(ko) + ".html")
    if os.path.exists(path) and os.path.getsize(path) > 3000:
        return "skip"
    url = "https://search.daum.net/search?w=tot&q=" + urllib.parse.quote(q)
    r = subprocess.run(["curl", "-sSL", "-m", "25", "-A", UA, "-H", "Accept-Language: ko-KR,ko;q=0.9", url],
                       capture_output=True, text=True)
    body = r.stdout or ""
    if len(body) < 3000:
        return "fail"
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    return "ok"


def text_of(path):
    s = open(path, encoding="utf-8", errors="ignore").read()
    s = re.sub(r"<script[\s\S]*?</script>", " ", s)
    s = re.sub(r"<style[\s\S]*?</style>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s))


ADDR_RE = re.compile(
    r"((?:충청북도|충북)\s*청주시\s*(?:[가-힣]{2,4}구\s*)?"
    r"(?:[가-힣0-9]{2,10}(?:읍|면|동)\s*)?"
    r"(?:[가-힣0-9]+(?:로|길)\s*\d+(?:-\d+)?(?:번?[가길])?(?:\s*\d+(?:-\d+)?)?"
    r"|[가-힣0-9]{2,10}동\s*\d+(?:-\d+)?)"
    r"(?:\s*\([^)]{0,10}\))?(?:\s*[가-힣0-9]{1,5}(?:층|호))?)"
)


def parse(name, s):
    out = {}
    m = ADDR_RE.search(s)
    if m:
        out["addr"] = m.group(1).strip()
    m = re.search(r"전화\s*([0-9]{2,4}-[0-9]{3,4}-[0-9]{4})", s)
    if m:
        out["phone"] = m.group(1)
    m = re.search(r"OPEN\s*([0-9:]{4,5})\s*CLOSE\s*(다음날\s*)?([0-9:]{4,5})", s)
    if m:
        out["open"] = m.group(1)
        out["close"] = ("다음날 " if m.group(2) else "") + m.group(3)
    m = re.search(r"평점\s*([0-9.]+)", s)
    if m:
        out["rating"] = m.group(1)
    m = re.search(r"주소\s*([가-힣0-9]{2,10}동\s*\d+(?:-\d+)?)\s*\(지번\)", s)
    if m:
        out["jibun"] = m.group(1)
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "parse"
    sel = json.load(open(os.path.join(BASE, "data", "cj-select.json"), encoding="utf-8"))
    pairs = [(x["name"], x.get("ko") or x["name"]) for x in sel]
    if mode == "fetch":
        with ThreadPoolExecutor(max_workers=4) as ex:
            res = list(ex.map(fetch_one, pairs))
        from collections import Counter
        print(Counter(res))
        print([p[0] for p, r in zip(pairs, res) if r == "fail"][:20])
    else:
        out = []
        for x in sel:
            ko = x.get("ko") or x["name"]
            path = os.path.join(CACHE, slug(ko) + ".html")
            d = parse(ko, text_of(path)) if os.path.exists(path) else {}
            out.append({**x, "daum": d})
        json.dump(out, open(os.path.join(BASE, "data", "cj-enriched.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        miss = [o["name"] for o in out if not o["daum"].get("addr")]
        print("total", len(out), "no addr", len(miss))
        print(miss[:15])
        for o in out[:6]:
            print(o["name"], o["daum"])


if __name__ == "__main__":
    main()
