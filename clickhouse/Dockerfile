FROM clickhouse/clickhouse-server:23.11

# Optional ENV if you want
ENV CLICKHOUSE_DB=lms_db
ENV CLICKHOUSE_USER=default
ENV CLICKHOUSE_PASSWORD=

# Copy SQL init script
COPY init-clickhouse.sql /docker-entrypoint-initdb.d/init-clickhouse.sql

# Expose ports
EXPOSE 8123 9000 9009

# DO NOT OVERRIDE ENTRYPOINT — use the default entrypoint!
