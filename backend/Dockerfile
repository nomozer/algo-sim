# The digest fixes the system packages; take a newer one on purpose, then run Gate E again.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app

# OpenMP runtime (libgomp.so.1) required when serving local CPU llama.cpp (llama-server ubuntu-x64).
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini

# M17-RC1 §A — DANH TÍNH BUILD nướng vào image. Không có nó thì không cách nào
# biết container đang chạy code của commit nào (đã cháy: container chạy
# CACHE_VERSION "7" suốt nhiều milestone mà không ai hay).
ARG GIT_SHA=unknown
ARG BUILD_TIME=unknown
ENV ALGOSIM_GIT_SHA=$GIT_SHA
ENV ALGOSIM_BUILD_TIME=$BUILD_TIME

# DEV_AUTO_REFRESH (2026-09-15) — NHÃN để quyết định build lại bằng ĐẦU VÀO IMAGE,
# không bằng Git HEAD. `image-inputs-sha256` là dấu vân tay tất định của đúng
# những file các lệnh COPY ở trên chép vào image mà bind mount của compose KHÔNG
# che (`backend/app` bị che, nên nó KHÔNG nằm trong dấu vân tay — sửa mã ứng dụng
# không đòi build lại). Thẩm quyền: `scripts/dev_backend.py`.
#
# Đặt SAU `pip install` và các COPY: đổi nhãn không làm hỏng cache lớp dependency.
# Không truyền thì nhãn là `unknown` — launcher đọc là CHƯA BIẾT, không phải KHỚP.
ARG REQUIREMENTS_SHA256=unknown
ARG IMAGE_INPUTS_SHA256=unknown
LABEL org.algosim.backend.git-sha=$GIT_SHA       org.algosim.backend.build-time=$BUILD_TIME       org.algosim.backend.requirements-sha256=$REQUIREMENTS_SHA256       org.algosim.backend.image-inputs-sha256=$IMAGE_INPUTS_SHA256

EXPOSE 8000

# `data/vacl_state` phải có sẵn và thuộc `app`: volume đặt tên chép chủ sở hữu của thư mục này, thiếu nó thì volume là
# của root và VACL không ghi được gì.
RUN addgroup --system app && adduser --system --ingroup app app && mkdir -p /app/data/vacl_state && chown -R app:app /app

ENV HOME=/tmp
ENV DEV_RELOAD=0
ENV ALGOSIM_STARTUP_MODE=1
ENV UVICORN_FORWARDED_ALLOW_IPS=127.0.0.1

USER app

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"]

# Kiểm tra cổng an toàn trước khi tiến hoá schema (chặn migration phá hủy / DB lạ lúc boot).
CMD python alembic/migration_preflight.py --startup && alembic upgrade head &&     if [ "$DEV_RELOAD" = "1" ]; then       WATCHFILES_FORCE_POLLING=1 exec uvicorn app.main:app --host 0.0.0.0         --port 8000 --reload --reload-dir /app/app;     else       exec uvicorn app.main:app --host 0.0.0.0 --port 8000;     fi
