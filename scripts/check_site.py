#!/usr/bin/env python3
"""내포픽 정적 검사: 데이터 형식, 중복 id, 좌표 범위, 청주 잔여 흔적."""
import json, os, re, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []

CATS = ("food", "cafe", "bar", "medical", "pharmacy", "mart", "life")
REGIONS = ("naepo", "hongseong", "yesan")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
# 내포신도시(홍북읍·삽교읍) + 홍성읍·예산읍 생활권 대략 경계
LAT = (36.45, 36.85)
LNG = (126.40, 126.95)


def load(name):
    with open(os.path.join(BASE, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def need(*names):
    for n in names:
        if not os.path.exists(os.path.join(BASE, "data", n + ".json")):
            errors.append(f"data/{n}.json 없음")


need("places", "meta", "gas", "bus", "news", "deals", "festivals", "outing", "benefits", "ev", "h2")
if errors:
    for e in errors:
        print("❌", e)
    sys.exit(1)

places = load("places")["items"]
meta = load("meta")
gas = load("gas")
bus = load("bus")
news = load("news")["items"]

ids = set()
for p in places:
    for k in ("id", "name", "cat", "region", "addr", "lat", "lng"):
        if not p.get(k):
            errors.append(f"{p.get('name', '?')}: {k} 없음")
    if p["id"] in ids:
        errors.append(f"중복 id: {p['id']}")
    ids.add(p["id"])
    if p["cat"] not in CATS:
        errors.append(f"{p['name']}: 알 수 없는 cat {p['cat']}")
    if p["region"] not in REGIONS:
        errors.append(f"{p['name']}: 알 수 없는 region {p['region']}")
    if not ("홍성" in p["addr"] or "예산" in p["addr"]):
        errors.append(f"{p['name']}: 주소가 홍성·예산 밖 {p['addr']}")
    if p["cat"] in ("food", "cafe", "bar") and not p.get("phone"):
        errors.append(f"{p['name']}: 식당·카페·술집은 전화번호 필요")
    if not (LAT[0] <= p["lat"] <= LAT[1] and LNG[0] <= p["lng"] <= LNG[1]):
        errors.append(f"{p['name']}: 좌표가 권역 밖 ({p['lat']}, {p['lng']})")
    h = p.get("hours")
    if h:
        if set(h) != set(DAYS):
            errors.append(f"{p['name']}: 요일 키가 7개가 아님")
        for d, v in h.items():
            if v and (len(v) not in (2, 4) or not all(re.fullmatch(r"\d{2}:\d{2}", x) for x in v)):
                errors.append(f"{p['name']}: {d} 시간 형식 오류 {v}")
    r = p.get("rating")
    if r is not None:
        if p.get("ratingSource") != "kakao":
            errors.append(f"{p['name']}: 별점 출처가 kakao 가 아님")
        if not (0 < r <= 5):
            errors.append(f"{p['name']}: 별점 범위 오류 {r}")

if meta.get("placeCount") != len(places):
    errors.append(f"meta.placeCount({meta.get('placeCount')}) != places({len(places)})")
if meta.get("siteName") != "내포픽":
    errors.append("meta.siteName 이 내포픽이 아님")

# ── 주유소·충전소 ──
prod_keys = {p["key"] for p in gas.get("products", [])}
if prod_keys != {"gasoline", "diesel", "premium", "lpg"}:
    errors.append(f"gas.products 유종 키 오류: {sorted(prod_keys)}")
gu_keys = {g["key"] for g in gas.get("gus", [])}
if gu_keys != {"hongseong", "yesan"}:
    errors.append(f"gas.gus 키 오류: {sorted(gu_keys)}")
gids = set()
for g in gas.get("items", []):
    name = g.get("name", "?")
    for k in ("id", "name", "addr", "guKey", "brand"):
        if not g.get(k):
            errors.append(f"주유소 {name}: {k} 없음")
    if g.get("id") in gids:
        errors.append(f"주유소 id 중복: {g.get('id')}")
    gids.add(g.get("id"))
    if g.get("guKey") not in gu_keys:
        errors.append(f"주유소 {name}: guKey {g.get('guKey')} 오류")
    if not g.get("prices"):
        errors.append(f"주유소 {name}: 가격 없음")
    for pk, pv in (g.get("prices") or {}).items():
        if pk not in prod_keys:
            errors.append(f"주유소 {name}: 알 수 없는 유종 {pk}")
        elif not isinstance(pv, int) or not (500 <= pv <= 4000):
            errors.append(f"주유소 {name}: {pk} 가격 이상 {pv}")
    lat, lng = g.get("lat"), g.get("lng")
    if lat and lng and not (LAT[0] <= lat <= LAT[1] and LNG[0] <= lng <= LNG[1]):
        errors.append(f"주유소 {name}: 좌표가 권역 밖({lat}, {lng})")
if gas.get("counts", {}).get("total") != len(gas.get("items", [])):
    errors.append("gas.counts.total 과 items 수가 다름")

# ── 버스 ──
for key in ("updated", "source", "quickLinks", "groups", "items", "tips"):
    if not bus.get(key):
        errors.append(f"bus.{key} 없음")
for l in bus.get("quickLinks", []):
    if not str(l.get("url", "")).startswith("http"):
        errors.append(f"bus.quickLinks {l.get('label')}: url 오류")
groups = {g["key"] for g in bus.get("groups", [])}
for b in bus.get("items", []):
    for k in ("no", "name", "from", "to", "group"):
        if not b.get(k):
            errors.append(f"버스 {b.get('no', '?')}: {k} 없음")
    if b.get("group") not in groups:
        errors.append(f"버스 {b.get('no')}: group {b.get('group')} 오류")

# ── 소식·청약 ──
nids = set()
for n in news:
    if n.get("id") in nids:
        errors.append(f"소식 중복 id: {n.get('id')}")
    nids.add(n.get("id"))
    if len(n.get("summary", "")) < 80:
        errors.append(f"소식 {n.get('title')}: 내용이 너무 짧음")
    if not str(n.get("link", "")).startswith("http"):
        errors.append(f"소식 {n.get('title')}: 출처 링크 없음")
cy = [n for n in news if n.get("kind")]
for n in cy:
    for k in ("region", "scale", "schedule"):
        if not n.get(k):
            errors.append(f"청약 소식 {n.get('title')}: {k} 없음")
if len(cy) < 2:
    errors.append(f"청약·분양 소식이 {len(cy)}건 (최소 2건 필요)")

# ── 청주 잔여 흔적 ──
site_files = ["index.html", "manifest.json", "robots.txt", "sitemap.xml", "js/app.js", "css/style.css"]
for f in site_files:
    path = os.path.join(BASE, f)
    s = open(path, encoding="utf-8").read()
    for bad in ("청주", "cheongju", "상당구", "서원구", "흥덕구", "청원구", "춘장"):
        if bad in s:
            errors.append(f"{f}: 청주 흔적 '{bad}' 남음")
if "청주" in json.dumps(meta, ensure_ascii=False):
    errors.append("meta.json 에 청주 문구 남음")

html = open(os.path.join(BASE, "index.html"), encoding="utf-8").read()
if "naepo-pick.github.io" not in html:
    errors.append("index.html 에 내포픽 주소가 없음")
if "docs.google.com/forms" in html:
    errors.append("index.html 에 청주픽 제보 폼이 남음")
if 'name="naver-site-verification"' in html:
    warnings.append("index.html 에 청주픽 네이버 인증 태그가 남음")

print(f"장소 {len(places)}곳 · 주유소 {len(gas.get('items', []))}곳 · 버스 {len(bus.get('items', []))}개 · 소식 {len(news)}건(청약 {len(cy)})")
for w in warnings[:10]:
    print("⚠️", w)
if errors:
    for e in errors[:40]:
        print("❌", e)
    print(f"실패 {len(errors)}건")
    sys.exit(1)
print("✅ OK")
