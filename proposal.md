# Task Proposal: Diagnosing a Cross-Stage NumPy ABI Mismatch in a Multi-Stage Docker Build

**Category:** Build Dependency and Release Management
**Sub-Category:** Container Builds
**Estimated solver time:** 1–2 hours (experienced DevOps / build engineer)

---

## 1. Summary

This task presents a multi-stage Docker build in which a custom Python C-extension package is compiled in the builder stage against one NumPy version, while the runtime stage installs an ABI-incompatible NumPy version. The image builds successfully, but the container fails at runtime with an import error when the compiled extension is loaded. The solver must trace the runtime failure back to its true origin — a build-time dependency pin in the builder stage — and select a mutually compatible set of pinned versions across both stages so that the image builds, runs, and produces a verifiably correct artifact.

The failure is not a syntax error and cannot be resolved by patching the stage where the error appears. It requires understanding binary (ABI) compatibility of compiled Python extensions, how pip's build isolation selects build-time dependencies, and how artifacts move between Docker build stages.

## 2. Professional relevance

This work mirrors what DevOps engineers, platform engineers, and release engineers do when maintaining production container images and CI/CD pipelines. Applications that package native extensions or compiled wheels routinely break when deployed into runtime images whose dependency versions have drifted from the build environment. These failures are notoriously difficult because the reported error is a runtime import failure that points nowhere near the build configuration that caused it. The specific failure class used here — extensions compiled against the NumPy 1.x ABI failing under NumPy 2.x — is one of the most widely encountered real-world breakages in Python container builds since NumPy 2.0's release.

## 3. Environment design

The environment is synthetic but closely models production complexity:

- **Application:** a small Python program depending on an in-repo C-extension package (`fastcalc`) that performs a deterministic, integer-only computation on NumPy arrays.
- **Builder stage:** compiles `fastcalc` into a wheel. The build-time NumPy pin is declared in the extension's `pyproject.toml` under `[build-system] requires` (pinned to a NumPy 1.x version). Because pip uses build isolation, this pin controls the headers the extension compiles against — independently of `requirements.txt`.
- **Runtime stage:** a slim image that copies the wheel from the builder and installs `requirements.txt`, which pins NumPy 2.x.

The result is a wheel compiled against the NumPy 1.x C ABI imported under NumPy 2.x. The build completes cleanly; the failure surfaces only at container runtime. This design respects NumPy's actual compatibility rules: the ABI break occurs specifically across the 1.x/2.x boundary, and extensions built against NumPy 2.x are compatible with the 2.x runtime — so a correct fix exists and is unambiguous.

## 4. Engineered failure modes for plausible-but-wrong fixes

Each superficially reasonable fix fails for a deliberately constructed reason, verified empirically during task development:

| Attempted fix | Why it fails |
|---|---|
| Downgrade runtime NumPy to the version named in the error | The application and validation script use a NumPy 2.0-only API; validation then fails under NumPy 1.x with an attribute error. The runtime must remain on 2.x. |
| Remove version pins from `requirements.txt` | The builder's NumPy comes from `[build-system] requires` in `pyproject.toml`, which this change never touches. The 1.x-compiled wheel is unchanged. |
| Rebuild or modify only the runtime stage | The wheel is an artifact of the builder stage; nothing in the final stage can repair its ABI. |
| Upgrade runtime NumPy to a newer 2.x | Still a 2.x runtime against a 1.x-compiled wheel; same failure. |
| Hardcode the expected output or modify the validation script | The verifier mounts its own pristine validation script into the container at run time; in-repo edits to validation code have no effect. |

**Correct solution:** identify the hidden build-time pin, align the build-stage NumPy with the 2.x runtime (compiling the extension against the NumPy 2.x ABI), and produce a consistent, pinned, reproducible pair of versions across both stages. No application or extension source changes are required; the extension source compiles cleanly against both NumPy majors, keeping this a pure dependency-resolution task.

## 5. Verification

The verifier evaluates only observable behavior:

1. Build: `docker build --platform linux/amd64 -t abi-task-image .` — base images pinned by digest, 10-minute build timeout.
2. Run: `docker run --rm -v <verifier's run_validation.py>:/app/run_validation.py:ro abi-task-image python /app/run_validation.py`

The validation script imports the compiled extension, feeds it a fixed input, exercises a NumPy 2.x-only API, computes the SHA-256 digest of the extension's output, and exits 0 only on an exact match with the expected 64-character digest (generated once from the reference solution). The computation is integer-only — no floating point, BLAS, or threading — so the digest is bit-identical across rebuilds and hardware.

**Pass criteria:** image builds within the timeout; the validation command exits 0; the printed digest matches the expected value.

**Failure guarantees:** a no-op agent fails because the unmodified container crashes on import (non-zero exit). A symptom-patching agent fails one of the engineered traps above. Any implementation that reaches the correct artifact through a genuinely consistent dependency resolution is accepted.

## 6. Deliverables

- Broken environment: `Dockerfile` (multi-stage), application source, `fastcalc` extension source with `pyproject.toml`, `requirements.txt`, in-repo copy of the validation script (readable by the solver), task README.
- Held privately by the verifier: reference solution diff, expected SHA-256 digest, canonical validation script, and a QA log showing that the broken build fails, the reference fix passes, and every trap in Section 4 was attempted and rejected by verification.

## 7. Category fit

The task's primary objective is diagnosing and resolving a dependency version conflict that spans multiple Docker build stages — tracing a runtime failure to a build-time pin, reasoning about binary compatibility, and producing a reproducible, correctly pinned container image. This is squarely Build Dependency and Release Management work in the Container Builds sub-category, reflecting the debugging and dependency management routinely required to keep container images and release pipelines reliable.
