# 내포픽 (naepo-pick)

충남 내포신도시(홍성군 홍북읍·예산군 삽교읍)와 홍성읍·예산읍 생활권을 한 화면에 모은 정적 생활정보 사이트입니다.
주소: https://naepo-pick.github.io/

## 담긴 것

| 파일 | 내용 | 출처·기준 |
| --- | --- | --- |
| `data/places.json` | 식당 400 · 카페 90 · 술집 19 · 병의원 57 · 약국 61 · 마트 7 · 생활·행정 98 (732곳) | 카카오맵 공개 검색·장소 정보, 2026-12-09 조회(12-11·12-13 보강). 영업시간 663곳, 카카오 별점 501곳 · 구글 별점 269곳 · 네이버 별점 108곳 |
| `data/gas.json` | 주유소·LPG 충전소 126곳(홍성 58·예산 68) | 한국석유공사 오피넷 2026-12-27 02:03 조회 |
| `data/ev.json` · `h2.json` | 전기차 충전소 390곳(충전기 1,886기) · 수소충전소 1곳 | 카카오맵 공개 검색 |
| `data/bus.json` | 내포 순환버스(홍주여객 1001·예산교통 2001), 홍성↔내포 H900 계열, 시외버스 | 충남도청 순환버스 시간표·홍주여객 공지·홍성군 시간표(2026-03-01 시행)·연합뉴스 |
| `data/news.json` | 개발·교통·청약·공연·행사 소식 25건 | 파이낸셜뉴스·노컷뉴스·중도일보·충남내포뉴스·예산문화원·KOPIS 등 2026-12-27 기준(기간이 끝난 공연·행사는 `end` 기준으로 정리) |
| `data/deals.json` | 쿠팡 특가 75건 (2026-12-26 회차) | 청주픽 공개 데이터(전국 공통)를 동기화 |
| `data/festivals.json` · `outing.json` · `benefits.json` | 전국 축제 90건·아이랑 나들이 509곳·할인 58건 | 그대로 사용, 기간이 끝난 항목은 `prune_expired.py`로 정리 |

값은 실제 확인된 것만 넣고, 확인되지 않은 전화번호·별점·가격·시각은 비워 두었습니다.

## 데이터 갱신

```bash
python3 scripts/naepo_collect.py     # 장소 기본 정보 (카카오맵 검색)
python3 scripts/naepo_hours.py       # 영업시간·카카오 별점 보강
python3 scripts/naepo_maps_fill.py   # 빈 전화번호·영업시간 보강 (구글·카카오, 이름·전화·거리 검증)
python3 scripts/fetch_gas_naepo.py   # 오피넷 유가 (홍성군·예산군)
python3 scripts/fetch_deals_naepo.py # 쿠팡 특가 (청주픽 공개 데이터 동기화)
python3 scripts/prune_expired.py     # 기간이 끝난 축제·혜택 정리
python3 scripts/prune_news.py        # 기간(end)이 끝난 공연·행사 소식 정리
python3 scripts/check_site.py        # 정적 검사
./deploy.sh                          # 검사 후 GitHub Pages 푸시
```

### 갱신 방식

GitHub Actions 워크플로는 저장소에 없습니다. 데이터 갱신은 위 스크립트를 직접 실행해 커밋·푸시하는 방식이고,
갱신하면 `data/meta.json`·`index.html` 기준일 문구·`sitemap.xml` `lastmod`·`llms.txt` 의 숫자도 함께 맞춥니다.
`index.html`의 정적 자산(JS·CSS·아이콘) 캐시 문자열은 내용을 바꿀 때 `?v=YYYYMMDD-naepo`로 올립니다.

1. 오피넷 유가 수집 → `data/gas.json`
2. 쿠팡 특가 동기화 → `data/deals.json`
3. 기간이 끝난 축제·혜택·행사 소식 정리 → `data/festivals.json` · `data/benefits.json` · `data/news.json`
4. 정적 검사(`check_site.py`)

### 별점·가게 보강 (2026-12-09 추가)

```bash
python3 scripts/google_all.py run    # 구글 별점 수집(이어서) -> data/rating3/google-all.json
python3 scripts/apply_google_all.py  # 수집값 병합(거리·이름 검증 통과분만)
python3 scripts/naver_all.py run     # 네이버 플레이스 별점 수집(이어서)
python3 scripts/naver_all.py apply   # 병합(기존 값 유지)
python3 scripts/naepo_gap_fill.py --google-hours  # 비어 있는 영업시간·카카오 별점만 보강
python3 scripts/naepo_discover.py    # places.json 에 없는 가게 후보 찾기 -> data/rating3/discover.json
python3 scripts/naepo_append.py --google-phone     # 후보 중 확인된 가게 추가(폐업·전화 없음 제외)
```

## 구조

- `index.html` · `js/app.js` · `css/style.css` — 화면(홈·특가·생활정보·버스·주유소·소식·축제)
- `llms.txt` · `sitemap.xml` · `robots.txt` — 검색·AI 크롤러용 안내 (구조화 데이터 JSON-LD는 `index.html`의 `SEO-LD` 블록)
- `scripts/shoot.py` — 모바일(390px)·PC(1440px) 스크린샷 검증
- GitHub Pages: `main` 브랜치 루트
