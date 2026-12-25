FROM python:3.12-slim
ENV APP_ENV=demo DEMO_MODE=true PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 REPLYFLOW_DB=/tmp/local.sqlite
WORKDIR /app
COPY services/requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock && pip check && useradd -u 10001 -M replyflow
COPY data/ data/
COPY services/ services/
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/health/live',timeout=3)"
CMD ["sh","-c","exec uvicorn main:app --app-dir services --host 0.0.0.0 --port \"$PORT\" --workers 1 --no-access-log --timeout-graceful-shutdown 8"]
