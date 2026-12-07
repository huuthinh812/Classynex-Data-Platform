FROM apache/superset:5.0.0

USER root

RUN /app/.venv/bin/python -m ensurepip && \
    /app/.venv/bin/python -m pip install --upgrade pip && \
    /app/.venv/bin/python -m pip install clickhouse-connect

COPY superset-init.sh /superset-init.sh
RUN chmod +x /superset-init.sh

USER superset

ENTRYPOINT ["/superset-init.sh"]
