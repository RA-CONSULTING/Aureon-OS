#!/bin/bash
#SBATCH --job-name=aureon-rf-cx
#SBATCH --account=brics.u6aei
#SBATCH --partition=workq
#SBATCH --nodes=1
#SBATCH --gpus=1
#SBATCH --cpus-per-task=18
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --no-requeue
#SBATCH --output=/projects/u6aei/rf-cx-search/logs/%x-%A_%a.out
#SBATCH --error=/projects/u6aei/rf-cx-search/logs/%x-%A_%a.err

# Aureon-OS HNC-DWC C/X-Band Archival RF Falsification Pipeline (Gates G0 and G2-G6)
# One deterministic Breakthrough Listen cadence shard per Slurm array task.

set -euo pipefail
umask 007

: "${RF_REPO:=/projects/u6aei/Aureon-OS}"
: "${RF_VENV:=/projects/u6aei/venvs/rf-bench}"
: "${RF_MANIFEST:?Set RF_MANIFEST to a hnc-rf-cx-survey.manifest.v1 JSON file}"
: "${RF_OUTPUT_ROOT:=/projects/u6aei/rf-cx-search/runs/cx_sweep}"
: "${RF_SHARED_CACHE:=/projects/u6aei/rf-cx-search/cache}"
: "${RF_MAX_FILE_BYTES:=2500000000}"

module load cray-python/3.11.7 || true

export AUREON_ALLOW_SIMULATED_FEED=0
export AUREON_LLM_OFFLINE=1
export AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS=1
export PYTHONHASHSEED=0
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-18}"
export OPENBLAS_NUM_THREADS="${SLURM_CPUS_PER_TASK:-18}"
export PYTHONPATH="${RF_REPO}${PYTHONPATH:+:$PYTHONPATH}"

# Optional uncommitted local secrets file on Lustre (never tracked in git)
if [[ -f "${RF_REPO}/.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source "${RF_REPO}/.env"
    set +a
    # Enforce zero simulation fallback regardless of .env
    export AUREON_ALLOW_SIMULATED_FEED=0
fi

mkdir -p "${RF_OUTPUT_ROOT}" "${RF_SHARED_CACHE}"
cd "${RF_REPO}"

EXTRA_ARGS=()
if [[ -n "${RF_MAX_CADENCES:-}" ]]; then
    EXTRA_ARGS+=(--max-cadences "${RF_MAX_CADENCES}")
fi

echo "[slurm] host=$(hostname) job=${SLURM_JOB_ID:-local} array_task=${SLURM_ARRAY_TASK_ID:-0}"
"${RF_VENV}/bin/python" -m hnc_rf_benchmark.catalog_sharding run-shard \
    --manifest "${RF_MANIFEST}" \
    --shard-index "${SLURM_ARRAY_TASK_ID:-0}" \
    --output-root "${RF_OUTPUT_ROOT}" \
    --shared-cache "${RF_SHARED_CACHE}" \
    --max-file-bytes "${RF_MAX_FILE_BYTES}" \
    "${EXTRA_ARGS[@]}"
