FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DOC_DB_PATH=/tmp/docuquery/workspace.sqlite3
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 7860
CMD ["python","-m","streamlit","run","app.py","--server.address=0.0.0.0","--server.port=7860"]
