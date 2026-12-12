FROM apache/spark:3.5.6
USER root
RUN python3 -m pip install --no-cache-dir numpy==1.24.4 scipy==1.10.1
WORKDIR /work
ENTRYPOINT ["/opt/spark/bin/spark-submit", "--master", "local[2]", "main.py"]
