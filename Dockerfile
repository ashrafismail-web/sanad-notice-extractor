# Local build only — do not deploy without approval.
FROM python:3.12-slim
WORKDIR /app
COPY src ./src
ENV PYTHONPATH=/app/src
EXPOSE 8080
CMD ["python3", "-m", "sanad_notice.server", "8080"]
