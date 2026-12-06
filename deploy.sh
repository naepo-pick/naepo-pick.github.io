#!/usr/bin/env bash
# 내포픽을 GitHub 조직 저장소(naepo-pick/naepo-pick.github.io)에 올린다.
# 사용법: ./deploy.sh
set -euo pipefail

cd "$(dirname "$0")"
REMOTE="${REMOTE:-https://github.com/naepo-pick/naepo-pick.github.io.git}"

echo "▸ 데이터 검사"
python3 scripts/check_site.py

echo "▸ git 준비"
[ -d .git ] || git init -b main
git config user.name "naepo-pick"
git config user.email "noreply@naepo-pick.github.io"
git add -A
git commit -m "내포픽: 내포신도시 생활정보·주유소·버스·소식 사이트" || true
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE"

echo "▸ 푸시"
git push -u origin main
echo "▸ 끝. https://naepo-pick.github.io/ (Pages 반영까지 1~2분)"
