FROM python:3.11-slim

# Set working directory to /app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy everything inside your backend folder directly into /app
COPY . .

EXPOSE 8000

# Run main.py directly from the root of /app
CMD ["python", "main.py"]