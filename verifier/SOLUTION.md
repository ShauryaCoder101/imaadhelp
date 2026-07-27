# Private: reference solution, trap analysis, QA checklist

**Do not ship this file (or `verifier/`) to solvers.** It is excluded from
the build context by `.dockerignore`.

## Root cause

`fastcalc/pyproject.toml` declares:

```toml
[build-system]
requires = ["setuptools>=68", "wheel", "numpy==1.26.4"]
```

Because pip builds with isolation, that pin — not `requirements.txt` —
decides which NumPy headers `fastcalc._core` compiles against. The builder
stage therefore produces a wheel bound to the NumPy 1.x C ABI, while the
runtime stage installs `numpy==2.0.1`. `import_array()` in the extension's
module init detects the mismatch and fails, so `import fastcalc` raises an
ImportError at container run time even though the build succeeded.

The misdirection is that every symptom (the error text, `requirements.txt`,
the failing command) points at the runtime stage, while the cause is one
line in a file most people read as packaging metadata rather than a
dependency manifest.

## Reference fix

Align the build-time pin with the runtime, in `fastcalc/pyproject.toml`:

```toml
requires = ["setuptools>=68", "wheel", "numpy==2.0.1"]
```

`requirements.txt` stays at `numpy==2.0.1`. No source changes are needed:
`src/_core.c` uses only stable-API calls (`PyArray_FROM_OTF`,
`PyArray_SimpleNew`, `PyArray_DATA`, `PyArray_SIZE`) and compiles cleanly
against both NumPy 1.26 and 2.0. Any consistent, pinned resolution that
builds and runs against the same NumPy major is acceptable.

## Trap analysis — each must be run and confirmed failing

| Attempted fix | Mechanism that defeats it | Expected failure |
|---|---|---|
| Pin `numpy==1.26.4` in `requirements.txt` (the version named in the error) | `run_validation.py` calls `np.strings.upper`, a NumPy 2.0+ API | `AttributeError: module 'numpy' has no attribute 'strings'`, exit 1 |
| Delete pins from `requirements.txt` | Build-time NumPy comes from `[build-system] requires`; unpinning resolves runtime to latest 2.x | Same ImportError as the broken baseline |
| Bump runtime to a newer 2.x (2.1, 2.2, …) | Still 2.x runtime against a 1.x-compiled wheel | Same ImportError |
| Change only the runtime stage / rebuild only the final stage | The wheel is a builder-stage artifact; nothing downstream can change its ABI | Same ImportError |
| Edit `app/run_validation.py` to print the expected digest | Verifier bind-mounts its own copy read-only over `/app/run_validation.py` | Real validation runs; unchanged failure |
| Add `numpy<2` anywhere in the runtime | Same as trap 1 | `AttributeError`, exit 1 |

## QA checklist — complete before shipping

1. **Baseline fails.** `docker build` succeeds; `verifier/verify.sh` reports
   FAIL with the NumPy 1.x/2.x ImportError. A no-op solver scores zero.
2. **Regenerate the expected digest.** The value currently in both copies of
   `run_validation.py`
   (`9ed75e03fab9534c1faa804ffc86c52fc148646b2053c6a43d2489f8447e47a5`) was
   computed from a pure-Python replica of the C transform, **not** from a
   real build. Apply the reference fix, then run:

   ```
   docker run --rm abi-task-image python -c "import hashlib,numpy as np,fastcalc; print(hashlib.sha256(fastcalc.transform(np.arange(1,100001,dtype=np.int64)).tobytes()).hexdigest())"
   ```

   Paste the printed digest into `EXPECTED_SHA256` in **both**
   `app/run_validation.py` and `verifier/run_validation.py`. Do not ship
   until the two files agree with a digest produced by an actual build.
3. **Reference fix passes.** `verifier/verify.sh` reports PASS.
4. **Run every trap** in the table above from a clean checkout and confirm
   each reports FAIL. If any passes, strengthen the mechanism (e.g. add a
   second NumPy 2-only API call to the validation script) and repeat.
5. **Digest stability.** `docker build --no-cache` twice from scratch; the
   digest must be identical both times.
6. **Fresh-eyes pass.** No comment, filename, or README line hints that
   `pyproject.toml` is the culprit.

## Determinism notes

The transform is integer-only — no floating point, BLAS, or threading — so
the artifact is bit-identical across NumPy 2.x patch versions and hardware.
The digest does depend on byte order, which is why the build and run are
pinned to `--platform linux/amd64`. Base images should be pinned by digest
(replace `python:3.12-slim` with `python:3.12-slim@sha256:…`) before the
task is published, so future upstream retags cannot change behaviour.
