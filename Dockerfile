# syntax=docker/dockerfile:1

########################################
# Stage 1: builder — compile fastcalc
########################################
FROM python:3.12-slim AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY fastcalc/ ./fastcalc/

# Build the fastcalc wheel. pip uses build isolation, so the build-time
# dependencies are resolved from fastcalc's pyproject.toml.
RUN pip wheel ./fastcalc --no-deps -w /wheels

########################################
# Stage 2: runtime — slim final image
########################################
FROM python:3.12-slim AS runtime

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-deps /wheels/*.whl \
    && rm -rf /wheels

COPY app/ /app/

CMD ["python", "/app/main.py"]
