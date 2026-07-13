FROM python:3.11-slim

# Install system dependencies including OpenSCAD
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    software-properties-common \
    libgl1-mesa-glx \
    libglu1-mesa \
    libxcursor1 \
    libxft2 \
    libxrender1 \
    libxtst6 \
    && rm -rf /var/lib/apt/lists/*

# Add OpenSCAD repository and install
RUN curl -fsSL https://files.openscad.org/openscad-repo.gpg | gpg --dearmor -o /etc/apt/trusted.gpg.d/openscad.gpg \
    && echo "deb [arch=amd64] https://files.openscad.org/debian stable main" > /etc/apt/sources.list.d/openscad.list \
    && apt-get update \
    && apt-get install -y openscad \
    && rm -rf /var/lib/apt/lists/*

# Verify OpenSCAD installation
RUN openscad --version

WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create workspace directory
RUN mkdir -p /app/workspace

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
