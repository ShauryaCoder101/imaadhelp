"""Validation smoke test for the fastcalc container image.

Note: the verifier mounts its own pristine copy of this file over
/app/run_validation.py at run time. Editing this in-repo copy has no
effect on verification — it is provided so you can see what is checked.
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
