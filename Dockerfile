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
    && find / -iname "setuptools*.egg-info" -print 2>/dev/null