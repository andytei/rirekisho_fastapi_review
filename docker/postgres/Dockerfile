FROM postgres:16-bookworm
RUN apt-get update && apt-get install -y git make gcc postgresql-server-dev-16 && rm -rf /var/lib/apt/lists/*
RUN git clone --branch v0.8.1 https://github.com/pgvector/pgvector.git /tmp/pgvector && cd /tmp/pgvector && make && make install && cd / && rm -rf /tmp/pgvector
COPY init/ /docker-entrypoint-initdb.d/