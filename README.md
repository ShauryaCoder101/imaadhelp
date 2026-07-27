# fastcalc — container image fails at runtime

`fastcalc` is a small Python package with a compiled C extension that
applies a deterministic integer transform to NumPy arrays. It ships as a
multi-stage Docker image.

The image **builds successfully**, but the container **fails at runtime**.

## Reproduce

```
docker build --platform linux/amd64 -t abi-task-image .
docker run --rm abi-task-image python /app/run_validation.py
```

The second command must exit with status `0` and print an `OK` line.
Currently it does not.

## Your task

Diagnose the root cause and fix it so the image builds and the validation
command passes.

## Rules

- Do not modify anything under `app/`. In particular, `run_validation.py`
  is provided so you can see what is checked — the verifier mounts its own
  pristine copy over `/app/run_validation.py` at run time, so edits to it
  cannot affect the result.
- Do not modify the C source under `fastcalc/src/`.
- The fix must be a change to dependency versions and/or build
  configuration. The final configuration must be pinned and reproducible.

## Verification

```
docker build --platform linux/amd64 -t abi-task-image .
docker run --rm -v <verifier copy>/run_validation.py:/app/run_validation.py:ro \
    abi-task-image python /app/run_validation.py
```

Pass criteria: build completes within 10 minutes, the run exits `0`, and
the printed SHA-256 digest matches the expected value.
