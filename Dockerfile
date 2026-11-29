FROM apache/airflow:3.4.0-python3.12

USER airflow

WORKDIR /opt/airflow

# Install uv
RUN pip install --no-cache-dir uv

# Copy dependency definitions
COPY --chown=airflow:root pyproject.toml uv.lock ./

# Export locked dependencies without the project itself
RUN uv export \
    --format requirements.txt \
    --no-dev \
    --no-emit-project \
    --output-file /tmp/requirements.txt

# Install dependencies into Airflow's Python environment
RUN uv pip install \
    --python "$(command -v python)" \
    --no-cache \
    -r /tmp/requirements.txt