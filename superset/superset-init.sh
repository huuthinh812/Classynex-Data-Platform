#!/bin/bash

echo "Initializing Superset (SQLite metadata)..."

echo "Running Superset DB upgrade..."
superset db upgrade

# Check if admin user exists
USER_EXISTS=$(superset fab list-users | grep -i "username: admin")

if [ -z "$USER_EXISTS" ]; then
  echo "Creating admin user..."
  superset fab create-admin \
    --username admin \
    --firstname Mohammad \
    --lastname Safaie \
    --email admin@example.com \
    --password admin
else
  echo "Admin user already exists. Skipping creation."
fi

echo "Initializing roles & permissions..."

superset init

echo "Starting Superset..."
superset run -p 8088 -h 0.0.0.0
