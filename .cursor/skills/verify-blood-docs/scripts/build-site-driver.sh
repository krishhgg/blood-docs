#!/usr/bin/env bash
# Build site-driver, or the site-bench benchmark, in a throwaway copy of the workspace, so the repository gains no entry point.
set -euo pipefail

program="${2:-site-driver}"
if [[ $# -lt 1 || $# -gt 2 || ! "${program}" =~ ^site-(driver|bench)$ ]]; then
  echo "usage: build-site-driver.sh OUTPUT [site-driver|site-bench]" >&2
  exit 2
fi

skill="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
root="$(cd -- "${skill}/../../.." && pwd)"
mkdir -p -- "$(dirname -- "$1")"
output="$(cd -- "$(dirname -- "$1")" && pwd)/$(basename -- "$1")"
stage="$(mktemp -d "${root}/.verify-stage.XXXXXX")"
trap 'rm -rf -- "${stage}"' EXIT

"${skill}/scripts/verify-blood-docs.sh" stage "${stage}"
# The program replaces pkg/bench, which "stage" copies without any source files.
rm -r -- "${stage}/pkg/bench"
cp -R "${skill}/fixtures/${program}" "${stage}/pkg/${program}"
sed "s|\"pkg/bench\"|\"pkg/${program}\"|" "${root}/workspace.blood" > "${stage}/workspace.blood"
(cd -- "${stage}" && "${BLOOD_BIN:-blood}" build "bdocs.${program//-/_}.main" -o ./program --release)
mv -f -- "${stage}/program" "${output}"
