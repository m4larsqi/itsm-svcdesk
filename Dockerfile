FROM python:3.13-slim AS service
WORKDIR /app
COPY requirements.txt .
RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip uninstall -y pip
COPY src/svcdesk/ /app/svcdesk/
ENV SVCDESK_DB=/data/svcdesk.db
EXPOSE 8080
CMD ["python", "-m", "uvicorn", "svcdesk.main:app", "--host", "0.0.0.0", "--port", "8080"]

FROM python:3.13-slim AS tests
WORKDIR /tests
RUN pip install --no-cache-dir pytest==8.3.5
COPY src/tests/ .
CMD ["python", "run.py"]
