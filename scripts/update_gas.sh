#!/usr/bin/env bash
# 청주픽 유가만 가볍게 갱신한다. (매일 오전 스케줄용)
#   DRY=1 scripts/update_gas.sh   → 수집·검사까지만, 커밋/푸시 안 함
set -euo pipefail
cd "$(dirname "$0")/.."

echo "▸ 오피넷에서 청주 유가 수집"
python3 scripts/fetch_gas.py

echo "▸ 데이터 검사"
python3 scripts/check_site.py >/dev/null

if [ "${DRY:-0}" = "1" ]; then
  echo "▸ DRY: 커밋/푸시 생략"
  exit 0
fi

git add data/gas.json data/meta.json
if git diff --cached --quiet; then
  echo "▸ 바뀐 가격 없음 (커밋 생략)"
  exit 0
fi
git -c user.name="cheongju-pick" -c user.email="noreply@cheongju-pick.github.io" \
  commit -m "청주픽: 주유소 유가 갱신 $(TZ=Asia/Seoul date +%F)"
git pull --rebase origin main
git push origin main
echo "▸ 끝. https://cheongju-pick.github.io/#/gas (Pages 반영 1~2분)"
