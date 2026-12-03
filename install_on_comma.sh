#!/usr/bin/env bash
# Comma 4 최초 1회 설치 스크립트 (SSH 또는 당근웹 터미널에서 실행)
# 설치 후에는 당근웹 [Git Commands] > [git pull] 옆의 [패치 pull] 버튼으로 클릭 한 번에 업데이트됩니다.
set -euo pipefail

PATCH_URL="${CARROT_PATCH_URL:-https://github.com/Golgory/carrot-ioniq5n-patch.git}"
PATCH_DIR="${CARROT_PATCH_DIR:-/data/carrot_patch}"
OPENPILOT_DIR="${OPENPILOT_DIR:-/data/openpilot}"

if [ -d "$PATCH_DIR/.git" ]; then
  git -C "$PATCH_DIR" fetch origin
  git -C "$PATCH_DIR" reset --hard origin/main
else
  git clone "$PATCH_URL" "$PATCH_DIR"
fi

python3 "$PATCH_DIR/apply_patch.py" --repo "$OPENPILOT_DIR" --revert || true
python3 "$PATCH_DIR/apply_patch.py" --repo "$OPENPILOT_DIR" --check
python3 "$PATCH_DIR/apply_patch.py" --repo "$OPENPILOT_DIR"
echo "설치 완료! C++ 파라미터/스키마 반영 및 당근웹 갱신을 위해 장치를 1회 재부팅해주세요."
