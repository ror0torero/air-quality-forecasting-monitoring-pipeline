FROM python:3.13-slim AS dependencies
WORKDIR /build
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --prefix=/deps -r requirements.txt

FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY --from=dependencies /deps /usr/local
COPY aq /app/aq
USER 10001:10001
EXPOSE 8000
CMD ["python","-m","uvicorn","aq.api:app","--host","0.0.0.0","--port","8000","--no-access-log"]
