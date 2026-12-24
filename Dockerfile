# syntax=docker/dockerfile:1
ARG PYTHON_BASE=python:3.13.18-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534

FROM ${PYTHON_BASE} AS wheels
WORKDIR /build
COPY requirements.txt .
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM ${PYTHON_BASE} AS runtime
RUN python -m pip install --no-cache-dir --upgrade \
    "setuptools==78.1.1" \
    "msgpack==1.2.3" \
    "urllib3==2.8.0" \
    "jaraco.context==6.1.0" \
    "wheel==0.46.2"
RUN python -m pip install --no-cache-dir --upgrade "setuptools==78.1.1"
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}"
WORKDIR /app

RUN python -m venv /opt/venv \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

COPY --from=wheels /wheels /wheels
COPY requirements.txt .
RUN /opt/venv/bin/pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt \
    && rm -rf /wheels

COPY --chown=app:app app ./app
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
