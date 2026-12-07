FROM apache/spark:3.5.2

USER root

RUN pip install --no-cache-dir \
    kafka-python \
    clickhouse-driver

WORKDIR /opt/spark-app
COPY consumer.py /opt/spark-app/consumer.py

ENV SPARK_HOME=/opt/spark
ENV PATH="$SPARK_HOME/bin:$PATH"

CMD ["spark-submit", "--conf", "spark.ui.showConsoleProgress=true", "/opt/spark-app/consumer.py"]

