FROM python:3.13-slim
# 镜像源参数必须先于所有 apt/pip 步骤，否则 --build-arg 对体积最大的安装步骤不生效。
ARG APT_MIRROR=deb.debian.org
ARG PIP_INDEX_URL=https://pypi.org/simple
RUN sed -i "s@http://deb.debian.org@https://${APT_MIRROR}@g" /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends nodejs chromium fonts-noto-cjk poppler-utils git ripgrep curl \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/matplotlib
WORKDIR /workspace
USER 65534:65534
CMD ["python", "--version"]
