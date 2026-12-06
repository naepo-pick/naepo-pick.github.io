#!/usr/bin/env bash
# 청주 톡톡을 GitHub 조직 저장소(cheongju-pick/cheongju-pick.github.io)에 올린다.
# 사용법: ./deploy.sh
set -euo pipefail

cd "$(dirname "$0")"
REMOTE="${REMOTE:-https://github.com/cheongju-pick/cheongju-pick.github.io.git}"

echo "▸ 데이터 검사"
python3 scripts/check_site.py

echo "▸ git 준비"
[ -d .git ] || git init -b main
git config user.name "cheongju-pick"
git config user.email "cheongju-pick@users.noreply.github.com"
git add -A
git commit -m "청주 톡톡: 청주 전역 생활정보·나들이·버스·특가 사이트" || true
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE"

echo "▸ 푸시"
git push -u origin main
echo "▸ 끝. https://cheongju-pick.github.io/ (Pages 반영까지 1~2분)"
