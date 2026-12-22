FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WING_DB=/data/logbook.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/run/secrets/ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt gunicorn==27.0.1 && mkdir /data && chown 10001:10001 /data
COPY --chown=10001:10001 server.py production.py study-bank.json *.html *.css practice-pdf.js account.js mock-test-app.js questions-bank.js trends.js study.js ./
COPY --chown=10001:10001 careers/ careers/
USER 10001:10001
VOLUME ["/data"]
EXPOSE 8080
CMD ["gunicorn","--bind","0.0.0.0:8080","--workers","1","--threads","4","--timeout","45","production:app"]
