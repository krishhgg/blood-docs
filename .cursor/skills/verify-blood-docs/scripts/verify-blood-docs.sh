#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../../.." && pwd)"

BLOOD_BIN="${BLOOD_BIN:-blood}"
RUN_ID="${RUN_ID:-default}"

if [[ ! "${RUN_ID}" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "error: RUN_ID must match ^[A-Za-z0-9._-]+$, got '${RUN_ID}'" >&2
  exit 2
fi

SCRATCH_DIR="/tmp/blood-docs-verify-scratch-${RUN_ID}"
BIN_DIR="${SCRATCH_DIR}/bin"
EVIDENCE_DIR="/tmp/blood-docs-verify-evidence-${RUN_ID}"
STAGE_DIR=""

cleanup_stage() {
  if [[ -n "${STAGE_DIR:-}" && -d "${STAGE_DIR}" ]]; then
    rm -rf "${STAGE_DIR}"
    STAGE_DIR=""
  fi
}

trap cleanup_stage EXIT

usage() {
  cat <<'EOF'
Usage: verify-blood-docs.sh <command> [args...]

Commands:
  launch                                     Build release blood-docs and bdocs-bench into scratch dir
  doctor                                     Read-only health check on built binaries
  drive [--expect-exit N] <label> -- <cmd..> Run command from scratch dir and capture proof artifacts
  stage <dir>                                Copy the workspace into <dir>, leaving bench sources out
  cleanup                                    Remove scratch dir while preserving evidence dir

Environment:
  RUN_ID     Per-run isolation identifier (default: default)
  BLOOD_BIN  Blood CLI executable or wrapper (default: blood)
EOF
}

cmd_launch() {
  mkdir -p "${BIN_DIR}" "${EVIDENCE_DIR}"

  STAGE_DIR="$(mktemp -d "${REPO_ROOT}/.verify-stage.XXXXXX")"

  local stage_rel
  stage_rel="$(basename -- "${STAGE_DIR}")"

  (
    cd -- "${REPO_ROOT}"
    "${BLOOD_BIN}" build bdocs.cli.main -o "./${stage_rel}/blood-docs" --release
    "${BLOOD_BIN}" build bdocs.bench.main -o "./${stage_rel}/bdocs-bench" --release
  )

  mv -f "${STAGE_DIR}/blood-docs" "${BIN_DIR}/blood-docs"
  mv -f "${STAGE_DIR}/bdocs-bench" "${BIN_DIR}/bdocs-bench"
  chmod +x "${BIN_DIR}/blood-docs" "${BIN_DIR}/bdocs-bench"
  cleanup_stage

  cat >"${SCRATCH_DIR}/run.env" <<EOF
RUN_ID=${RUN_ID}
SCRATCH_DIR=${SCRATCH_DIR}
BIN_DIR=${BIN_DIR}
EVIDENCE_DIR=${EVIDENCE_DIR}
EOF

  echo "ok: launched verify-blood-docs (RUN_ID=${RUN_ID})"
  echo "  bin_dir: ${BIN_DIR}"
  echo "  evidence_dir: ${EVIDENCE_DIR}"
}

# Copy every member listed in workspace.blood. Callers supply their own entry
# point in pkg/bench/src, so only the bench manifest is copied.
cmd_stage() {
  if [[ $# -ne 1 || ! -d "${1:-}" ]]; then
    echo "error: stage requires one existing directory" >&2
    exit 2
  fi

  local dest="$1" members member
  members="$(sed 's|//.*||' "${REPO_ROOT}/workspace.blood" | tr '\n' ' ' \
    | sed -n 's/.*members:[[:space:]]*\[\([^]]*\)\].*/\1/p' \
    | tr '"' '\n' | sed -n 'n;p')"
  if [[ $'\n'"${members}"$'\n' != *$'\npkg/bench\n'* ]]; then
    echo "error: no pkg/bench member found in workspace.blood" >&2
    exit 1
  fi

  cp "${REPO_ROOT}/workspace.blood" "${REPO_ROOT}/package.lock" "${dest}/"
  while IFS= read -r member; do
    # A glob is not expanded. It fails here instead of being skipped.
    if [[ "${member}" == /* || "${member}" == *..* || ! -f "${REPO_ROOT}/${member}/package.blood" ]]; then
      echo "error: cannot stage workspace member '${member}'" >&2
      exit 1
    fi
    mkdir -p "${dest}/${member}"
    if [[ "${member}" == "pkg/bench" ]]; then
      mkdir -p "${dest}/${member}/src"
      cp "${REPO_ROOT}/${member}/package.blood" "${dest}/${member}/"
    else
      cp -R "${REPO_ROOT}/${member}/." "${dest}/${member}/"
    fi
  done <<<"${members}"
}

cmd_doctor() {
  local cli_bin="${BIN_DIR}/blood-docs"
  local bench_bin="${BIN_DIR}/bdocs-bench"

  if [[ ! -x "${cli_bin}" ]]; then
    echo "error: missing or non-executable binary: ${cli_bin} (run 'launch' first)" >&2
    exit 1
  fi
  if [[ ! -x "${bench_bin}" ]]; then
    echo "error: missing or non-executable binary: ${bench_bin} (run 'launch' first)" >&2
    exit 1
  fi

  local ver_out cli_help bench_help
  ver_out="$(cd -- "${SCRATCH_DIR}" && "${cli_bin}" --version)"
  if ! printf '%s\n' "${ver_out}" | grep -Eq '^blood-docs [0-9]+\.[0-9]+\.[0-9]+'; then
    echo "error: unexpected blood-docs --version output: ${ver_out}" >&2
    exit 1
  fi

  cli_help="$(cd -- "${SCRATCH_DIR}" && "${cli_bin}" --help)"
  if ! printf '%s\n' "${cli_help}" | grep -Fq 'Usage: blood-docs'; then
    echo "error: unexpected blood-docs --help output" >&2
    exit 1
  fi

  bench_help="$(cd -- "${SCRATCH_DIR}" && "${bench_bin}" --help)"
  if ! printf '%s\n' "${bench_help}" | grep -Fq 'Usage: bdocs-bench'; then
    echo "error: unexpected bdocs-bench --help output" >&2
    exit 1
  fi

  echo "ok: doctor passed (RUN_ID=${RUN_ID})"
  echo "  blood-docs: ${ver_out}"
  echo "  bdocs-bench: ready (${bench_bin})"
  echo "  evidence_dir: ${EVIDENCE_DIR}"
}

cmd_drive() {
  local expect_exit="0"
  if [[ $# -ge 2 && "$1" == "--expect-exit" ]]; then
    expect_exit="$2"
    shift 2
  fi

  if [[ ! "${expect_exit}" =~ ^[0-9]+$ ]]; then
    echo "error: --expect-exit expects a non-negative integer, got '${expect_exit}'" >&2
    exit 2
  fi

  if [[ $# -lt 3 ]]; then
    echo "error: drive requires '<label> -- <cmd...>'" >&2
    exit 2
  fi

  local label="$1"
  shift
  if [[ ! "${label}" =~ ^[A-Za-z0-9._-]+$ ]]; then
    echo "error: label must match ^[A-Za-z0-9._-]+$, got '${label}'" >&2
    exit 2
  fi

  if [[ "$1" != "--" ]]; then
    echo "error: expected '--' before command in drive" >&2
    exit 2
  fi
  shift

  if [[ $# -lt 1 ]]; then
    echo "error: drive command cannot be empty" >&2
    exit 2
  fi

  if [[ ! -d "${BIN_DIR}" ]]; then
    echo "error: scratch bin dir missing: ${BIN_DIR} (run 'launch' first)" >&2
    exit 1
  fi
  mkdir -p "${EVIDENCE_DIR}"

  local cmd_file="${EVIDENCE_DIR}/${label}.cmd"
  local out_file="${EVIDENCE_DIR}/${label}.stdout"
  local err_file="${EVIDENCE_DIR}/${label}.stderr"
  local exit_file="${EVIDENCE_DIR}/${label}.exit"
  local summary_file="${EVIDENCE_DIR}/${label}.summary.txt"

  printf '%q ' "$@" >"${cmd_file}"
  printf '\n' >>"${cmd_file}"

  local actual_exit=0
  set +e
  (
    cd -- "${SCRATCH_DIR}"
    export PATH="${BIN_DIR}:${PATH}"
    export BDOCS_BIN="${BIN_DIR}/blood-docs"
    export BDOCS_BENCH_BIN="${BIN_DIR}/bdocs-bench"
    "$@"
  ) >"${out_file}" 2>"${err_file}"
  actual_exit=$?
  set -e

  printf '%s\n' "${actual_exit}" >"${exit_file}"

  {
    echo "label: ${label}"
    echo "timestamp_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "command: $(cat -- "${cmd_file}")"
    echo "expected_exit: ${expect_exit}"
    echo "actual_exit: ${actual_exit}"
    echo "--- stdout ---"
    cat -- "${out_file}"
    echo "--- stderr ---"
    cat -- "${err_file}"
  } >"${summary_file}"

  echo "drive[${label}]: exit=${actual_exit} (expected=${expect_exit}) evidence=${summary_file}"

  if [[ "${actual_exit}" -ne "${expect_exit}" ]]; then
    echo "error: drive[${label}] exited with ${actual_exit}, expected ${expect_exit}" >&2
    cat -- "${summary_file}" >&2
    exit 1
  fi
}

cmd_cleanup() {
  if [[ -d "${SCRATCH_DIR}" ]]; then
    rm -rf "${SCRATCH_DIR}"
  fi
  local preserved_count=0
  if [[ -d "${EVIDENCE_DIR}" ]]; then
    preserved_count="$(find "${EVIDENCE_DIR}" -maxdepth 1 -type f | wc -l | tr -d ' ')"
  fi
  echo "ok: cleaned scratch dir ${SCRATCH_DIR}"
  echo "ok: preserved evidence dir ${EVIDENCE_DIR} (${preserved_count} files)"
}

if [[ $# -lt 1 ]]; then
  usage >&2
  exit 2
fi

subcmd="$1"
shift

case "${subcmd}" in
  launch)
    cmd_launch "$@"
    ;;
  doctor)
    cmd_doctor "$@"
    ;;
  drive)
    cmd_drive "$@"
    ;;
  stage)
    cmd_stage "$@"
    ;;
  cleanup)
    cmd_cleanup "$@"
    ;;
  -h|--help|help)
    usage
    ;;
  *)
    echo "error: unknown subcommand '${subcmd}'" >&2
    usage >&2
    exit 2
    ;;
esac
