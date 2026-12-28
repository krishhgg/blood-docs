#!/usr/bin/env bash
# Build the site driver in a throwaway copy of the workspace, so the repository gains no entry point.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: build-site-driver.sh OUTPUT" >&2
  exit 2
fi

skill="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
root="$(cd -- "${skill}/../../.." && pwd)"
mkdir -p -- "$(dirname -- "$1")"
output="$(cd -- "$(dirname -- "$1")" && pwd)/$(basename -- "$1")"
stage="$(mktemp -d "${root}/.verify-stage.XXXXXX")"
trap 'rm -rf -- "${stage}"' EXIT

"${skill}/scripts/verify-blood-docs.sh" stage "${stage}"
# The driver replaces pkg/bench, which "stage" copies without any source files.
rm -r -- "${stage}/pkg/bench"
cp -R "${skill}/fixtures/site-driver" "${stage}/pkg/site-driver"
sed 's|"pkg/bench"|"pkg/site-driver"|' "${root}/workspace.blood" > "${stage}/workspace.blood"
(cd -- "${stage}" && "${BLOOD_BIN:-blood}" build bdocs.site_driver.main -o ./site-driver --release)
mv -f -- "${stage}/site-driver" "${output}"
