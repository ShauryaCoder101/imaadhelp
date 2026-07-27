"""Canonical verifier copy of the validation script.

This file is mounted read-only over /app/run_validation.py at
verification time, so in-image tampering with the validation logic has
no effect. Keep this file byte-identical in intent to app/run_validation.py.
"""
import hashlib
import sys

import numpy as np

EXPECTED_SHA256 = "9ed75e03fab9534c1faa804ffc86c52fc148646b2053c6a43d2489f8447e47a5"


def main() -> int:
    # np.strings is a NumPy 2.0+ API; the runtime environment is required
    # to provide it.
    label = str(np.strings.upper(np.array(["fastcalc abi validation"]))[0])

    import fastcalc

    data = np.arange(1, 100_001, dtype=np.int64)
    artifact = fastcalc.transform(data)
    digest = hashlib.sha256(artifact.tobytes()).hexdigest()

    print(f"{label}: {digest}")

    if digest != EXPECTED_SHA256:
        print("FAIL: artifact digest does not match expected value", file=sys.stderr)
        return 1

    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
