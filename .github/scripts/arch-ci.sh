#!/usr/bin/env bash
set -euo pipefail

_repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$_repo"

. "$_repo/scripts/shared.sh"
setup_environment

_status_file="$_repo/.github/build-status"

case "${CI_MODE:?}" in
prepare)
    fetch_sources false true
    apply_patches
    apply_local_patches
    apply_domsub
    helium_substitution
    helium_apply_translations
    helium_version
    helium_resources
    fetch_pgo_profile true
    write_gn_args
    gn_gen
    ;;
build)
    cd "$_src_dir"
    export SISO_PATH="${_src_dir}/third_party/siso/cipd/siso"
    _timeout="${BUILD_TIMEOUT:-15300}"

    apply_local_patches

    python3 "$_repo/.github/scripts/siso-mtime-rescue.py" \
        --out "${_src_dir}/out/Default" \
        --siso "${SISO_PATH}" \
        --writable "${_src_dir}"

    python3 "$_repo/.github/scripts/siso-deps-rescue.py" \
        --deps "${_src_dir}/out/Default/.siso_deps" \
        --out-dir "${_src_dir}/out/Default"

    set +e
    timeout -k 5m -s INT "${_timeout}s" \
        "${_src_dir}/third_party/depot_tools/autoninja.py" \
        -C out/Default chrome chromedriver
    _rc=$?
    set -e

    if [ "${FINAL_PART:-false}" != true ] && [ "$_rc" -eq 124 ]; then
        echo "Build timed out after ${_timeout}s; continuing in the next part."
        echo running > "$_status_file"
        exit 0
    fi

    if [ "$_rc" -eq 0 ]; then
        if [ -x "${_out_dir}/helium" ] && [ -x "${_out_dir}/chromedriver" ]; then
            echo completed > "$_status_file"
            exit 0
        fi
        echo "Build finished but helium or chromedriver is missing." >&2
        exit 1
    fi

    exit "$_rc"
    ;;
package)
    mkdir -p "$_repo/build"
    touch "$_repo/build/.prebuilt"
    export HELIUM_PREBUILT=1
    makepkg --nodeps --noconfirm
    ;;
*)
    echo "Unknown CI_MODE: ${CI_MODE}" >&2
    exit 1
    ;;
esac
