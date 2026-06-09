# Step 1 — base environment
# Official Python 3.11 on lightweight Linux
FROM python:3.11-slim

# Step 2 — set working directory inside container
WORKDIR /app

# Step 3 — copy requirements first
# (separate step so Docker caches this layer)
COPY requirements.txt .

# Step 4 — install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Step 5 — copy your project files into container
COPY src/ ./src/
COPY models/ ./models/

# Step 6 — expose the port FastAPI runs on
EXPOSE 8000

# Step 7 — start command when container runs
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]