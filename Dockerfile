FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /app/data/repositories /app/data/indexes /app/data/metadata && chown -R user /app
USER user
ENV CBAI_ROOT=/app PYTHONPATH=/app
EXPOSE 7860
CMD ["sh","-c","uvicorn backend.main:app --port 8000 & streamlit run app/streamlit_app.py --server.port 7860 --server.address 0.0.0.0"]
