FROM python:3.12-slim
WORKDIR /lab
COPY services/requirements.txt services/
COPY field-requirements.txt .
RUN pip install --no-cache-dir -r field-requirements.txt && pip check && useradd -u 10002 -M tester
COPY services/ services/
COPY data/ data/
WORKDIR /lab/services
USER 10002
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python","-m","uvicorn","field.api:app","--host","0.0.0.0","--port","8100","--no-access-log"]
