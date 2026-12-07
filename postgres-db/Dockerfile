FROM postgres:18

ENV POSTGRES_USER=postgres
ENV POSTGRES_PASSWORD=13785800
ENV POSTGRES_DB=lms_db

COPY init-db.sql /docker-entrypoint-initdb.d/01-init-db.sql
COPY platform_setup.sql /docker-entrypoint-initdb.d/02-platform-setup.sql
