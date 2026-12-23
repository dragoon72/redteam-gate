FROM python:3.11-slim

WORKDIR /app

# Install dependencies first for Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the runtime scanner files and default OWASP suite
COPY gate.py evaluator.py reporter.py attacks.yaml action_entrypoint.py ./

ENTRYPOINT ["python", "/app/action_entrypoint.py"]