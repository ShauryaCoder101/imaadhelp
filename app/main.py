"""Demo entry point: applies the fastcalc transform to a small sequence."""
import numpy as np

import fastcalc


def main() -> None:
    data = np.arange(1, 11, dtype=np.int64)
    result = fastcalc.transform(data)
    print("input :", data.tolist())
    print("output:", result.tolist())


if __name__ == "__main__":
    main()
