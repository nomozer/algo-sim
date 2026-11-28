#!/usr/bin/env bash
# One Linux acceptance arm in a fresh container (evaluation tooling). usage:
#   run_linux_arm.sh <label> <cpus> <threads> <env-file> [extra docker args...] -- [harness args...]
# The container has NO network (--network none); models, scripts, harness, oracle and inputs are mounted read-only.
set -euo pipefail
label=$1; cpus=$2; threads=$3; envfile=$4; shift 4
docker_extra=(); while [ $# -gt 0 ] && [ "$1" != "--" ]; do docker_extra+=("$1"); shift; done; [ "${1:-}" = "--" ] && shift
here=$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd); run=$(dirname "$here"); wt=$(cd "$run/../../../../.." && pwd -W 2>/dev/null || pwd)
models="${AXO_MODEL1_DIR:-$LOCALAPPDATA/axo-slm/models/qwen3-0.6b-axo-v9-q4_k_m}"
mkdir -p "$run/results/linux"
name="wt3-p13-$label"
docker rm -f "$name" >/dev/null 2>&1 || true
admin_pw=$(od -An -tx1 -N12 /dev/urandom | tr -d " \n")
MSYS_NO_PATHCONV=1 docker run --name "$name" --network none --cpus="$cpus" --memory=4g \
  --env-file "$envfile" -e LOCAL_SLM_THREADS="$threads" \
  -e PYTHONPATH=/netguard:/app -e AXO_NETGUARD_LOG=/tmp/netguard.jsonl -e DATABASE_URL=sqlite:////tmp/axo.db \
  -e ADMIN_USERNAME=admin -e ADMIN_EMAIL=linux-acceptance@example.invalid -e ADMIN_PASSWORD=$admin_pw \
  -v "$models":/models:ro -v "$wt/backend/scripts":/app/scripts:ro -v "$here":/harness:ro \
  -v "$wt/docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/tools/netguard":/netguard:ro \
  -v "$wt/docs/evaluation/geometry/harness/live-acceptance":/oracle:ro \
  -v "$wt/docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/inputs":/inputs:ro \
  -v "$run/results/linux":/out \
  "${docker_extra[@]}" --entrypoint python wt3-p13-backend:model1 /harness/linux_runtime_acceptance.py \
  --manifest /inputs/ip3_manifest.json --oracle /oracle/scene_oracle.py --out "/out/$label.json" --label "$label" "$@"
docker rm -f "$name" >/dev/null 2>&1 || true
