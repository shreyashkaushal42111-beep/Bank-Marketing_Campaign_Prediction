FROM python:3.13-slim
WORKDIR /app
ENV OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home lab
COPY report.py dashboard.py analysis_engine.py campaign.py intelligence.py assistant_ai.py lab.py bank.csv new_customers.csv ./
USER lab
EXPOSE 8501
CMD ["streamlit","run","lab.py","--server.address=0.0.0.0","--server.headless=true"]

