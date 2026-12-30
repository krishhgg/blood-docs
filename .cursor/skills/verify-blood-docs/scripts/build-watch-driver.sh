#!/usr/bin/env bash
# Build the watch driver in a throwaway copy of the workspace, so the repository gains no entry point.
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: build-watch-driver.sh OUTPUT" >&2
  exit 2
fi

skill="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
root="$(cd -- "${skill}/../../.." && pwd)"
mkdir -p -- "$(dirname -- "$1")"
output="$(cd -- "$(dirname -- "$1")" && pwd)/$(basename -- "$1")"
stage="$(mktemp -d "${root}/.verify-stage.XXXXXX")"
trap 'rm -rf -- "${stage}"' EXIT

"${skill}/scripts/verify-blood-docs.sh" stage "${stage}"
rm -f -- "${stage}"/pkg/cli/src/*_tests.blood
# The staged bench package needs an entry point before the workspace can load.
mkdir -p "${stage}/pkg/bench/src"
printf 'namespace bdocs.bench\n\npub fn main() -> u8 { 0u8 }\n' > "${stage}/pkg/bench/src/main.blood"
# The driver's `main` takes the place of the last function in main.blood.
sed -i.bak '/^pub fn main() -> u8 {$/,$d' "${stage}/pkg/cli/src/main.blood"
rm -- "${stage}/pkg/cli/src/main.blood.bak"
# The driver connects many times in a row, which nothing else may do from outside.
sed -i.bak 's/^priv fn Doorbell.connect(/pub fn Doorbell.connect(/' "${stage}/pkg/cli/src/doorbell.blood"
rm -- "${stage}/pkg/cli/src/doorbell.blood.bak"
cp "${skill}/fixtures/watch_driver.blood" "${stage}/pkg/cli/src/"
(cd -- "${stage}" && "${BLOOD_BIN:-blood}" build bdocs.cli.main -o ./watch-driver --release)
mv -f -- "${stage}/watch-driver" "${output}"
