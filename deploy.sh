#!/bin/bash
# deploy.sh

echo "🚀 Deploying Ceylon Journey Weaver..."

# 1. Install dependencies
pip install -r requirements.txt

# 2. Set environment variables
export FLASK_ENV=production
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")

# 3. Create necessary directories
mkdir -p /var/uploads
mkdir -p logs

# 4. Run with gunicorn
echo "Starting server..."
gunicorn --bind 0.0.0.0:$PORT \
         --workers 4 \
         --threads 2 \
         --timeout 120 \
         --access-logfile logs/access.log \
         --error-logfile logs/error.log \
         app:app