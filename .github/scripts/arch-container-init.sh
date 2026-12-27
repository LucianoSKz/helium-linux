#!/usr/bin/env bash
set -euo pipefail

pacman -Syu --noconfirm --needed

if ! getent passwd "$HOST_UID" >/dev/null; then
    useradd -m -u "$HOST_UID" builder
fi
_user="$(getent passwd "$HOST_UID" | cut -d: -f1)"

_srcinfo="$(su - "$_user" -c 'cd /repo && makepkg --printsrcinfo')"
mapfile -t _deps < <(printf '%s\n' "$_srcinfo" | sed -n 's/^[[:space:]]*\(make\)\?depends = //p')
if [ "${#_deps[@]}" -gt 0 ]; then
    pacman -S --noconfirm --needed "${_deps[@]}"
fi

su - "$_user" -c "cd /repo && env ARCH='${ARCH:-x86_64}' CI_MODE='$CI_MODE' FINAL_PART='$FINAL_PART' BUILD_TIMEOUT='$BUILD_TIMEOUT' bash .github/scripts/arch-ci.sh"
