#!/bin/sh

echo "Waiting for Kafka Connect to be ready..."
until curl -s http://connect:8083/ | grep -q "version"; do
  sleep 5
done

echo "Kafka Connect is ready. Registering connector..."

curl -X POST -H "Content-Type: application/json" \
     --data @/config/register-postgres.json \
     http://connect:8083/connectors || true

echo "Debezium connector registration attempted."
