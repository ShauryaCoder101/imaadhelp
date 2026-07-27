from setuptools import Extension, setup

import numpy as np

setup(
    packages=["fastcalc"],
    ext_modules=[
        Extension(
            "fastcalc._core",
            sources=["src/_core.c"],
            include_dirs=[np.get_include()],
        )
    ],
)
