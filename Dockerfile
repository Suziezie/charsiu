FROM modelscope-registry.cn-beijing.cr.aliyuncs.com/modelscope-repo/python:3.10

WORKDIR /home/user/app

# 安装系统依赖（FFmpeg和Node.js）
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 安装 Node.js (用于构建前端)
RUN curl -fsSL https://deb.nodesource.com/setup_18.x | bash - && \
    apt-get install -y nodejs && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY ./ /home/user/app

# 安装后端依赖
RUN pip install -r backend/requirements.txt

# 构建前端
WORKDIR /home/user/app/web
RUN rm -f package-lock.json && npm install && npm run build

WORKDIR /home/user/app
ENTRYPOINT ["python", "-u", "app.py"]
