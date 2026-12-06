# 내포픽 (naepo-pick)

충남 내포신도시(홍성군 홍북읍·예산군 삽교읍)와 홍성읍·예산읍 생활권을 한 화면에 모은 정적 생활정보 사이트입니다.
주소: https://naepo-pick.github.io/

## 담긴 것

| 파일 | 내용 | 출처·기준 |
| --- | --- | --- |
| `data/places.json` | 식당 364 · 카페 85 · 술집 17 · 병의원 57 · 약국 61 · 마트 7 · 생활·행정 97 (688곳) | 카카오맵 공개 검색·장소 정보, 2026-12-07 조회. 영업시간 609곳, 카카오 별점 460곳 |
| `data/gas.json` | 주유소·LPG 충전소 126곳(홍성 60·예산 66) | 한국석유공사 오피넷 2026-12-07 새벽 조회 |
| `data/ev.json` · `h2.json` | 전기차 충전소 83곳 · 수소충전소 1곳 | 카카오맵 공개 검색 |
| `data/bus.json` | 내포 순환버스(홍주여객 1001·예산교통 2001), 홍성↔내포 H900 계열, 시외버스 | 충남도청 순환버스 시간표·홍주여객 공지·홍성군 시간표(2026-03-01 시행)·연합뉴스 |
| `data/news.json` | 개발·교통·청약 소식 8건 | 중도일보·이코노미스트·매일일보·이데일리·연합뉴스·한국경제TV·충남내포뉴스 |
| `data/deals.json` · `festivals.json` · `outing.json` · `benefits.json` | 전국 공통 쿠팡 특가·축제·아이랑 나들이·할인 | 그대로 사용 |

값은 실제 확인된 것만 넣고, 확인되지 않은 전화번호·별점·가격·시각은 비워 두었습니다.

## 데이터 갱신

```bash
python3 scripts/naepo_collect.py     # 장소 기본 정보 (카카오맵 검색)
python3 scripts/naepo_hours.py       # 영업시간·카카오 별점 보강
python3 scripts/fetch_gas_naepo.py   # 오피넷 유가 (홍성군·예산군)
python3 scripts/check_site.py        # 정적 검사
./deploy.sh                          # 검사 후 GitHub Pages 푸시
```

## 구조

- `index.html` · `js/app.js` · `css/style.css` — 화면(홈·특가·생활정보·버스·주유소·소식·축제)
- `scripts/shoot.py` — 모바일(390px)·PC(1440px) 스크린샷 검증
- GitHub Pages: `main` 브랜치 루트
