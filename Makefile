# Lệnh kiểm tra tái lập được; output chẩn đoán đi vào thư mục tạm, không ghi vào evidence.
# Windows không có `make` sẵn: mọi target đều gọi thẳng script, có thể chạy tay
# đúng dòng lệnh bên dưới nếu không có make.

ifneq ($(wildcard backend/.venv/Scripts/python.exe),)
PY := backend/.venv/Scripts/python.exe
PY_IN_BACKEND := .venv/Scripts/python.exe
else ifneq ($(wildcard backend/.venv/bin/python),)
PY := backend/.venv/bin/python
PY_IN_BACKEND := .venv/bin/python
else
PY := python3
PY_IN_BACKEND := python3
endif
ARTIFACTS := .tmp/runtime-doctor

.PHONY: runtime-doctor rebuild-backend rc1-tier1 help

help:
	@echo "runtime-doctor   - So khop danh tinh source <-> container dang chay"
	@echo "rebuild-backend  - Build lai backend KEM danh tinh (GIT_SHA/BUILD_TIME)"
	@echo "rc1-tier1        - Tier 1: toan bo suite offline (khong LLM live)"

## Phát hiện container chạy code cũ. Thoát != 0 khi lệch.
##   Chạy tay: backend/.venv/Scripts/python.exe backend/scripts/runtime_doctor.py
runtime-doctor:
	$(PY) backend/scripts/runtime_doctor.py --json $(ARTIFACTS)/runtime_identity.json

## Build lại backend KÈM danh tính build — thiếu bước này thì doctor không so
## được git SHA (chỉ so được cache/hash).
##   Chạy tay: GIT_SHA=$$(git rev-parse HEAD) BUILD_TIME=$$(date -u +%FT%TZ) \
##             docker compose up -d --build --force-recreate backend
rebuild-backend:
	GIT_SHA=$$(git rev-parse HEAD) BUILD_TIME=$$(date -u +%FT%TZ) \
	  docker compose up -d --build --force-recreate backend

## Tier 1 — deterministic, không gọi LLM, không tốn HTTP budget.
rc1-tier1:
	cd backend && $(PY_IN_BACKEND) -m pytest -q
	cd frontend && npx vitest run && npm run build
