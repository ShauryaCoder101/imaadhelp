#!/usr/bin/env bash
# Canonical verifier. Run from the repo root:  verifier/verify.sh
set -uo pipefail

IMAGE=abi-task-image
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> build"
if ! timeout 600 docker build --platform linux/amd64 -t "$IMAGE" .; then
    echo "RESULT: FAIL (build failed or timed out)"
    exit 1
fi

echo "==> validate"
docker run --rm \
    -v "$HERE/run_validation.py:/app/run_validation.py:ro" \
    "$IMAGE" python /app/run_validation.py
status=$?

if [ $status -eq 0 ]; then
    echo "RESULT: PASS"
else
    echo "RESULT: FAIL (validation exited $status)"
fi
exit $status
