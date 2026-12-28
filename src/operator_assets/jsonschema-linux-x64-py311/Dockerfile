FROM python:3.11-slim AS validation
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --only-binary=:all: --require-hashes \
    --target=/opt/autoharness-jsonschema -r requirements.txt

FROM autoharness-pinned-base:20261112
COPY --from=validation /opt/autoharness-jsonschema /opt/autoharness-jsonschema
ENV PYTHONPATH=/opt/autoharness-jsonschema
LABEL autoharness.operator-overlay="jsonschema-4.26.0"
