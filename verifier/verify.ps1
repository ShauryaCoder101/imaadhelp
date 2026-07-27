# Local (Windows/Docker Desktop) equivalent of verify.sh.
# Run from the repo root:  powershell -File verifier\verify.ps1
$ErrorActionPreference = 'Continue'
$image = 'abi-task-image'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host '==> build'
docker build --platform linux/amd64 -t $image .
if ($LASTEXITCODE -ne 0) {
    Write-Host 'RESULT: FAIL (build failed)'
    exit 1
}

Write-Host '==> validate'
docker run --rm -v "${here}\run_validation.py:/app/run_validation.py:ro" $image python /app/run_validation.py
$status = $LASTEXITCODE

if ($status -eq 0) { Write-Host 'RESULT: PASS' }
else { Write-Host "RESULT: FAIL (validation exited $status)" }
exit $status
