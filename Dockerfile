# syntax=docker/dockerfile:1
# Reproducibility contract: base image pinned by digest (resolved 2026-11-29
# from hub.docker.com for tag 3.12-slim) and ALL dependencies — including
# transitives — installed from the committed requirements.lock into a
# self-contained venv, so a rebuild of this image reproduces leaderboard runs.

FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

ENV PIP_NO_CACHE_DIR=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build
COPY requirements.lock ./
RUN pip install -r requirements.lock
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-deps .

FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

# ortools/HiGHS runtime deps not present in slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN useradd -m -u 1000 workbench
USER workbench
WORKDIR /app

EXPOSE 8000
CMD ["uvicorn", "jssp_workbench.webapp.main:app", "--host", "0.0.0.0", "--port", "8000"]
