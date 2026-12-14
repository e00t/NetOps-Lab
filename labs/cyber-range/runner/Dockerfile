FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends iproute2 procps grep openssh-server \
    && rm -f /etc/ssh/ssh_host_* \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 labrunner \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin labrunner \
    && mkdir -p /run/sshd \
    && chmod 755 /run/sshd

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY runner.py ./

USER 10001:10001
EXPOSE 8081
CMD ["uvicorn", "runner:app", "--host", "0.0.0.0", "--port", "8081"]
