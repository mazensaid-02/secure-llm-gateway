# Use an official lightweight Python image
FROM python:3.13-slim

# Prevent Python from writing bytecode files
ENV PYTHONDONTWRITEBYTECODE=1

# Ensure Python output is sent directly to the terminal
ENV PYTHONUNBUFFERED=1

# Set the working directory
WORKDIR /app

# Create a non-root application user
RUN addgroup --system app && adduser --system --ingroup app app

# Install Python dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade "setuptools>=78.1.1"

# Inspect setuptools installations
RUN echo "=== Active setuptools installation ===" \
    && python -m pip show setuptools \
    && echo "=== Setuptools dist-info directories ===" \
    && find / -type d -name "setuptools-*.dist-info" -print 2>/dev/null \
    && echo "=== Setuptools egg-info directories ===" \
    && find / -iname "setuptools*.egg-info" -print 2>/dev/null \
    && echo "=== Setuptools entry in pip embedded SBOM ===" \
    && grep -n -C 2 '"name": "setuptools"' /usr/local/lib/python3.13/site-packages/pip/_vendor/bom.cdx.json || true

# Copy application source code
COPY backend/ ./backend/

# Set ownership
RUN chown -R app:app /app

# Run as non-root user
USER app

# Expose the application port
EXPOSE 8000

# Start FastAPI application
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]