FROM python:3.13-slim
WORKDIR /srv
COPY pyproject.toml ./
COPY app ./app
COPY scripts ./scripts
COPY alembic.ini ./
COPY alembic ./alembic
RUN pip install --no-cache-dir . && useradd -m app && mkdir -p /srv/uploads && chown -R app /srv
USER app
ENV ENV=production AUTO_CREATE_TABLES=false AUTO_LOAD_FORECAST=true PHOTO_STORAGE=db TRUST_PROXY=true
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','10000'), timeout=3)"
# Migrate, then serve. $PORT is set by Railway/Render/Fly; 8000 elsewhere. --proxy-headers lets uvicorn see the real scheme behind the host's proxy.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers --forwarded-allow-ips='*'"]
