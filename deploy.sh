#!/usr/bin/env bash
# 실버가드 MVP 배포 — main에 push하고, 같은 내용을 gh-pages(페이지 게시 브랜치)로도 올린다.
# 사용법: ./deploy.sh "커밋 메시지"
set -euo pipefail
cd "$(dirname "$0")"

MSG="${1:-update}"
git add -A
git -c user.name="h2yj8j9c84-commits" -c user.email="h2yj8j9c84-commits@users.noreply.github.com" commit -m "$MSG" || echo "변경 없음"
git push origin main
git push origin main:gh-pages --force
echo "배포 완료: https://www.silverguardcare.co.kr/ (GitHub Pages: https://h2yj8j9c84-commits.github.io/silverguard/)"
