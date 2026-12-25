FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY rag_copilot ./rag_copilot
RUN pip install --no-cache-dir ".[api]" && useradd -u 10001 -m appuser
USER 10001
EXPOSE 8000
CMD ["uvicorn", "rag_copilot.api:app", "--host", "0.0.0.0", "--port", "8000"]
