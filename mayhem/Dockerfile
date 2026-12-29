# syntax=docker/dockerfile:1.7
#
# Commit image for dockerfile-parse (github.com/containerbuildsystem/dockerfile-parse), a pure-Python Dockerfile
# parser with no runtime dependencies. Built ON TOP of the org base image (debian + clang/libFuzzer +
# Python 3 + the identities + the build-contract ENV).
#
# The fuzz targets are Atheris (libFuzzer for Python) harnesses that import dockerfile_parse straight from
# /mayhem, so the library is never pip-installed. The only networked step is installing the pinned
# atheris engine (and python3-dev, which it builds against) into the system Python as root; build.sh
# then (as non-root `mayhem`, offline) compiles the ELF launchers and test.sh runs upstream's pytest
# suite.
#
# Build (from the repo root):
#   DOCKER_BUILDKIT=1 docker build -f mayhem/Dockerfile \
#       --build-arg COMMIT=$(git rev-parse HEAD) \
#       [--build-arg SOURCE_DATE_EPOCH=$(date +%s)] \
#       -t dockerfile-parse-commit:test .

FROM ghcr.io/savantenvs/base:20261023

ARG COMMIT
ARG REPO_URL
# SOURCE_DATE_EPOCH stays an ARG (build.sh unsets it when empty); never bake it as ENV.
ARG SOURCE_DATE_EPOCH
# Declared for the build contract; the fuzzed code is pure Python, so nothing native is sanitized.
ARG SANITIZER_FLAGS
ARG MAYHEM_JOBS=

USER root
RUN apt-get update && apt-get install -yq --no-install-recommends python3-dev \
    && rm -rf /var/lib/apt/lists/*
# PEP 668 marks the system interpreter externally-managed, hence --break-system-packages. Pinned
# for a reproducible engine; build.sh never pip-installs, so its re-run stays air-gapped.
RUN pip install --no-cache-dir --break-system-packages atheris==3.1.0 pytest

USER mayhem
WORKDIR /mayhem
COPY --chown=2000:2000 . /mayhem

RUN bash mayhem/build.sh
RUN if [ -f mayhem/test.sh ]; then bash mayhem/test.sh; else echo "no mayhem/test.sh — repo ships no functional tests"; fi

LABEL org.opencontainers.image.source="${REPO_URL}" \
      org.opencontainers.image.revision="${COMMIT}" \
      rlenv.tier="commit" \
      rlenv.source_date_epoch="${SOURCE_DATE_EPOCH}" \
      rlenv.user="mayhem"

USER mayhem
WORKDIR /mayhem
