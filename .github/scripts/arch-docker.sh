#!/usr/bin/env bash
set -euo pipefail

_mode="${_mode:?}"
_final="${_final:-false}"
_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$_root"

rm -f .github/build-status

docker run --rm \
    -v "$_root:/repo" \
    -w /repo \
    -e "ARCH=${ARCH:-x86_64}" \
    -e "HOST_UID=$(id -u)" \
    -e "HOST_GID=$(id -g)" \
    -e "CI_MODE=$_mode" \
    -e "FINAL_PART=$_final" \
    -e "BUILD_TIMEOUT=${BUILD_TIMEOUT:-15300}" \
    archlinux:base-devel \
    bash /repo/.github/scripts/arch-container-init.sh

if [ "$_mode" = build ]; then
    echo "status=$(cat .github/build-status)" >> "$GITHUB_OUTPUT"
fi
