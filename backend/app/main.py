"""Backend AlgoSim — FastAPI (M3, Local-Native Hybrid /4).

Luồng chính: POST /api/analyze — đề → envelope đã kiểm (cache theo đề); POST /api/input/prepare — tài liệu DOCX/PDF.
`/api/explain` và `/api/edit` của miền Tin học đã gỡ (xem chú thích ở cuối file).
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from contextlib import asynccontextmanager
import os
import hmac
import ipaddress
import time
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError

from app.persistence.db import (
    SessionLocal,
    SimulationCache,
    SimulationPattern,
    bump_metric,
    bump_metrics,
    db_dialect,
    init_db,
    read_metrics,
)
# ─── PHIÊN BẢN HỢP ĐỒNG CỦA ENVELOPE ĐƯỢC CACHE ────────────────────────────
#
# Trước `LEGACY_INFORMATICS_REMOVAL`, cột `dsl_version` mang phiên bản của DSL
# Tin học. DSL ấy đã gỡ; thứ quyết định một envelope cache còn đọc được hay
# không nay là phiên bản hợp đồng **Semantic Program**. Cùng vai trò, đúng chủ
# thể — và tên cột giữ nguyên để không phải một lượt migration cho một đổi tên.
from app.simulation.semantic_program.contract import SPEC_VERSION as DSL_VERSION

SUPPORTED_VERSIONS = frozenset({DSL_VERSION})
from app.ai.route_trace import (
    DiagnosticObserver,
    bat_telemetry,
    lan_gan_nhat,
    theo_id,
)
from app import idempotency
from app.observability.pipeline_profiler import (
    format_server_timing,
    profile_scope,
    record_stage,
)
from app.observability.single_flight import SingleFlightGroup
from app.ingestion.admission import IngestionBusyError, run_bounded_ingestion, shutdown_ingestion_executor
from app.ingestion.input import IngestError, ingest_to_text
from app.ingestion.image import ImageRejected, decode_image_base64, normalize_image
from app.ingestion.image_extraction import (
    VisionBusy,
    VisionContractError,
    VisionUnavailable,
)
from app.ai.route_policy import HYBRID_PREVIEW_TOKEN_MIN_LENGTH, RoutePolicy, route_policy_snapshot
from app.learner_messages import attach_learner_reason
from app.runtime_identity import runtime_identity
from app.accounts import service as accounts_service
from app.accounts.policy import Role as AccountRole, entitlement_for
from app.accounts.router import (
    AnalysisAccessDenial,
    AnalyzeSessionIdentity,
    AnalyzeSessionRefusal,
    Caller,
    _load_system_settings,
    _peer_is_trusted_proxy,
    check_analyze_quota_and_maintenance,
    effective_guest_trial_limit,
    depends_caller,
    SESSION_REQUIRED,
    finalize_analysis_usage,
    issue_guest_session,
    record_analyze_telemetry,
    reserve_analysis_usage,
    resolve_analysis_replay_access,
    set_session_cookie,
    verify_analyze_session_access,
    router as accounts_router,
    mailer as accounts_mailer,
)
from app.ai.telemetry import begin_request_usage
from app.persistence.classroom_models import User as AccountUser

_LOCAL_DEV_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

_DEFAULT_CORS_ORIGINS = [
    *_LOCAL_DEV_CORS_ORIGINS,
    "https://hoclieu.tech",
    "https://www.hoclieu.tech",
]


def _is_production_env() -> bool:
    return os.getenv("ALGOSIM_ENV", "").strip().lower() in ("production", "prod")


def _resolve_cors_settings() -> tuple[list[str], bool]:
    is_prod = _is_production_env()
    raw = os.getenv("CORS_ALLOW_ORIGINS", "").strip()
    if raw:
        parts = [part.strip() for part in raw.split(",") if part.strip()]
        if not parts:
            return ([], True) if is_prod else (list(_DEFAULT_CORS_ORIGINS), True)
        if "*" in parts:
            return ([], True) if is_prod else (["*"], False)
        origins: list[str] = []
        for part in parts:
            norm = accounts_mailer.normalize_public_origin(
                part,
                require_https=is_prod,
                disallow_loopback=is_prod,
            )
            if norm and norm not in origins:
                origins.append(norm)
        return origins, True

    raw_public = accounts_mailer._env("ALGOSIM_PUBLIC_APP_URL")
    if raw_public:
        norm_public = accounts_mailer.normalize_public_origin(
            raw_public,
            require_https=is_prod,
            disallow_loopback=is_prod,
        )
        if norm_public is None:
            return [], True
        if is_prod:
            return [norm_public], True
        is_local_dev = norm_public.startswith(("http://localhost", "https://localhost", "http://127.0.0.1", "https://127.0.0.1"))
        origins = list(_DEFAULT_CORS_ORIGINS if is_local_dev else _LOCAL_DEV_CORS_ORIGINS)
        if norm_public not in origins:
            origins.append(norm_public)
        return origins, True

    if is_prod:
        return [], True
    return list(_DEFAULT_CORS_ORIGINS), True


_CORS_ORIGINS, _CORS_ALLOW_CREDENTIALS = _resolve_cors_settings()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    # Construction worker pool (run construction-worker-isolation): pre-spawned only when a construction path is on
    # (routes ≠ off or the /api/analyze hook = experimental); always reaped at shutdown. Defaults ⇒ no process.
    from starlette.concurrency import run_in_threadpool

    from app.simulation.construction import worker_pool

    await run_in_threadpool(worker_pool.warm_if_enabled)
    try:
        yield
    finally:
        await run_in_threadpool(worker_pool.shutdown)
        # Model 1 (llama-server child): here, not only in `atexit` — uvicorn re-raises SIGTERM/SIGINT after a graceful
        # shutdown, the process dies by signal and atexit never runs, which orphaned llama-server on every stop.
        from app.ai.local_slm_runtime import shutdown_global_local_slm_runtimes
        from app.ingestion.local_ocr import shutdown_local_ocr

        await run_in_threadpool(shutdown_global_local_slm_runtimes)
        await run_in_threadpool(shutdown_local_ocr)
        await run_in_threadpool(shutdown_ingestion_executor)


app = FastAPI(title="AlgoSim backend", version="0.3.0", lifespan=_lifespan)
_telemetry_log = logging.getLogger("algosim.telemetry")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=_CORS_ALLOW_CREDENTIALS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "X-AlgoSim-Preview-Token",
        "X-Attempt-Id",
        "Idempotency-Key",
        "X-Axo-Client-Session",
    ],
)


_CSRF_PROTECTED_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def _csrf_request_allowed(request: Request) -> bool:
    """Defense-in-depth Origin/Referer/Sec-Fetch-Site check on mutating /api/* routes."""
    if request.method.upper() not in _CSRF_PROTECTED_METHODS:
        return True
    if not request.url.path.startswith("/api/") or request.url.path == "/api/preview/hybrid":
        return True

    allowed_origins, _ = _resolve_cors_settings()
    trusted = {o.rstrip("/").lower() for o in allowed_origins if o and o != "*"}
    host = request.headers.get("host", "").strip().lower()
    if host:
        proto = ""
        if _peer_is_trusted_proxy(request):
            proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip().lower()
        scheme = proto or (request.url.scheme or str(request.scope.get("scheme") or "http")).lower()
        if scheme in ("http", "https"):
            trusted.add(f"{scheme}://{host}")

    origin = request.headers.get("origin", "").strip()
    if origin:
        norm_origin = origin.rstrip("/").lower()
        return norm_origin != "null" and norm_origin in trusted

    referer = request.headers.get("referer", "").strip()
    if referer:
        parts = urlsplit(referer)
        if not parts.scheme or not parts.netloc:
            return False
        return f"{parts.scheme}://{parts.netloc}".lower() in trusted

    sec_fetch_site = request.headers.get("sec-fetch-site", "").strip().lower()
    if sec_fetch_site == "cross-site":
        return False
    return True


@app.middleware("http")
async def _security_headers_middleware(request: Request, call_next):
    if not _csrf_request_allowed(request):
        return JSONResponse(
            status_code=403,
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
            content={"detail": "Nguồn yêu cầu không hợp lệ (CSRF guard)."},
        )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    return response

init_db()

# M18 — tầng tài khoản. Đăng ký SAU init_db để bảng có mặt trên SQLite.
app.include_router(accounts_router)


_analyze_bg_meta: ContextVar[dict[str, Any] | None] = ContextVar("_analyze_bg_meta", default=None)
_analyze_single_flight = SingleFlightGroup(max_entries=512)


@app.middleware("http")
async def _analyze_operational_telemetry_middleware(request: Request, call_next):
    if request.method != "POST" or request.url.path != "/api/analyze":
        return await call_next(request)
    t0 = time.perf_counter()
    # Tokens of THIS request only (a process-wide before/after delta charged overlapping requests each other's).
    usage_this = begin_request_usage()
    bg_meta: dict[str, Any] = {}
    tok_bg = _analyze_bg_meta.set(bg_meta)
    try:
        with profile_scope() as prof:
            response = await call_next(request)
            # The outcome is read from the body, so it is buffered (product /4 responses are ≲ 70 KB; measured cost ≈ 1.5 ms/MB,
            # run axo-hybrid4-final-premerge-hardening). An idempotent replay ran nothing: it is neither a new analysis nor a
            # new quota unit, so it is not recorded again.
            with record_stage("S15_response_serialization"):
                body_bytes = b"".join([chunk async for chunk in response.body_iterator])
            latency_ms = int((time.perf_counter() - t0) * 1000)
            usage_after = {stage: dict(vals) for stage, vals in usage_this.items()}
            server_timing = format_server_timing(prof) if prof is not None else None
    finally:
        _analyze_bg_meta.reset(tok_bg)

    def _record() -> None:
        # Observational telemetry only (the usage ledger that limits access is written in the request itself):
        # a lost row must not fail the learner's response, but it is never silent.
        try:
            record_analyze_telemetry(
                algosim_session=request.cookies.get(accounts_service.SESSION_COOKIE),
                status_code=response.status_code,
                body_bytes=body_bytes,
                latency_ms=latency_ms,
                usage_before={},
                usage_after=usage_after,
                resolved_user_id=bg_meta.get("user_id"),
                resolved_role=bg_meta.get("role"),
                cache_hit_key=bg_meta.get("cache_hit_key"),
            )
        except Exception:
            _telemetry_log.warning("analysis telemetry row not recorded", exc_info=True)

    replayed = response.headers.get("Idempotent-Replayed") == "true"
    # DB write AFTER the response is sent, in the threadpool (Starlette background task): not on the event loop, not
    # in the learner's latency. Same bytes, same raw header list (duplicates such as `Vary` survive).
    out = Response(content=body_bytes, status_code=response.status_code,
                   background=None if replayed else BackgroundTask(_record))
    out.raw_headers = list(response.raw_headers)
    if server_timing is not None:
        out.headers["Server-Timing"] = server_timing
    return out


class _PayloadTooLargeSignal(BaseException):
    """Tín hiệu nội bộ cắt ngay stream vượt trần byte trước khi cấp phát RAM hoặc parse JSON (F-07)."""


def _api_docs_enabled() -> bool:
    flag = os.getenv("ENABLE_API_DOCS", "").strip().lower()
    if flag in ("0", "false", "no", "off"):
        return False
    if flag in ("1", "true", "yes", "on"):
        return True
    return not _is_production_env()


def _body_limit_for_path(path: str) -> int:
    if path == "/api/input/prepare":
        return 36 * 1024 * 1024
    if path in ("/api/analyze", "/api/image/extract"):
        return 15 * 1024 * 1024
    if path == "/api/shares":
        return 1_500_000 + 32_768
    if path == "/api/history" or path.startswith("/api/simulation/steps/"):
        return 2 * 1024 * 1024
    if path.startswith("/api/library/saved") or path.startswith("/api/simulation/construction/"):
        return 64 * 1024
    return 512 * 1024


class _StreamingBodyLimitAndDocsGateMiddleware:
    """Pure ASGI streaming HTTP body-size cap (chống chunked/spoofed Content-Length) + gate OpenAPI prod (F-07, F-11)."""

    def __init__(self, asgi_app) -> None:
        self.asgi_app = asgi_app

    @staticmethod
    async def _send_json(send, status_code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = [
            (b"content-type", b"application/json; charset=utf-8"),
            (b"content-length", str(len(body)).encode("ascii")),
            (b"cache-control", b"no-store"),
            (b"x-content-type-options", b"nosniff"),
        ]
        await send({"type": "http.response.start", "status": status_code, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http":
            await self.asgi_app(scope, receive, send)
            return

        path = scope.get("path") or ""
        if path in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json") and not _api_docs_enabled():
            await self._send_json(send, 404, {"detail": "Not Found"})
            return

        method = (scope.get("method") or "GET").upper()
        if method not in ("POST", "PUT", "PATCH"):
            await self.asgi_app(scope, receive, send)
            return

        limit_bytes = _body_limit_for_path(path)
        for k, v in scope.get("headers") or ():
            if k.lower() == b"content-length":
                raw_cl = v.decode("latin-1").strip()
                if not raw_cl.isdigit() or int(raw_cl) > limit_bytes:
                    await self._send_json(
                        send,
                        413,
                        {
                            "error": "Kích thước yêu cầu vượt quá giới hạn cho phép.",
                            "detail": "Kích thước yêu cầu vượt quá giới hạn cho phép.",
                            "reason_code": "PAYLOAD_TOO_LARGE",
                        },
                    )
                    return

        seen = 0
        limit_exceeded = False
        response_started = False

        async def limited_receive():
            nonlocal seen, limit_exceeded
            msg = await receive()
            if msg.get("type") == "http.request":
                chunk = msg.get("body") or b""
                seen += len(chunk)
                if seen > limit_bytes:
                    limit_exceeded = True
                    raise _PayloadTooLargeSignal()
            return msg

        async def tracked_send(msg) -> None:
            nonlocal response_started
            if msg.get("type") == "http.response.start":
                response_started = True
            await send(msg)

        try:
            await self.asgi_app(scope, limited_receive, tracked_send)
        except BaseException:
            if limit_exceeded and not response_started:
                await self._send_json(
                    send,
                    413,
                    {
                        "error": "Kích thước yêu cầu vượt quá giới hạn cho phép.",
                        "detail": "Kích thước yêu cầu vượt quá giới hạn cho phép.",
                        "reason_code": "PAYLOAD_TOO_LARGE",
                    },
                )
                return
            raise


app.add_middleware(_StreamingBodyLimitAndDocsGateMiddleware)

# Local-native runtime (`0` external AI keys required).

# Phiên bản chính sách định tuyến/DSL. Tăng số này khi thay đổi classify/manifest
# để VÔ HIỆU HÓA cache cũ (đề từng lưu với sim_id cũ sẽ được phân tích lại) — M7.9 §7.
# "3": M7.13A — drag interaction + scene-mode consistency (manifest/prompt đổi).
# "4": M7.13B — siết định nghĩa "relational" trong analyze (chống nhiễu role
#      phá pattern matching); cache chuyển sang simulation_cache version-aware.
# "5": M7.14C — 8 gap role dẫn xuất (geometric_*/threshold/orbit/freealgo) +
#      analyze/classify policy đổi → đề từng cache có thể đổi phán quyết.
# "6": M8-PRE (S2) — edge có "directed" + node_type mở rộng (actor/process/
#      data_store/input/output) + analyze/classify hỗ trợ sơ đồ hệ thống thông tin.
#      Đề "phân tích hệ thống" TỪNG bị unsupported nay mô phỏng được → phải
#      invalidate cache cũ, nếu không phán quyết cũ sẽ kẹt lại vĩnh viễn.
# "7": M10-AI-ROUTE — network.protocol_encapsulation vào CATALOG (menu classify
#      đổi): đề đóng gói qua tầng TỪNG bị unsupported/định tuyến nhầm nay có
#      module chuyên biệt → invalidate cache cũ.
# "10": M13 — operand coherence + taxonomy arbitrary_algorithm mở rộng +
#       result_ownership (computation-ownership gate, Task 9): đề "mô phỏng
#       thuật toán X có tên" TỪNG bị định tuyến nhầm vào generic.rule_scene
#       (dựng cảnh giả kết quả) nay gap trung thực → invalidate cache cũ.
# "12": M15 W1 — enum analyze mở rộng (positional namespaced) + analyze.md
#       khối positional + mechanism-consistency gate/reclassify (route-dependent
#       gates sau FINAL ROUTE).
# "13": M15 T11 hotfix (1 prompt-only fix, root cause chứng minh live): bề mặt
#       classify của binary_search từng khoá "dãy ĐÃ SẮP" — mâu thuẫn policy
#       normalize-not-refuse (CORRECTNESS §9) → đề chưa-sắp bị từ chối oan.
#       Vá description + classify.md 2c → invalidate cache classify cũ.
# "14": M17-Lite W1 — MỞ RỘNG 4 family bằng 4 target mới (algorithm.selection_sort,
#       binary.base_conversion, logic.boolean_dag, network.graph_traversal) +
#       classify.md 2d/2e/4c cập nhật (hex/octal → base_conversion; BFS/DFS →
#       graph_traversal đã hỗ trợ; mạch nhiều cổng/bảng chân trị → boolean_dag).
#       Menu classify (catalog_text) đổi + hai gap flip owned (select_extreme,
#       non_binary_base) → đề TỪNG bị unsupported (đổi hex, sắp xếp chọn, duyệt
#       đồ thị BFS/DFS) nay mô phỏng được → phải invalidate cache cũ. MỘT bump
#       cho toàn bộ coherent Wave 1 release (user duyệt scope, W1.E).
# "15": M17-Lite W2A — family MỚI tree_traversal (tree.traversal, duyệt cây nhị
#       phân 4 biến thể) + classify.md 2e/2f (tree vs graph traversal; thiếu cấu
#       trúc cây → unsupported, KHÔNG dựng cây mặc định). Menu classify đổi
#       (thêm target) + đề duyệt cây TỪNG unsupported/generic nay route
#       tree.traversal → invalidate cache cũ. MỘT bump cho coherent Wave 2A.
# "16": M17-RC1 §D — SEMANTIC COMPLETENESS GATE. analyze.md + ANALYZE_SCHEMA
#       thêm `requested_mechanisms` (đề hỏi mấy thao tác). Cache cũ giữ analysis
#       KHÔNG có trường này → gate không thấy gì để đối chiếu và cho qua: đúng
#       cái đề "cả 4 kiểu duyệt cây" vừa bị bắt lại lọt như cũ. Đây là lý do
#       BẮT BUỘC bump: hành vi từ chối phụ thuộc trường analyze mới.
# "17": M17-RC1 §C1 — analyze thêm `requested_operations` (danh tính YÊU CẦU là
#       OPERATION, không phải mechanism: find_max/find_min là hai việc dùng
#       chung một cơ chế). Cache cũ giữ analysis KHÔNG có trường này → cổng
#       completeness không thấy gì và cho qua: đề "tìm cả max lẫn min" lại trả
#       ok rồi bỏ im lặng một nửa. Kèm frontend HISTORY_SCHEMA_VERSION 1→2 (bỏ
#       envelope lưu trước cổng — có thể là mô phỏng nửa vời).
# "18": M17 W2B — family THỨ 10 `relational_table_query` + target
#       `database.relational_table_query`. Menu classify đổi (thêm lựa chọn) +
#       classify.md 2g (bảng vs dãy số đơn lẻ; JOIN/subquery/mutation →
#       unsupported). Đề truy vấn bảng TỪNG bị unsupported/generic nay mô phỏng
#       được → phải invalidate cache cũ.
# "19": M17 W2B-S1 — analyze thêm `requested_requirements` (yêu cầu KÈM MỤC
#       TIÊU có cấu trúc). Cache cũ giữ analysis KHÔNG có trường này → cổng
#       không phân biệt được "đếm tổ A" với "đếm tổ B", gộp thành một và trả ok
#       cho một nửa. History KHÔNG bump: hợp đồng envelope đã lưu không đổi.
# "33": 2026-08-20 — Task 4 đường sinh ngữ nghĩa. `semantic_program.md` viết lại
#       (bỏ phần schema đã cưỡng chế, giữ phần không mã hoá được) + thêm
#       `stage_semantic_program`. Bề mặt LLM và policy định tuyến đổi ⇒ analysis
#       cache cũ không còn đáng tin dưới luật mới. Bump CÓ CHỦ ĐÍCH, không phải
#       "bump cho chắc".
# "34": 2026-08-21 — route sinh ngữ nghĩa được NỐI vào `run_pipeline` (trước đó
#       `stage_semantic_program` không có một ai gọi). Thêm `stage_semantic_analyze`
#       + skill `semantic_analyze.md`, và `semantic_program.md` nay dạy ghim
#       `source_fact_id`. Bề mặt LLM đổi VÀ chính sách định tuyến đổi — đề
#       `algorithmic` từng bị `computation_gate` từ chối nay có thể đi tiếp qua
#       `execution_authority_gate`. Analysis cache cũ sinh dưới luật đó không còn
#       đáng tin.
#   35 (2026-08-23, vNext): route ngữ nghĩa NỐI THẬT vào đường sản phẩm. Trước
#       đó `main.py` gọi `run_pipeline` mà quên `semantic_route`, nên nó rơi về
#       `"off"` và `stage_semantic_program` chưa từng chạy cho người dùng thật.
#       Envelope cache cũ là kết quả của đường KHÔNG có route sinh.
#   36 (2026-08-23, vNext): `semantic_program.md` nay dạy `container` phải là TÊN
#       vùng nhớ đã khai. Probe E2E sản phẩm sau khi bật `serve` cho thấy đề
#       "kiểm tra chuỗi ngoặc bằng ngăn xếp" đi tới `stage_semantic_program` rồi
#       chết vì LLM viết `container: {"kind":"literal","value":"([{"}` — trỏ tới
#       một vùng nhớ chưa bao giờ được khai. Bề mặt LLM đổi ⇒ chương trình ngữ
#       nghĩa cache theo prompt cũ không còn đại diện cho prompt hiện hành.
#   37 (2026-08-24, vNext): schema `analyze` ngữ nghĩa đổi HAI chỗ — taxonomy
#       thêm `predicate_verdict`/`scalar_accumulation`, và `pred` từ chuỗi tự do
#       thành ENUM các vị từ kiểm được. Đo được ở lượt live 24/08: đề chuỗi ngoặc
#       đi trọn tới C₂ với `executable=True` rồi rơi mức yếu chỉ vì nghĩa vụ
#       không kèm `pred` — trường ấy chưa bao giờ cho mô hình biết có những vị từ
#       nào. Bề mặt khai nghĩa vụ đổi ⇒ mọi phân tích cache theo schema cũ không
#       còn đại diện cho schema hiện hành.
#   39 (2026-08-25, geometry Wave 2): bề mặt `analyze` nay CÓ MIỀN. Bài hình học
#       đi qua `geometry_analyze.md` với enum 8 nghĩa vụ thay vì
#       `semantic_analyze.md` với enum 19. Phase 5 đo được vì sao: 3/6 chương
#       trình hợp lệ khai nghĩa vụ TIN HỌC (`derived_sequence`,
#       `structural_traversal`, `predicate_verdict`) cho bài hình học, vì enum
#       mời gọi cả chín cái tên ấy. Đổi kèm: `model_assumption` (kênh giả thiết
#       toạ độ), ba primitive dựng/đo mới, và `value`/`cos_sq`/`wrt` trong
#       schema nghĩa vụ. Bề mặt khai nghĩa vụ đổi ⇒ mọi phân tích cache theo
#       schema cũ không còn đại diện cho schema hiện hành.
#   40 (2026-08-25, pre-Phase5 hardening): `geometry_analyze.md` đổi NỘI DUNG —
#       ví dụ minh hoạ `params.value` dùng `2/3`, đúng bằng đáp án `geo_09` và
#       `geo_10` của tập DEV, và nó nằm ngay cạnh câu dạy mô hình khi nào được
#       điền đáp số. Bump ở đây là theo NGHĨA ĐEN của luật (đổi `skills/*.md` ⇒
#       bump), không phải vì có cache cần dọn: v39 chưa từng chạy live nên chưa
#       mục nào tồn tại. Giữ luật đúng cả khi nó rẻ mới là cách nó còn đúng lúc
#       đắt.
#   41 (2026-08-25, Wave 4): mô tả trường `container`/`witness` trong schema
#       `analyze` nay THEO MIỀN. Bản cũ bắt snake_case cho cả hai miền — đúng ở
#       Tin học, sai ở hình học, nơi điểm gọi bằng CHỮ HOA. Phase 5.5 đo được
#       `geo_01`: hợp đồng khai `witness='m'`, chương trình khai `M`, C₁a từ
#       chối, và cả hai lượt LLM đều làm ĐÚNG luật được giao — luật thì mâu
#       thuẫn. Mô tả trường là bề mặt prompt (đi thẳng vào structured output),
#       nên phân tích cache dưới mô tả cũ vẫn trả `witness` hạ chữ thường.
#   42 (2026-08-25): ĐỊNH TUYẾN MIỀN nối vào đường sản phẩm. Trước bản này
#       `_semantic_route_attempt` gọi `stage_semantic_analyze(text, api_key)`
#       không có `domain`, và `stage_semantic_program` viết cứng
#       `load_skill("semantic_program")` — nên đề hình học đi qua sản phẩm được
#       ĐỌC và VIẾT bằng prompt Tin học, dựng không nổi IR, rồi rơi xuống
#       classifier và hiện "NGOÀI DANH MỤC MÔ PHỎNG". Đây là bump theo nghĩa
#       "policy định tuyến đổi", và nó có cache thật cần dọn: mọi đề hình học đã
#       gửi đều đang mang một lời từ chối trong bảng cache. Không bump thì bản
#       vá này đọc như không ăn thua ngay trên chính các đề nó nhắm tới — đúng
#       hồi quy câm mà luật bump sinh ra để chặn.
#   43 (2026-08-25): IR thêm biểu thức `intersect_line_line`. Thẻ văn phạm SINH
#       TỪ `contract.py` nên nó tự có mặt trong user message của
#       `semantic_program` — tức bề mặt prompt ĐÃ ĐỔI mà không ai sửa một file
#       `.md` nào. Đúng ca mà luật "đổi prompt ⇒ bump" nhắm tới, và là ca dễ
#       quên nhất vì thay đổi nằm ở một model Pydantic.
#   45 (2026-08-26, Phase 6.6): IR thêm câu lệnh `construct_polygon`. Thẻ văn
#       phạm sinh từ `contract.py` nên bề mặt prompt đổi — cùng ca với bump 43,
#       và vẫn là ca dễ quên nhất vì thay đổi nằm ở một model Pydantic.
#
#       Có cache thật cần dọn: mọi đề hình học đã phân tích đều mang một chương
#       trình sinh dưới hợp đồng CŨ, nơi "đáy ABCD" không có cách nói nào hợp lệ.
#   46 (2026-08-26, Phase 6.8): `ConstructPointStmt.expr` thu hẹp từ `ValueExpr`
#       xuống `PointExpr` — năm phép dựng sinh ra một ĐIỂM. Hợp đồng trước đó
#       CHO PHÉP `arith`/`literal`, tức cho phép đúng thứ engine cấm, và mô hình
#       tin hợp đồng: `construct_point C = arith(B + D)` xuất hiện ở HAI vòng đo
#       độc lập. Thẻ văn phạm nay gọi trường ấy là "phép dựng ĐIỂM" thay vì
#       "biểu thức" ⇒ bề mặt prompt đổi.
#   56 (2026-08-31, prompt bias + synthesis cleanup): thẻ văn phạm nay THEO
#       MIỀN — đề hình học nhận bản thu hẹp (không IR Tin học, không
#       `visual_bindings`) và, lần đầu, KIỂU TOÁN HẠNG của từng phép đo. Cộng
#       hai bản vá bề mặt: `construct_plane.through` từng được giới thiệu là
#       `[x,y,z]` toạ độ trong khi nó nhận TÊN ba điểm, và bảng prompt từng
#       gắn chữ "nhị diện" cạnh `angle_cos` khiến mô hình chọn nó theo từ khoá
#       đề — 14 lượt hỏng, 220.898 token trong AUDIT. Envelope cache sinh dưới
#       bề mặt cũ đến từ một hệ dạy sai kiểu; trả lại là phục vụ chính lỗi đó.
#   57 (2026-09-01, angle measure semantics repair): `angle_cos_sq` từng trả
#       **sin²** cho cặp (đường, mặt) và **cos²** cho ba cặp còn lại — một tên,
#       hai đại lượng. Nay cos² ở cả bốn cặp (`measure.cos_sq_giua`). Đây là
#       đổi KẾT QUẢ, không chỉ đổi lời: `fp_5` cùng một JSON cho 1/3 trước và
#       2/3 sau. Cộng với việc bề mặt tổng hợp thôi quảng cáo từ vựng nghĩa vụ
#       (`perpendicular`/`parallel`/`coplanar`) mà schema không có ô nhận.
#       Envelope cache sinh dưới luật cũ mang số đo góc đường–mặt SAI ĐẠI
#       LƯỢNG — trả lại mù là phục vụ đúng con bug này.
#   58 (2026-09-01, IR first-binding contract): thẻ hình học **chưa bao giờ**
#       liệt kê `construct_point` — nó dẫn từ `_TOAN_HANG_LENH`, bảng cố ý
#       không chứa câu lệnh ấy. Mô hình vì thế dựng mọi điểm phụ bằng
#       `assign M = midpoint(...)`, lối duy nhất nó thấy, và lối ấy chết ở
#       runtime (`CLEAN_BASELINE_V1`: 4/6). Nay thẻ dẫn từ `_KIEU_DUNG` nên có
#       đủ sáu `construct_*`, và `assign` hình học được chuẩn hoá thành dạng
#       chuẩn tắc trước khi chạy. Envelope cache sinh dưới thẻ cũ đến từ một hệ
#       giấu mất một câu lệnh.
#   59 (2026-09-01, general point translation): thêm `translate(point3,
#       vector3) → point3` vào `PointExpr` và `ValueExpr`. Đây là NĂNG LỰC MỚI,
#       không phải đổi lời: `SYNTHESIS_STABILITY_K3` đo được 10 lần mô hình
#       viết `construct_point X = arith(+, var(P), vector_from_points(A,B))`
#       rồi chết ở schema, và `audit_translation_gap.py` chứng minh từ văn phạm
#       rằng KHÔNG phép sinh điểm nào nhận vectơ — `vector3` là kiểu chỉ-ghi.
#       Envelope cache sinh dưới hợp đồng cũ đến từ một hệ không dựng nổi đỉnh
#       tịnh tiến; trả lại là phục vụ đúng khoảng trống vừa lấp.
#   61 (2026-09-02, semantic presentation metadata authority): hợp đồng CẢNH
#       đổi — `label` thôi rơi về `id`, thêm `notation`, `vector3` giữ kiểu khai
#       thay vì đi dưới lốt `point3`, và `events[].object` thôi chở sentinel
#       `"system"`. Không một năng lực hình học nào mới, không đổi lược đồ
#       model-facing, không đổi một con số nào.
#       Bump vì cache giữ **nguyên cả envelope**: một đề đã phân tích sẽ được
#       trả lại với `label = "khoang_cach_hs"` và vectơ vẽ thành chấm — tức
#       phục vụ đúng bề mặt vừa sửa, và sửa xong trông như không ăn thua.
#   62 (2026-09-02, G4 construction expressiveness bridge): thêm ĐÚNG MỘT
#       biểu thức vào văn phạm model-facing — `plane_perpendicular_to_line`
#       (điểm + đường → mặt phẳng). Ba phép cùng nhóm trong kernel KHÔNG được
#       thêm vì cổng hợp thành chứng minh IR cũ đã diễn đạt được chúng.
#       Envelope cache sinh dưới thẻ cũ đến từ một hệ **không nói nổi** mặt
#       phẳng qua một điểm vuông góc một đường: mọi phép sinh điểm của IR bảo
#       toàn bao affine, nên ba điểm lấy được luôn thẳng hàng. Trả lại mù là
#       phục vụ đúng khoảng trống vừa lấp — cùng lý do bump 58 và 59.
#   63 (2026-09-03, display name authority leftover): `SceneObject` thêm hai
#       trường hiển thị — `reference` (cách gọi ngắn khi vật bị nhắc trong câu
#       của vật khác) và `role` (*"vật này là gì"*). Cả hai do tầng ngữ nghĩa
#       quyết; trước đó `role` được dựng ở **frontend** bằng một bảng
#       `producer → tiếng Việt` thứ hai, nay đã gỡ.
#       Bump vì envelope thành công đã cache **thiếu hai trường ấy**: trả lại
#       thì ô soi rỗng dòng vai trò và *"Dựa trên"* lùi về nhãn dài. Khác wave
#       G3, nơi không envelope thành công nào đổi byte nên KHÔNG bump.
#       64: văn phạm model-facing thêm phép đo `area` (`polygon3` · `section`).
#       Cache giữ **cả envelope**, không chỉ lượt phân tích — nên một đề hỏi
#       *"tính diện tích thiết diện"* đã phân tích dưới thẻ cũ sẽ mãi mãi trả
#       về một mô phỏng KHÔNG có phép đo ấy, vì hệ sinh ra nó chưa diễn đạt
#       được diện tích. Đúng loại hồi quy câm mà con số này tồn tại để chặn.
#       65: HỌ HÌNH HỌC MỚI trong văn phạm model-facing — `construct_curved_
#       solid`, `intersect_plane_curved`, `radius`, `lateral_area`, và `volume`
#       nhận thêm `curved_solid`. Envelope đã cache đến từ một hệ **không có
#       khái niệm khối cong**, và cả những chương trình không cong cũng được
#       sinh dưới một hợp đồng khác. Cache giữ CẢ envelope, nên không bump là
#       phục vụ mãi kết quả của một phiên bản đã không còn.
#       66: prompt sinh ngữ nghĩa thôi TỪ CHỐI hình cong. Trước bản này nó bảo
#       mô hình nói thẳng *"không diễn đạt được"* với mặt cầu/trụ/nón, nên mọi
#       envelope đã cache cho một đề hình cong là một LỜI TỪ CHỐI — sinh ra bởi
#       một hệ nay dựng được chính hình ấy. Không bump là phục vụ mãi lời từ
#       chối đó. Băm năng lực KHÔNG đổi: wave này không thêm phép nào.
#       67: CỔNG PHỦ đổi phán quyết. `OBLIGATION_KINDS` cho nghĩa vụ ĐO nay
#       dẫn từ `measure_contract`, nên `volume` nhận `curved_solid` và `angle`
#       nhận `vector3`. Hợp đồng gửi cho mô hình KHÔNG đổi một byte — nhưng
#       một chương trình TỪNG bị `REQUESTED_OPERATION_UNCOVERED` nay chạy
#       trọn. Envelope đã cache cho những đề ấy là một LỜI TỪ CHỐI của một hệ
#       không còn tồn tại.
#       68: taxonomy nghĩa vụ thêm `radius`, và lược đồ `analyze` đổi theo
#       (2145 → 2155 byte). Một đề hỏi bán kính TỪNG được phân tích thành
#       nghĩa vụ `distance` — nay thành `radius`. Envelope đã cache mang nghĩa
#       vụ SAI so với hệ hiện tại, và cổng phủ phán quyết trên chính nghĩa vụ
#       ấy. Không bump là phục vụ mãi một bản phân tích lệch.
#       69: `check_radius` vào `GEOMETRY_CHECKERS`. Hợp đồng gửi cho mô hình
#       KHÔNG đổi một byte — nhưng PHÁN QUYẾT SẢN PHẨM đổi: một đề hỏi bán
#       kính đã cache mang `servable=False` (verification_gap), trong khi hệ
#       hiện tại kiểm chứng được và phục vụ được. Trả lại envelope cũ là nói
#       với học sinh rằng hệ không dám phát một đáp số nó đã kiểm xong.
#       70: prompt sinh chương trình hình học đổi (ecgônômi hợp thành). Đây là
#       loại bump KINH ĐIỂN nhất — cache khoá theo *text đã chuẩn hoá +
#       CACHE_VERSION*, nên đề cũ sẽ trả về chương trình sinh bởi PROMPT CŨ.
#       Cụ thể: prompt cũ cho phép khai toạ độ cho điểm đề không nêu, và 5/8
#       ca hỏng của V1+V2 hỏng đúng vì thế. Không bump là đo prompt mới bằng
#       kết quả prompt cũ, và tự kết luận rằng sửa prompt chẳng thay đổi gì.
#       71: `check_volume` nhận `curved_solid` (`VOLUME_VERIFICATION_BRIDGE`).
#       ĐÚNG TIỀN LỆ 69, chỉ đổi tên lượng đo: model-facing KHÔNG đổi một byte
#       (bốn vân tay prompt/thẻ/hai lược đồ giữ nguyên), nhưng PHÁN QUYẾT SẢN
#       PHẨM đổi — envelope đã cache cho đề hỏi thể tích khối cong mang
#       `servable=False` (postcondition_violated: 'cần một `solid`') trong khi
#       hệ hiện tại kiểm chứng được và phục vụ được. Đây chính là `ball_1` của
#       probe §18: engine ra `V = 288π` rồi bị chặn. Trả lại envelope cũ là nói
#       với học sinh rằng hệ không dám phát một đáp số nó đã kiểm xong.
#       Cùng bump: `parse_exact` nay đọc được π, nên giá trị MONG ĐỢI của đề
#       (`params["value"]`, một ô STRING) lần đầu tiên so được với đáp số khối
#       cong. Trước đó mọi `288π` rơi về `None` = "không có gì để so", tức cổng
#       C₂ fail OPEN trên đúng họ bài này. Envelope cũ sinh dưới cổng fail-open.
#       72: dữ kiện đề VÔ HƯỚNG được chuẩn hoá về miền số chính xác khi nạp bộ
#       nhớ (`SCALAR_FACT_VISIBILITY`). Model-facing KHÔNG đổi một byte, năng
#       lực hình học KHÔNG đổi — nhưng PHÁN QUYẾT SẢN PHẨM đổi, và đổi theo
#       đúng hướng tiền lệ 69/71: envelope đã cache cho một đề hình học có dữ
#       kiện vô hướng (`IA = 6`, `R = 13`, `h = 8`) mang `servable=False` với
#       `learner_surface_incomplete`, trong khi hệ hiện tại phục vụ được.
#       Cổng ấy TRƯỚC ĐÂY không thoả mãn được: thẻ cấm mô hình khai binding,
#       thẻ hình học không phơi `visual_bindings`, và vô hướng nằm trong bộ nhớ
#       dưới dạng chuỗi nên không vị từ nào nhận ra nó là đại lượng. Trả lại
#       envelope cũ là phát mãi một lời từ chối mà hệ không còn đưa ra.
#       73: thẻ văn phạm hình học nay mang NHÃN LOẠI trên từng dòng phép
#       (`CARD_CATEGORY_AFFORDANCE`) — `[LỆNH]` / `[BIỂU THỨC→assign]`. Đây là
#       BỀ MẶT MÔ HÌNH đổi, đúng loại bump 65 (họ hình cong vào văn phạm) và 70
#       (prompt sinh đổi), và lý do y hệt bump 70: cache khoá theo *text đã
#       chuẩn hoá + CACHE_VERSION*, nên một đề đã cache sẽ trả lại chương trình
#       sinh bởi THẺ CŨ. Không bump là đo thẻ mới bằng kết quả thẻ cũ rồi kết
#       luận rằng sửa thẻ chẳng thay đổi gì.
#       Năng lực hình học KHÔNG đổi (`stable_capability_hash` giữ nguyên), lược
#       đồ và prompt cũng không — chỉ `grammar_card` trong vân tay môi trường.
#       74: mỗi ô toán hạng trên thẻ nay in kèm VAI TRÒ, đọc từ
#       `Field(description=…)` (`OPERAND_ROLE_HINTS`). Cùng loại và cùng lý do
#       với bump 73: bề mặt mô hình đổi, mà cache khoá theo *text đã chuẩn hoá
#       + CACHE_VERSION*, nên một đề đã cache sẽ trả lại chương trình sinh bởi
#       THẺ CŨ — và ta sẽ đo thẻ mới bằng kết quả thẻ cũ.
#       Kèm theo: `MidpointExpr.a/b` sửa mô tả `điểm đầu/cuối` → `điểm 1/2`.
#       `midpoint` là phép KHÔNG THỨ TỰ (kernel: `midpoint(A,B)==midpoint(B,A)`)
#       nên lối định hướng là SAI; nó chỉ vô hại khi mô tả còn nằm trong lược đồ
#       (không gửi đi), và từ nay thẻ in nó ra. NGÔN NGỮ CHẤP NHẬN không đổi —
#       lược đồ bỏ `description` khớp byte-đối-byte với bản trước.
#       75: hợp đồng BUỘC TÊN giữa nghĩa vụ và vật được đo
#       (`BALL_CENTER_RADIUS_EXPRESSIVENESS_DESIGN`). Không phải bump loại
#       73/74 — BỀ MẶT MÔ HÌNH KHÔNG ĐỔI MỘT BYTE: `grammar_card`,
#       `synthesis_schema`, `analyze_schema`, prompt và `stable_capability_hash`
#       đều giữ nguyên băm (đo trước/sau, xem `docs/OBLIGATION_BINDING_CONTRACT.md`).
#       Đây là bump loại 69/71/72: PHÁN QUYẾT SẢN PHẨM đổi trong khi hợp đồng
#       đứng yên. Ba lỗ được bịt, cả ba đều biến một chương trình ĐÚNG thành
#       một lượt từ chối:
#         · cổng phủ đọc `memory_declarations` rồi coi đó là toàn bộ chương
#           trình ⇒ mọi vật dựng bằng `construct_*` mà mô hình không khai đều
#           vô hình với nó (runtime và `kiem_tinh` thì vẫn thấy);
#         · `_producers` và `_phu_thuoc` liệt kê tay, bỏ sót
#           `construct_curved_solid` (thêm 2026-09-03) ⇒ witness dựng từ khối
#           cong bị kết luận "không có producer" / "khai đáp án chứ không tính";
#         · không luật nào nối `obligation.container` với vật thật sự mang số
#           đo khi vật ấy là vật DẪN XUẤT đề không đặt tên (mặt cầu ngoại tiếp).
#       Envelope đã cache cho những đề ấy mang `servable=False` +
#       `requested_operation_uncovered`, trong khi hệ hiện tại chạy tới `served`.
#       Đo được: `circumsphere` (`probe-contract-waves-2`) — cùng chương trình,
#       không sửa một byte, nay trả `R = √3`. Trả lại envelope cũ là phát mãi
#       một lời từ chối mà hệ không còn đưa ra.
#       76: đồ thị phụ thuộc của vật DẪN XUẤT trở lại cảnh
#       (`GEOMETRIC_DEPENDENCY_VISIBILITY_BRIDGE`). Cùng loại 69/71/72/75 — bề
#       mặt mô hình đứng yên, ĐẦU RA SẢN PHẨM đổi. Đo trực tiếp trên envelope
#       `circumsphere` trước/sau: payload `scene3d` đổi 9710 → 9745 byte, và
#       **chỉ** ở `objects[].depends` của đúng bốn vật (`D`, `M`,
#       `circumsphere`, `R`); `events`, `free_objects` và mọi trường khác khớp
#       byte-đối-byte.
#       `dependency_graph` lọc cạnh qua `memory_declarations`, nhưng
#       `construct_*` ghi thẳng `memory[target_var]` mà không cần khai báo —
#       nên mọi cạnh trỏ tới một vật dẫn xuất bị coi là "tên ma" rồi lọc mất.
#       Envelope đã cache vì thế chở một đồ thị ĐỨT: bấm vào đáp số `R` không
#       sáng một vật nào, trong khi chuỗi dựng thật có 10 vật. Trả lại nó là
#       phục vụ mãi một cảnh không truy ngược được — đúng thứ bất biến "học
#       sinh thấy được quá trình dựng" tồn tại để bảo đảm.
#       77: khối cầu khai được bằng TÂM + BÁN KÍNH
#       (`CENTER_RADIUS_CURVED_CONSTRUCTION_FOUNDATION`). Đây là bump loại
#       65/70/73/74 — **BỀ MẶT MÔ HÌNH ĐỔI THẬT**, khác hẳn 75/76 (đầu ra đổi,
#       hợp đồng đứng yên). Đo trước/sau: `grammar_card` e0790ba8 → 24e550ad ·
#       `synthesis_schema` 8e47707d → 82dbff3f · `capability` 5b61b9ea →
#       8cb3d508. `prompts` và `analyze_schema` KHÔNG đổi — thẻ đã truyền đạt
#       đủ hợp đồng, nên không phải sửa một chữ văn xuôi nào.
#       Lỗ nó bịt: ba điểm neo KHÔNG diễn đạt nổi *"mặt cầu tâm O bán kính 13"*.
#       Chứng minh từ chữ ký runtime — không phép dựng nào sinh một ĐIỂM từ một
#       điểm và một ĐỘ DÀI. Mô hình buộc phải bịa điểm vành và grounding từ
#       chối đúng (`UNANCHORED_DERIVED_ASSUMPTION`, ca `ball_2`,
#       `curved-acceptance-v1/v2`). Để engine tự dựng điểm ấy cũng bất khả:
#       định lý ba bình phương hữu tỉ ⇒ `r² = 7` không có điểm vành hữu tỉ nào.
#       Cache: đề cũ đã phân tích sẽ trả lại chương trình sinh bởi THẺ CŨ — thẻ
#       không có ô `radius` — nên đo thẻ mới bằng kết quả thẻ cũ rồi kết luận
#       "sửa thẻ chẳng thay đổi gì". Đúng lý do bump 70 và 73.
#       78: `area` + `lateral_area` thành NGHĨA VỤ
#       (`ANALYZE_OBLIGATION_SURFACE_COMPLETION`). Bump loại 68 — **lược đồ
#       ANALYZE đổi**, và đây là lần đầu từ 68 mà nó đổi: `analyze_schema`
#       a4d5ed7c → 515001b5, `capability` 8cb3d508 → 85bd3167. `grammar_card`,
#       `synthesis_schema` và `prompts` KHÔNG đổi một byte — IR không mở thêm
#       phép nào, chỉ hợp đồng ANALYZE có thêm hai từ để hỏi.
#       Vì sao phải bump: envelope đã cache chở một `RequestContract` sinh dưới
#       enum CŨ — enum không có hai kind ấy — nên một đề hỏi diện tích đã phân
#       tích trước đây mang hợp đồng **thiếu đúng nghĩa vụ đề hỏi**, và mọi cổng
#       phía sau phán quyết trên hợp đồng ấy. Đúng tiền lệ 68 (`radius` vào
#       taxonomy làm lược đồ analyze đổi 2145 → 2155 byte).
#       Đo được trước khi sửa: pool V3 dùng `area` 8 lượt · `lateral_area` 6
#       lượt; 14/18 ca dương mất ít nhất một nghĩa vụ, 7/9 ô dương chết. Sau
#       sửa: 18/18 ca phát được, 0/9 ô chết.#       80: nghĩa vụ `area` của KHỐI CẦU quy về `lateral_area`
#       (`CURVED_OBLIGATION_SURFACE_ALIGNMENT`). Mặt cầu không có đáy nên hai
#       câu là một số; trụ/nón GIỮ phân biệt. Bump vì **policy định tuyến** đổi
#       — cổng phủ nay nhận một nghĩa vụ nó từng bác.
#       ⚠️ Kiểm cache đã làm, và nó cho kết quả NGƯỢC với dự đoán thường gặp:
#       KHÔNG có envelope cũ nào hoá sai, vì `main.py` chỉ cache khi
#       `status == "ok"` — bản TỪ CHỐI chưa bao giờ được cache. Bump theo LUẬT
#       (đổi policy định tuyến), không phải để dọn rác; ghi ra để lần sau không
#       ai phải suy lại. Lược đồ, thẻ văn phạm, prompt và `stable_capability_
#       hash` đều KHÔNG đổi.
#       81: witness của nghĩa vụ ĐẠI LƯỢNG được kiểm qua CÂU LỆNH sinh ra
#       nó (`CURVED_DISTANCE_WITNESS_VERIFICATION`). Hai chiều đổi, và chiều
#       thứ hai mới là lý do bump:
#         · NỚI  — `distance(container=<khối>, witness=l)` nay chứng thực được
#                  khi `l = measure(distance, of=T, wrt=A)` và `T`,`A` nằm
#                  trong bao đóng dựng của khối. Chiều này KHÔNG cần bump: bản
#                  từ chối chưa bao giờ được cache.
#         · THU HẸP — `_theo_witness_do` chỉ còn đồng nhất chủ thể cho phép đo
#                  MỘT toán hạng. Một chương trình từng qua NHỜ bí danh quan hệ
#                  ấy nay bị bác, nên một envelope ĐÃ CACHE có thể phục vụ thứ
#                  hệ hiện tại sẽ từ chối. Đó là stale thật ⇒ bump.

#       86: THẺ VĂN PHẠM đổi — hai dòng, hợp nhất hai delta đã đo riêng
#       (`MINIMAL_CARD_CONSOLIDATION_AND_FRESH_CONFIRMATION`). Ô `ratio` nay
#       định nghĩa `t` thay vì mang nhãn `tên`; thêm một dòng `Xuất xứ:` nói ba
#       ô xuất xứ dùng khi nào. `grammar_card` e0fbbc84 → 9685b06a; bốn thành
#       phần model-facing còn lại KHÔNG đổi một byte.
#       Vì sao phải bump — đúng lý do bump 70 và 73, không phải suy mới: cache
#       giữ CẢ envelope, nên một đề đã phân tích sẽ trả lại chương trình sinh
#       bởi THẺ CŨ. Lượt đo kế tiếp sẽ chấm thẻ mới bằng đầu ra của thẻ cũ rồi
#       kết luận "sửa thẻ chẳng thay đổi gì" — đúng cái bẫy mà hai lần bump
#       trước đã ghi lại.
#       ⚠️ Kiểm cache đã làm, kết quả như hai lần trước: KHÔNG envelope cũ nào
#       hoá SAI (`main.py` chỉ cache `status == "ok"`, và thẻ mới chỉ biến
#       từ-chối → phục-vụ, xem A0 0/2 ↔ C 2/2). Bump theo LUẬT "đầu vào của mô
#       hình đổi", không phải để dọn rác.
#       87: TỪ VỰNG HÌNH HỌC MỚI — `intersect_plane_curved_ellipse` + kiểu
#       `ellipse3` (`CURVED_MISSING_FAMILY_ROADMAP_AND_OBLIQUE_CYLINDER_
#       ELLIPSE_FOUNDATION`). BA thành phần model-facing đổi:
#       `grammar_card` 9685b06a → 4b435fbb · `synthesis_schema` 8c57c9de →
#       d69661ce · `capability` 85bd3167 → e0214b77. `prompts` và
#       `analyze_schema` KHÔNG đổi một byte — nghĩa vụ `area` đã có từ 78, chỉ
#       tập kiểu chủ thể của nó rộng ra.
#       Vì sao phải bump — đúng lý do bump 70 và 73, không phải suy mới: cache
#       giữ CẢ envelope, nên một đề đã phân tích sẽ trả lại chương trình sinh
#       bởi THẺ CŨ — thẻ KHÔNG có phép elip và KHÔNG liệt kê `ellipse3` trong
#       các kiểu khai được. Đo từ vựng mới bằng đầu ra của thẻ cũ rồi kết luận
#       "thêm phép chẳng thay đổi gì" là đúng cái bẫy hai lần bump ấy đã ghi.
#       Thêm một lý do độc lập, cùng hạng với bump 68/78: **lược đồ gửi cho mô
#       hình đổi** (`synthesis_schema`), tức đầu vào của lượt sinh khác đi.
#       ⚠️ Kiểm cache đã làm: KHÔNG envelope cũ nào hoá SAI. `main.py` chỉ cache
#       `status == "ok"`, và wave này chỉ biến từ-chối → phục-vụ (chương trình
#       cắt xiên trước đây chết ở `execution` với
#       `CURVED_SECTION_OUTSIDE_V1_CLOSURE`). Bump theo LUẬT "đầu vào của mô
#       hình đổi", không phải để dọn rác.
#       88: POLICY ĐỊNH TUYẾN đổi — `co_duong_thuc_thi` nay nhận bốn nghĩa vụ
#       nó từng bác (`SCOPE_GATE_QUANTITY_OBLIGATION_CLUE_REPAIR_AND_ELLIPSE_
#       CONFIRMATION` Pha A). `_MANH_MOI_NGHIA_VU` thêm `area` · `lateral_area`
#       · `radius` · `section_matches` — cả bốn **vừa analyze phát được vừa có
#       checker** từ lâu, nên cổng đang fail-closed một LỚP bài mà hệ giải được.
#       ⚠️ Kiểm cache đã làm, kết quả GIỐNG bump 80: **KHÔNG envelope cũ nào hoá
#       sai** — `main.py` chỉ cache `status == "ok"` (dòng 746 và 781), còn lời
#       từ chối ở `scope` mang `status == "unsupported"` nên **chưa bao giờ vào
#       cache**. Không có row stale nào để dọn.
#       ⚠️ SÁU băm model-facing **không đổi một byte**: prompts · grammar_card ·
#       synthesis_schema · analyze_schema · capability · semantic_environment.
#       Bề mặt mô hình đứng yên; thứ đổi là ĐƯỜNG VÀO.
#       Bump theo **LUẬT** (`CLAUDE.md §3`: đổi policy định tuyến ⇒ bump), đúng
#       tiền lệ 80 — không phải để dọn rác. Lý do luật ấy tồn tại: một đề từng
#       bị từ chối nay được phục vụ, và `CACHE_VERSION` là thứ duy nhất nói
#       được *"kết quả này sinh dưới luật định tuyến nào"*.
#       89: LƯỢC ĐỒ GỬI CHO MÔ HÌNH ĐỔI — thêm ĐÚNG MỘT câu lệnh,
#       `construct_plane_from_equation` (`PLANE_FROM_EQUATION_REPRESENTATION`).
#       Ba băm model-facing đổi: `grammar_card` 4b435fbb → 285292fe ·
#       `synthesis_schema` d69661ce → 6ccef323 · `capability` e0214b77 →
#       4b1e2f80. `prompts` và `analyze_schema` KHÔNG đổi một byte — hợp đồng
#       `SourceInvariant` do SERVER sở hữu và không bao giờ được gửi đi.
#       Cùng hạng bump 68/78/86/87, và **thêm một lý do MẠNH HƠN mọi lần
#       trước**: wave này đổi cả PHÁN QUYẾT, không riêng đầu vào. Bất biến
#       `plane_equation` mới có thể bác một chương trình mà v88 đã phục vụ —
#       hình dựng ra không tỉ lệ với phương trình đề cho — nên một envelope
#       `ok` cache dưới v88 có thể là thứ hệ HÔM NAY từ chối.
#       ⚠️ Kiểm cache đã làm: đây KHÔNG phải ca "chỉ biến từ-chối → phục-vụ"
#       như bump 87 hay 88. Chiều ngược lại có thật, nên phải MISS để đề được
#       phán lại dưới luật mới — đúng nghĩa gốc của
#       `test_cache_version_9_cu_bi_invalidate_sau_bump_10`.
#       90: BỀ MẶT MÔ HÌNH đổi — `construct_curved_solid.height` nay là một
#       toán hạng CÓ KIỂU (`CURVED_SCALAR_AXIS_SCALE_REPAIR`). Một dòng thêm
#       vào `_TOAN_HANG_LENH` kéo theo `hoisting.O_TEN`, thẻ văn phạm và
#       `coverage_gate._phu_thuoc` — cả ba đều DẪN XUẤT từ bảng ấy.
#       HAI băm model-facing đổi: `grammar_card` 285292fe → 2cc55280 (thẻ nay
#       in `height?:tên<scalar|float|int>[ĐẠI LƯỢNG chiều cao…]` thay vì
#       `height?:tên` trần) · `capability` 4b1e2f80 → 72edf39f (`_TOAN_HANG_
#       LENH` nằm trong `stable_capability_hash`). `prompts`,
#       `analyze_schema` và `synthesis_schema` **KHÔNG đổi một byte** — lược
#       đồ Pydantic vốn đã có ô `height`; thứ đổi là những gì hệ KIỂM và
#       những gì mô hình ĐỌC THẤY về ô ấy.
#       ⚠️ CHIỀU thay đổi của envelope, đo chứ không suy: **rejected → served**
#       (hình trụ khai bằng `radius + height` trước đây luôn bị
#       `CURVED_ELLIPSE_CROSSES_CAP` oan, nay cắt ra elip đúng). KHÔNG có
#       chiều served → rejected: bản vá chỉ NỚI phép kiểm đáy trên, còn phần
#       siết (`height` bị kiểm kiểu tĩnh) chỉ đổi chỗ chết của một chương
#       trình vốn đã vỡ ở `execution` — cả hai trạng thái đều không `ok`, nên
#       không envelope `ok` nào hoá sai.
#       Bump theo LUẬT *"đầu vào của mô hình đổi"*, cùng hạng 86/87/89 — không
#       phải để dọn rác.
#       91: THẺ VĂN PHẠM đổi — thêm dòng `Khối cong:`
#       (`CURVED_RADIUS_SLOT_AFFORDANCE_ADJUDICATION`, Nhánh A). Dòng ấy nói
#       HAI mệnh đề mà validator cưỡng chế nhưng thẻ chưa diễn đạt: mỗi cặp
#       `rim_point`/`radius` và `apex_or_top`/`height` chọn ĐÚNG MỘT, và đề
#       cho bằng SỐ thì dùng ô đại lượng.
#       ĐÚNG MỘT băm model-facing đổi: `grammar_card` 2cc55280 → cc105e4f.
#       `prompts`, `analyze_schema`, `synthesis_schema`, `capability` KHÔNG đổi
#       một byte — wave này KHÔNG thêm phép, KHÔNG thêm kiểu, KHÔNG đổi luật
#       hợp lệ. Nó chỉ nói ra một luật đã có.
#       Vì sao bump — đúng lý do bump 70/73/86: cache giữ CẢ envelope, nên một
#       đề đã phân tích sẽ trả lại chương trình sinh bởi THẺ CŨ, và lượt đo kế
#       tiếp sẽ chấm thẻ mới bằng đầu ra của thẻ cũ.
#       ⚠️ Kiểm cache: KHÔNG envelope `ok` nào hoá sai — luật hợp lệ không đổi,
#       nên mọi chương trình từng `served` vẫn `served`. Bump theo LUẬT *"đầu
#       vào của mô hình đổi"*, không phải để dọn rác.
#       92: **BUMP ĐỂ DỌN RÁC — lần đầu tiên, và phải nói thẳng như vậy.**
#       (`NONCONVEX_POLYHEDRON_VOLUME_FOUNDATION`). Mọi bump từ 68 tới 91 đều
#       vì *"đầu vào của mô hình đổi"*. Lần này SÁU băm model-facing **đứng yên
#       từng byte**: prompts `55ac1ca6` · grammar_card `cc105e4f` ·
#       synthesis_schema `6ccef323` · analyze_schema `515001b5` · capability
#       `72edf39f` · semantic_environment `a483ced9`. Bề mặt mô hình KHÔNG đổi.
#       Thứ đổi là ĐÁP SỐ. `volume_polyhedron` cũ cộng `volume_tetrahedron`,
#       tức lấy `abs` cho TỪNG tứ diện; với khối LÕM phần lõm phải đóng góp ÂM
#       để trừ đi, nên nó ra `28` thay vì `20`.
#       ⚠️ Kiểm cache đã làm, và kết quả NGƯỢC với bump 87/88/90/91: đây không
#       phải ca "chỉ từ-chối → phục-vụ". Đo ở mức route
#       (`test_nonconvex_polyhedron_volume.py::test_30_TIEM_7`): bản cũ trả
#       `servable=True`, `envelope.status == "ok"`, `V = 28`. `main.py` cache
#       CẢ `envelope_json` (dòng ~834), nên một row sinh trước bản vá sẽ đọc
#       to `28` dưới cùng `CACHE_VERSION` và không cổng nào chặn nó.
#       Chiều thứ hai, cũng có thật: **served → rejected**. Phép soát từng mặt
#       (`kiem_mat_phang_don`) thêm hai mã — `POLYHEDRON_FACE_NOT_SIMPLE` cho
#       mặt tự cắt (đo được: chu trình nút `A→C→B→D→E` từng được phục vụ với
#       `V = 4`) và `POLYHEDRON_FACE_NOT_PLANAR` cho mặt không phẳng.
#       Hai chiều ấy cộng lại là đúng nghĩa gốc của
#       `test_cache_version_9_cu_bi_invalidate_sau_bump_10`: row cũ **PHẢI**
#       miss, không phải chỉ nên miss.
#       93: PHÁN QUYẾT ĐỔI, bề mặt mô hình KHÔNG đổi — lần thứ HAI liên tiếp
#       (`POINT_COORDINATE_SOURCE_INVARIANT`). Sáu băm model-facing đứng yên
#       từng byte: prompts `55ac1ca6` · grammar_card `cc105e4f` ·
#       synthesis_schema `6ccef323` · analyze_schema `515001b5` · capability
#       `72edf39f` · semantic_environment `a483ced9`.
#       Thứ đổi: `SourceInvariant(kind="point_coordinate")` — đề cho toạ độ
#       một điểm thì trạng thái hình học CUỐI phải chứa đúng toạ độ ấy.
#       Trước bản vá, `source_fact_id` được kiểm SỰ TỒN TẠI mà không kiểm SỰ
#       KHỚP: đề cho `B(6,0,0)`, chương trình khai `B(99,7,0)`, trích một fact
#       CÓ THẬT ⇒ `served` với `V = 540` thay vì `45`.
#       ⚠️ CHIỀU: **served (số SAI) → rejected**. Đây là chiều nguy hiểm, và
#       nó được chứng minh bằng một ROW THẬT chứ không bằng lập luận —
#       `scripts/proof_cache_row_point_coordinate.py`, artifact
#       `PROOF_CACHE_ROW.json`: một row `status="ok"` mang `V = 540` vẫn
#       **HIT** dưới v92, và **MISS** sau bump. Row cũ PHẢI miss, không phải
#       chỉ nên miss — đúng nghĩa gốc của
#       `test_cache_version_9_cu_bi_invalidate_sau_bump_10`.
#       94: BỀ MẶT MÔ HÌNH ĐỔI — `intersect_plane_curved_ellipse` nay nhận cả
#       hình NÓN (`OBLIQUE_CONE_SECTION_FOUNDATION`). Trở lại đúng hạng bump
#       *"đầu vào của mô hình đổi"* sau hai lần 92/93 vì phán quyết.
#       HAI băm model-facing đổi: `grammar_card` cc105e4f → 6cbba188 (ô gợi ý
#       `solid` nay nói *"hình trụ hoặc hình nón"*) · `synthesis_schema`
#       6ccef323 → 08dae8dc (cùng chuỗi ấy là `description` của trường, nên nó
#       nằm TRONG lược đồ gửi đi). `prompts`, `analyze_schema`, `capability`
#       KHÔNG đổi một byte — wave không thêm phép, không thêm kiểu.
#       ⚠️ Kiểm cache đã làm: chiều là **rejected → served** và CHỈ chiều ấy.
#       Nón cắt xiên trước đây luôn chết ở `CURVED_ELLIPSE_OUTSIDE_V1_CLOSURE`,
#       tức chưa từng có envelope `ok` nào; đường hình TRỤ không đổi một bit
#       (`test_oblique_cylinder_ellipse` 30 pass). Nên KHÔNG envelope `ok` nào
#       hoá sai — bump vì mô hình nay đọc một câu KHÁC về phép ấy, đúng lý do
#       bump 86/87/89/90/91.
#       95: TÊN HIỂN THỊ của `ellipse3` — bump vì **NỘI DUNG ENVELOPE `ok`
#       ĐỔI**, không vì bề mặt mô hình. Đây là hạng bump khác hẳn 86/87/89–94.
#       `display_names` thiếu ba ánh xạ cho `ellipse3` (có mặt trong
#       `MemoryType` từ 2026-09-07), nên hai ca thiết diện xiên giao ra
#       `Diện tích «đối tượng»`. Nhãn ấy nằm TRONG `scene3d.objects[].label`
#       của một envelope `status = "ok"` — đúng loại envelope ĐƯỢC cache.
#       ⚠️ Chứng minh bằng ROW THẬT (`display-name-final-polish/
#       CACHE_IMPACT.json`): ghi một row v94 mang nhãn cũ rồi gọi lại
#       `/api/analyze` ⇒ `_cache_lookup` khớp `policy_version` và route trả
#       THẲNG envelope cũ (`provider_bi_goi = 0`), nên học sinh vẫn đọc
#       `«đối tượng»` trên mã đã sửa. Bump là cách DUY NHẤT làm row ấy miss.
#       Model-facing 5/5 KHÔNG đổi — wave không chạm prompt/lược đồ/năng lực.
#       96: PHÁN QUYẾT PHỤC VỤ ĐỔI — cổng phủ nghĩa vụ TRỰC QUAN
#       (`SYNTHESIS_VISUAL_OBLIGATION_COVERAGE_GATE`). Cùng hạng với bump 95
#       (*"envelope `ok` đổi"*) nhưng NẶNG HƠN: 95 đổi một NHÃN bên trong
#       envelope `ok`, 96 đổi chính câu hỏi *"envelope này có được `ok` không"*.
#       ⚠️ Vì sao BẮT BUỘC, và vì sao không thể giữ 95 dù 5/5 băm model-facing
#       KHÔNG đổi một byte: cổng mới biến một lớp kết quả từ **served → rejected**
#       (cảnh thiếu vật mà nghĩa vụ đòi nhìn thấy — đúng ca B02 2026-09-15). Lớp
#       ấy là `status == "ok"`, tức **đúng loại envelope ĐƯỢC cache**. Và
#       `main.py` trả cache hit THẲNG (`_cache_lookup` → `return {**envelope,
#       "cached": True}`), KHÔNG chạy lại route, nên mọi row v95 sẽ đi VÒNG QUA
#       cổng mới mãi mãi. Đây là chiều ngược với bump 88/93: ở đó
#       `rejected → served` nên không row nào hoá sai (từ chối chưa bao giờ được
#       cache); ở đây `served → rejected`, nên row cũ CÓ THẬT và CÓ HẠI.
#       Bằng chứng row thật: `CACHE_SAFETY_DECISION.json`.
#       97: NỘI DUNG CẢNH TRONG ENVELOPE `ok` ĐỔI — chuẩn hoá xuất xứ thiết diện
#       (`SECTION_PROVENANCE_NORMALIZATION`). Cùng hạng với bump 95 (*"nội dung
#       envelope `ok` đổi"*), KHÁC hạng 96 (*"phán quyết phục vụ đổi"*).
#       Một vật `polygon3` có đủ bằng chứng plane–solid nay ra cảnh mang
#       `type = "section"` + `polygon` + `closed` + `section_source`. Đó là
#       `scene3d.objects[]` **bên trong một envelope `status = "ok"`** — đúng
#       loại envelope ĐƯỢC cache, và cache hit trả THẲNG không dựng lại cảnh.
#       ⚠️ Chiều đổi ở đây là **rejected → served** (cổng trực quan 96 từ chối
#       `polygon3`; sau chuẩn hoá nó được phục vụ), nên KHÔNG row nào hoá SAI —
#       lời từ chối chưa bao giờ được cache. Nhưng vẫn BẮT BUỘC bump: envelope
#       `ok` sinh dưới v96 cho một đề CÓ `section_matches` mang cảnh `polygon3`,
#       và cảnh ấy là thứ frontend KHÔNG vẽ được thiết diện. Giữ 96 là để học
#       sinh tiếp tục nhận cảnh thiếu hình trên mã đã sửa.
#       Năm băm model-facing KHÔNG đổi một byte — wave không chạm prompt, lược
#       đồ, thẻ văn phạm hay bảng năng lực.
#       98: BỀ MẶT MÔ HÌNH ĐỔI — hợp đồng `analyze` của miền hình học thêm ô
#       `geometric_relations` (`FACT_GRAPH_CONTRACT_EXTENSION`). Trở lại hạng
#       bump *"đầu vào của mô hình đổi"* (68/78/86–94), KHÁC hạng 95/97 (*"nội
#       dung envelope `ok` đổi"*) và 96 (*"phán quyết phục vụ đổi"*).
#       HAI băm model-facing đổi, và đúng hai: `analyze_schema` 515001b5 →
#       a1b9e20a · `prompts` c50c8c6b → bae5f223 (`geometry_analyze.md` thêm
#       mục mô tả ô ấy). `grammar_card`, `synthesis_schema`, `capability`
#       KHÔNG đổi một byte — wave không mở IR, không thêm phép, không thêm kiểu.
#       ⚠️ Vì sao BẮT BUỘC, đúng tiền lệ 78: envelope đã cache chở một
#       `RequestContract` sinh dưới lược đồ CŨ — lược đồ **không có chỗ nào**
#       cho quan hệ vuông góc có cấu trúc — nên một đề hình học đã phân tích
#       trước đây mang hợp đồng thiếu đúng lớp dữ kiện wave này dựng lên, và
#       `_cache_lookup` trả THẲNG envelope ấy, không chạy lại route. Khoá cache
#       là *text đã chuẩn hoá + `CACHE_VERSION`*; danh tính lược đồ KHÔNG nằm
#       trong khoá, nên bump là cơ chế duy nhất làm row cũ miss.
#       ⚠️ Chiều đổi: KHÔNG có envelope `ok` nào hoá SAI — đường mặc định vẫn
#       `LLM_ONLY` và chưa consumer nào đọc ô mới, nên cảnh và đáp số của một
#       đề cũ không đổi. Bump vì **mô hình nay đọc một câu khác về đề bài**,
#       đúng lý do bump 86/87/89–94.
#   99 (2026-09-21, ANALYZE_DEFINITIONAL_NORMALIZATION_PROMPT_FIX): BỀ MẶT MÔ
#       HÌNH đổi, và lần này đổi ĐÚNG MỘT thứ — `geometry_analyze.md` thêm một
#       gạch đầu dòng: tính chất phát biểu bằng LOẠI HÌNH (*"tam giác PQR vuông
#       tại P"*) cũng là quan hệ đề NÓI, khai `perpendicular_lines` với
#       `model_assumption = false`. `analyze_schema`, `synthesis_schema`,
#       `grammar_card`, `capability` KHÔNG đổi một byte: wave không mở IR,
#       không thêm kiểu quan hệ, không đụng lược đồ.
#       ⚠️ Vì sao BẮT BUỘC: lượt live 2026-09-21 đo được mô hình khai
#       `line(S,A) ⟂ plane(A,B,C)` nhưng BỎ SÓT `line(A,B) ⟂ line(A,C)` cho đề
#       *"ABC là tam giác vuông tại A"* — hợp đồng thiếu đúng lớp dữ kiện mà
#       tầng dựng cần, và compiler từ chối `BASE_PERPENDICULAR_RELATION_MISSING`.
#       Envelope đã cache chở chính những hợp đồng thiếu ấy. Khoá cache là
#       *text đã chuẩn hoá + `CACHE_VERSION`*, nên không bump là đo prompt mới
#       bằng kết quả prompt cũ — đúng ca của bump 70 và 86.
#   100 (2026-09-22, PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE): BỀ MẶT MÔ
#       HÌNH VÀ HỢP ĐỒNG ĐỔI — lược đồ `analyze` thêm trường `solid_topology` cho
#       lăng trụ đứng; prompt `geometry_analyze.md` thêm hướng dẫn khai cấu trúc
#       tô-pô khối lăng trụ đứng; compiler hỗ trợ họ hình học thứ hai
#       `right_triangle_base_right_prism_volume`.
#   101 (2026-09-24, RECTANGULAR_PYRAMID_PRODUCTION_CLOSURE): BỀ MẶT MÔ HÌNH ĐỔI —
#       lược đồ `analyze` mở rộng `solid_topology` hỗ trợ `pyramid` (đáy chữ nhật/vuông).
#   102 (2026-09-25, CUBOID_CUBE_PRISM_SPECIALIZATION_VERTICAL_SLICE): BỀ MẶT MÔ HÌNH ĐỔI —
#       lược đồ `analyze` mở rộng `solid_topology` hỗ trợ `lateral_structure`, `solid_subkind`,
#       `source_grounding` cho lăng trụ specialization (hình hộp chữ nhật, hình lập phương).
#   103 (2026-09-28, HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE): BỀ MẶT
#       MÔ HÌNH KHÔNG ĐỔI (fingerprint provider giữ nguyên) — bump theo lý do
#       92/93/97: NỘI DUNG CẢNH trong envelope `ok` đổi. Tên khối suy từ topology
#       (*"Hình chóp S.ABCD"*), vai trò đại lượng cụ thể, bí danh đáp số gộp vào
#       một kết luận, lời kể dựng từ cảnh có cấu trúc, bước khép thiết diện là
#       bước DỰNG. `main.py` cache nguyên `envelope_json` và trả thẳng khi trúng,
#       nên không bump thì đề đã cache vẫn hiện "Đại lượng đo" / "Ghi nhận …".
#   104 (2026-09-29, W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW):
#       BỀ MẶT MÔ HÌNH KHÔNG ĐỔI (fingerprint provider giữ nguyên). Envelope `ok`
#       đổi ở ĐÚNG ba thành phần: (1) `scene3d._attach_formulas` — `references`
#       của công thức chỉ còn các vật chữ công thức nhắc tới (`S(ABCD) = 12` hết
#       mang AB/AD), thể tích mang [đáy, chiều cao] theo thứ tự chữ, hai ứng viên
#       chiều cao ⇒ không in công thức; (2) compiler chóp/lăng trụ đáy tam giác
#       vuông khai độ dài đề cho ⇒ cảnh có AB, AC, SA/AD, công thức thể tích và
#       lời kể dữ kiện; (3) `grounding_gate` nhận độ dài `XY_length` khớp một bất
#       biến độ dài của hợp đồng — chiều **rejected → served** (lời từ chối không
#       được cache, nên không row nào hoá sai). Không bump thì cache trả lại cảnh
#       thiếu công thức của review w10.
#   105 (2026-09-30, W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE):
#       BỀ MẶT MÔ HÌNH KHÔNG ĐỔI (prompt, thẻ văn phạm, lược đồ, bảng năng lực,
#       fingerprint provider giữ nguyên). Chính sách grounding đổi: một GIVEN mà
#       câu đề không chứng minh được (độ dài bịa, giá trị chỉ có trong lời khai
#       `analyze`) nay bị TỪ CHỐI — chiều **served → rejected** (tiền lệ 96).
#       Cache trả thẳng `envelope_json` khi trúng, nên không bump thì một đề
#       từng được phục vụ với chiều cao bịa vẫn tiếp tục được phục vụ. Chiều
#       ngược lại (phân số/thập phân phẩy của đề nay đọc đúng: rejected → served)
#       không cần bump — lời từ chối không được cache.
#   106 (2026-10-02, W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION): BỀ MẶT MÔ
#       HÌNH KHÔNG ĐỔI (prompt, thẻ văn phạm, hai lược đồ, bảng năng lực giữ
#       nguyên; fingerprint provider `b1714b566e25c912…`). Hai thay đổi trên
#       envelope `ok`, cả hai chứng minh bằng ROW THẬT sinh bởi mã TRƯỚC W14
#       (`runs/w14-generic-formation-assumption/diagnostics/PROOF_CACHE_ROW_W14.json`):
#       (1) **served → rejected** (tiền lệ 96/105): "AB dài 5 cm" nay gắn số 5
#       cho AB, nên một GIVEN `AC = 5` lấy từ con số ấy bị từ chối
#       `SOURCE_EVIDENCE_CONFLICT` — row v105 vẫn HIT và trả lại envelope sai;
#       (2) **nội dung cảnh đổi** (tiền lệ 97/103): bước bổ sung dựng hình theo
#       lớp (S4) thêm đáy/chiều cao/đáy trên/cạnh bên trước khi khép mọi khối đa
#       diện của chương trình LLM — p1 cache v105 trả 13 bước thay vì 14. Cổng
#       giả định (Track B) KHÔNG ship, nên không có chiều từ chối nào từ nó.
#   107 (2026-10-03, W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE): BỀ MẶT MÔ HÌNH
#       KHÔNG ĐỔI (prompt, thẻ văn phạm, hai lược đồ, bảng năng lực; fingerprint
#       provider `b1714b566e25c912…`). Cổng giả định (W15) nối vào route: chiều
#       **served → rejected** (tiền lệ 96/105/106) — hai phép dò W12 (đề thiếu AD,
#       chương trình giữ AD bằng bố cục) TRƯỚC W15 được phục vụ, nay bị từ chối
#       `ASSUMPTION_DETERMINES_ANSWER`. ROW THẬT sinh bởi mã tại 4f6a0ab6 vẫn HIT dưới
#       106 và trả lại envelope ấy
#       (`runs/w15-assumption-closure/diagnostics/PROOF_CACHE_ROW_W15.json`). Bài
#       đề xác định không đổi envelope (đối chứng trùng byte).
#   108 (2026-10-03, W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE): BỀ MẶT MÔ
#       HÌNH KHÔNG ĐỔI (fingerprint provider `b1714b566e25c912…`). Chứng chỉ giả định
#       siết hai chỗ: hệ số mặt phẳng phải thuộc CÙNG mặt phẳng của đề (§14.1) và quan
#       hệ trong yêu cầu chứng minh không là tiền đề (§14.2) — chiều **served →
#       rejected** (tiền lệ 96/105/106/107). Mười hai yêu cầu TRƯỚC W16 được phục vụ
#       (β mang phương trình của α, đổi chéo α/β, "Chứng minh …" làm tiền đề) nay bị từ
#       chối; lưu thành row v107 chúng vẫn HIT và trả lại envelope ấy
#       (`runs/w16-premerge-closure/diagnostics/PROOF_CACHE_ROW_W16.json`). Corpus
#       W14/W15/W15B không hàng nào đổi trạng thái.
#   109 (2026-10-04, W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS): BỀ MẶT MÔ HÌNH
#       KHÔNG ĐỔI (fingerprint provider `b1714b566e25c912…`). Chứng chỉ giả định thêm
#       điều kiện phép dựng: thiết diện cắt bằng ĐÚNG mặt phẳng và ĐÚNG khối mà câu cắt
#       của đề nêu (§15.1), và grounding không lấy giá trị chỉ có trong yêu cầu chứng
#       minh làm dữ kiện (§15.2) — chiều **served → rejected** (tiền lệ 96/105–108).
#       Năm yêu cầu TRƯỚC W17 được phục vụ (cắt bằng (α) khi đề nói (β), cắt khối khác,
#       (P) thay (P′), cùng phương trình khác thực thể, toạ độ chỉ trong yêu cầu chứng
#       minh) nay bị từ chối; lưu thành row v108 chúng vẫn HIT và trả lại envelope ấy
#       (`runs/w17-operation-annotations/diagnostics/PROOF_CACHE_ROW_W17.json`). Envelope
#       phục vụ cũng đổi nội dung (nhãn số đo `annotation`, `refusal_cause`). Census: chỉ
#       A2b (giới hạn A′ đã khai của W16) đổi trạng thái.
#   111 (2026-10-04, W20_REPOSITORY_CLEANUP_AND_PREMERGE_CORRECTNESS_CLOSURE): BỀ MẶT MÔ HÌNH
#       KHÔNG ĐỔI. Chặng `construction_binding` (§17) từ chối điểm đề định nghĩa bằng quan
#       hệ (trung điểm, hình chiếu) mà chương trình đặt bằng TOẠ ĐỘ — của chính nó hay của
#       điểm nó là bí danh — chiều **served → rejected**. Sáu yêu cầu TRƯỚC W20 được phục vụ
#       (hình chiếu đặt bằng toạ độ ngoài vùng đa diện, một ca với đáp số sai; toạ độ rồi mới
#       dựng; bí danh của một đỉnh hay của điểm đặt bằng toạ độ) nay bị từ chối; lưu thành row
#       v110 chúng vẫn HIT (`runs/w20-cleanup-premerge/diagnostics/PROOF_CACHE_ROW_W20.json`).
#       Census W14–W18: 179 hàng so với W18, không hàng nào đổi trạng thái.
#   112 (2026-10-05, regular-square-pyramid-w01): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope PHỤC VỤ đổi nội dung:
#       dữ kiện GIVEN không ký hiệu mượn nhãn InputFact ("đại lượng = 4" → "Cạnh = 4"), khoảng cách đo từ
#       đỉnh tới mặt đáy thành nguồn số của thể tích (cạnh chỉ là chiều cao của công thức khi bằng nó), và
#       cổng phạm vi nhận câu hỏi "độ dài" (chiều refused → served, không bị cache). Hai yêu cầu TRƯỚC W1
#       được phục vụ lưu thành row v111 vẫn HIT dù W1 dựng envelope khác
#       (`runs/regular-square-pyramid-w01/diagnostics/PROOF_CACHE_ROW_W01.json`).
#   113 (2026-10-05, regular-square-pyramid-w02): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope PHỤC VỤ đổi nội dung: chóp
#       tứ giác đều có đoạn đường cao SO (bước bổ sung), khoảng cách đo bám đoạn đã dựng thay nhân chứng, chiều cao
#       của công thức thể tích chọn theo quan hệ ⊥ kiểm chính xác ("× SO"; không còn "× DF" cho một cạnh tình cờ
#       bằng chiều cao). 13 yêu cầu phục vụ dưới 112 lưu thành row vẫn HIT dù W2 dựng envelope khác; sáu họ cũ trùng
#       byte (`runs/regular-square-pyramid-w02/diagnostics/PROOF_CACHE_ROW_W02.json`).
#   114 (2026-10-06, regular-square-pyramid-w03): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope PHỤC VỤ đổi nội dung: đoạn mà đề
#       hỏi độ dài (khoảng cách giữa hai điểm chưa được nối, vd "độ dài đoạn SH") được dựng ngay trước đáp số
#       (`formation._doan_duoc_hoi`, H-W2-2). 13 yêu cầu phục vụ dưới 113 lưu thành row vẫn HIT dù W3 dựng envelope
#       khác; 34 row của W2 trùng byte (`runs/regular-square-pyramid-w03/diagnostics/PROOF_CACHE_ROW_W03.json`).
#   115 (2026-10-06, regular-square-pyramid-w04): xem `tests/test_api.py` (đoạn trên cạnh khối nhường nét, lời kể).
#   116 (2026-10-07, regular-triangular-pyramid-w01): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope PHỤC VỤ đổi nội dung: bước nối
#       cạnh thiết diện mang tên riêng theo mặt ("Giao tuyến của (α) với mặt SAB" — trước: cùng tên thiết diện ×4).
#       35/37 fixture trùng byte; hai envelope thiết diện chỉ khác bốn `display_label`
#       (`runs/regular-triangular-pyramid-w01/diagnostics/cache_proof/CACHE_DECISION.json`). Chóp tam giác đều / độ dài
#       căn: chiều refused → served (không bị cache).
#   117 (2026-10-07, exact-dimensions): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Bộ đọc độ dài nguồn không còn lấy vế đầu của một biểu
#       thức ("cạnh đáy bằng 4 + 1" từng được đọc là 4 và PHỤC VỤ V = 16, đúng là 25) — chiều served → refused, nên hàng
#       cache cũ giữ một đáp số SAI (`runs/exact-dimensions/cache/decision.json`). Khung affine + metric dẫn xuất: 43/43
#       fixture cũ trùng byte; chóp tam giác đều cạnh hữu tỉ: refused → served (không bị cache).
# 118 — 2026-10-08: ca thể tích T8 đã bị từ chối vẫn bị từ chối, nhưng envelope nay nêu đúng kích thước nguồn còn
#       thiếu (`ASSUMPTION_DETERMINES_ANSWER`/SOURCE) thay vì UNKNOWN; row 117 sẽ trả thẳng lời cũ nếu không bump.
# 119 — 2026-10-09 (geometry-grounding-safety): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Chứng chỉ C0 nay kiểm ràng buộc hình dạng đề nói
#       trên chính toạ độ đề cho (amendment §21): đề tự mâu thuẫn ("hình thang vuông tại C và D" với toạ độ vuông tại A, B)
#       chiều served → refused (`SOURCE_SHAPE_CONTRADICTS_COORDINATES`); row 118 sẽ trả thẳng envelope đã phục vụ
#       (`runs/geometry-grounding-safety/cache/decision.json`, probe trước/sau). 49/49 fixture Tier-A trùng byte.
# 120 — 2026-10-09 (c0-whole-solid-grounding): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. C0 nay kiểm cả khẳng định TOÀN KHỐI của đề
#       (lăng trụ đứng/xiên, hộp chữ nhật, lập phương, chóp đều, tứ diện đều, cạnh bên, trung đoạn, tâm đáy, chiều cao —
#       amendment §22) trên toạ độ đề cho: đề tự mâu thuẫn chiều served → refused; row 119 sẽ trả thẳng envelope đã phục
#       vụ (`runs/c0-whole-solid-grounding/cache/decision.json`, probe trước/sau).
# 121 — 2026-10-09 (c0-whole-solid-reader): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Bộ đọc nhận khẳng định chóp đều viết "có đỉnh S và
#       đáy ABCD" và "chóp đều S.ABCD" như ký hiệu chuẩn: đề tự mâu thuẫn với toạ độ, và đề C1 từng phục vụ đáp số sai
#       (đỉnh trên một đỉnh đáy), chiều served → refused; row 120 sẽ trả thẳng envelope đã phục vụ
#       (`runs/c0-whole-solid-reader/cache/decision.json`, probe trước/sau).
# 122 — 2026-10-09 (unnamed-regular-pyramid-grounding): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Chóp đều không tên (đề không gọi tên
#       điểm nào thiếu toạ độ) được gắn vào khối duy nhất của chương trình và kiểm như ký hiệu chuẩn (amendment §24): đề
#       thiếu/mâu thuẫn dữ kiện và toạ độ mâu thuẫn chiều served → refused; khung affine T8 đổi giá trị đã phục vụ (5 →
#       3√3 …); row 121 sẽ trả thẳng envelope cũ (`runs/unnamed-regular-pyramid-grounding/cache/decision.json`).
# 123 — 2026-10-09 (unnamed-pyramid-vertex-binding, chính sách A): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Chóp đều không tên mà đề gọi
#       tên điểm thiếu toạ độ (§24 không gắn được) vào vùng từ chối và bị cổng chặn (amendment §25): 12 đề từng phục vụ
#       chiều served → refused; row 122 sẽ trả thẳng envelope cũ (`runs/unnamed-pyramid-vertex-binding/cache/decision.json`).
# 124 — 2026-10-09 (regular-hexagonal-pyramid, G05): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Chóp lục giác đều được đọc và chứng nhận
#       (khuôn T11, metric khung — amendment §26): "hình chóp lục giác đều có đỉnh S và đáy ABCDEF" từng PHỤC VỤ giá trị
#       sai (1) nay phục vụ 6√3; C0 với toạ độ lục giác mâu thuẫn chiều served → refused. Row 123 sẽ trả envelope cũ
#       (`runs/regular-hexagonal-pyramid/cache/decision.json`).
# 125 — 2026-10-09 (regular-prisms, G05): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Lăng trụ tam giác đều / lục giác đều được đọc và
#       chứng nhận (khuôn T12, metric khung — amendment §27): đề C1 từ chối nay phục vụ (không bị cache); C0 "lăng trụ
#       … đều" với cạnh bên toạ độ không vuông góc đáy, hoặc cạnh bên / cạnh đáy đề nói trái toạ độ, từng phục vụ nay
#       chiều served → refused. Row 124 sẽ trả envelope cũ (`runs/regular-prisms/cache/decision.json`).
# 126 — 2026-10-18 (hybrid-offline-readiness-finalization, ISSUE-ARCH-SOURCE-LENGTH-READER-VECTOR-ZERO): BỀ MẶT MÔ
#       HÌNH KHÔNG ĐỔI. Bộ đọc "nhãn đoạn = giá trị" của đề (`scale_normalization.loai_nhan_doan`, một vị từ cho bộ đọc
#       số, bộ đọc thang, nhãn-trước-số của cổng grounding) không còn đọc độ dài từ biểu thức/vectơ ("AB + CD = 5",
#       "SA.BC = 0", "GA + GB + GC = 0") hay giả định ("khi/nếu SA = 5"). Chiều served → refused: con số của một biểu
#       thức từng làm bằng chứng cho `GIVEN CD = 5` (probe trước/sau `runs/hybrid-offline-readiness-finalization/
#       cache/decision.json`); row 125 sẽ trả thẳng envelope đã phục vụ.
# 127 — 2026-10-19 (hybrid-architecture-wave1-exact-certificates-planner, Wave 1A): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope
#       PHỤC VỤ của tuyến mặc định đổi nội dung (tiền lệ 103/112–116): `segment3` đường cao / cạnh bên lăng trụ đứng nay
#       mang `perpendicular_witness` (chứng chỉ Gram chính xác, `quantity_annotations._gan_chung_chi_vuong_goc_doan`) ⇒
#       Scene3D vẽ ký hiệu góc vuông. Row v126 THẬT do `main` f0560449 ghi cho cùng đề không có witness nào và vẫn HIT
#       (`runs/segment-witness-cache-invalidation/cache/decision.json`, 9 đề chóp/lăng trụ/hộp/lập phương); ngoài
#       witness, envelope trùng byte. Quyết định "không bump" trước đó của Wave 1 bị thay thế.
# 128 — 2026-10-24 (visual-hybrid-final-corrections): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Tên hiển thị của envelope PHỤC VỤ đổi
#       (`display_names.ten_hien_thi`): mặt phẳng khai tên một chữ mà ĐỀ viết và chỉ một mặt khai (`(P)`) thay tên ghép
#       từ điểm (`(AB′D′)`); chu trình thiết diện ghép từ ký hiệu đỉnh HIỆN, không bao giờ từ `id`. Row v127 THẬT ghi
#       `(AB′D′)` và vẫn HIT (`runs/visual-hybrid-final-corrections/cache/decision.json`); 7 đề đối chứng trùng byte.
# 129 — 2026-10-25 (sphere-sample-source-authority): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope PHỤC VỤ của tuyến mặc định
#       đổi nội dung (tiền lệ 127/128): mặt phẳng sinh đường tròn/elip giao với khối cong nay mang vai
#       `CONSTRUCT_CUTTING_OBJECT` như mặt cắt của thiết diện đa diện (`formation._vai_cua`), không còn
#       `CONSTRUCT_AUXILIARY_GEOMETRY` ⇒ Scene3D không ẩn nó sau khi giao đã dựng. Row v128 THẬT của ca phát lại
#       `p6_thiet_dien_elip_cua_hinh_tru` vẫn HIT (`runs/sphere-sample-source-authority/cache/decision.json`);
#       3 ca đối chứng trùng byte, ca từ chối không cache.
# 130 — 2026-10-26 (scene3d-to-hybrid-v2-replacement, Owner P0 ký hiệu vuông góc): BỀ MẶT MÔ HÌNH KHÔNG ĐỔI. Envelope
#       PHỤC VỤ của tuyến mặc định đổi nội dung (tiền lệ 127–129): nhân chứng khoảng cách mang `marker.u_to` (điểm có tên
#       trên vật nhận); góc đo được bằng 90° có nhân chứng góc vuông (`quantity_annotations._goc_vuong`); vật hình học do
#       `assign` dựng (khối cong, đường tròn/elip giao, mặt phẳng ⊥ đường) là bước DỰNG, không còn repr `Ellipse3(…)` /
#       `CurvedSolid(…)` trong lời kể; mặt phẳng không tên gọi `(α)` khi đề không viết tên nào chưa hiện; tên khai nhiều
#       điểm `(ABCD)` kiểm đồng phẳng thay vì rút thành `(ABC)`. Row v129 THẬT của 6 ca phát lại vẫn HIT
#       (`runs/scene3d-to-hybrid-v2-replacement/cache/decision.json`); 2 ca đa diện đối chứng trùng byte.
# 132 — 2026-11-04 (hybrid-architecture-cutover): Tuyến sản phẩm chính thức của `POST /api/analyze` chuyển hoàn toàn
#       sang Hybrid `/4` (`typed-fact-next/2` -> Source Gate -> FactGraph -> Planner `/26` -> Registry `/33` -> IR ->
#       Exact Geometry Kernel -> Adapter `/4`), gỡ bỏ orchestrator `LLM_ONLY`, Compiler C và toàn bộ prompt sinh mã cũ.
#       Bump `CACHE_VERSION` lên `132` (`ROUTE_D_CACHE_POLICY = "132:route-d"`) bảo đảm cách ly hai chiều: mọi hàng
#       cache `131` (cả `LLM_ONLY` lẫn `131:route-d`) đều MISS và không bao giờ nhiễm sang kết quả Hybrid chính thức.
# 133 — 2026-11-13 (semantic-to-scene3d-verified-simulation): vật `quantity` đo góc khác 90° mang `angle_construction`
#       (phép dựng chính xác của góc đề hỏi — đỉnh, hai cạnh, chân hình chiếu / đoạn song song / tia vuông góc giao
#       tuyến), và nhân chứng góc vuông không còn bị đổi nhầm thành nhãn độ dài. Envelope phục vụ đổi ⇒ row
#       `132:route-d` phải MISS (`tests/test_cache_angle_construction_invalidation.py`).
# 134 — 2026-11-13 (verified-section-intersection-dihedral-local): phép dựng góc không bao giờ vẽ góc bù (cos có dấu
#       ≥ 0, `angle_domain`), thể tích hình chóp mang `altitude_construction` khi cảnh chưa vẽ đường cao. Envelope phục vụ
#       đổi ⇒ row `133:route-d` phải MISS (`tests/test_cache_dihedral_altitude_invalidation.py`).
# 135 — 2026-11-14 (certified-scale-cache-safety): khoá cache Route D tính TRƯỚC parser, chỉ từ chuỗi phiên bản + đề.
#       Run `compositional-semantics-simulation-goals` siết guard (mệnh đề phụ phải được đọc, góc vẽ ràng vào điểm đã
#       kiểm) mà không đổi chuỗi nào và giữ 134 ⇒ một cảnh cũ cho đề nay bị từ chối vẫn được phát lại, bỏ qua guard.
#       Mọi row `134:route-d` phải MISS (`tests/test_cache_semantic_guard_invalidation.py`, qua `/api/analyze` thật).
# 136 — 2026-11-14 (target-invariant-regular-solid-semantics): chuẩn hoá tỉ lệ nay TỪ CHỐI khi có ≥ 2 neo độ cao
#       (nhánh dấu chưa xét) — guard siết; "tứ diện đều" không cạnh mang phép bằng nhau định nghĩa; tên hiển thị GEO-BE-001.
#       Mọi row `135:route-d` phải MISS (`tests/test_cache_target_invariance_invalidation.py`).
# 137 — 2026-11-14 (proof-soundness-generalized-angle-invariance): `target-invariance-certificate/2` — nhân chứng góc có
#       cấu trúc (đỉnh + hai tia), chứng chỉ gắn mục tiêu, cos² gắn vào nhân, góc vẽ gắn vào nhân chứng; thêm mặt phẳng
#       vuông góc, góc đường–mặt, góc hai đường (kể cả chéo nhau). Guard siết, envelope đổi; mọi row `136:route-d` phải
#       MISS (`tests/test_cache_proof_soundness_invalidation.py`).
# 138 — 2026-11-14 (scene3d-causal-pedagogical-integrity): envelope phục vụ đổi — cờ `is_unused_auxiliary` tính lại với
#       mục tiêu của đề (vật đề nêu, giao tuyến đề hỏi không còn bị gắn cờ), đại lượng/vectơ tự do (R đề cho) ra khỏi
#       `visible_prerequisites`, góc 90° giữa hai mặt / hai đường chéo nhau có `angle_construction`; adapter siết ràng
#       buộc loại góc vuông. Mọi row `137:route-d` phải MISS (`tests/test_cache_causal_pedagogical_invalidation.py`).
# 139 — 2026-11-15 (grounded-vietnamese-geometry-understanding): bộ đọc cục bộ + Source Gate đổi quyết định trên cùng đề —
#       đáy không tên gắn theo thứ tự mệnh đề, "góc giữa cạnh bên và mặt đáy" của chóp đều, lăng trụ viết liền không dấu
#       chấm, "tam giác XYZ cân" có góc vuông đã chứng minh, diện tích đáy không tên; một giá trị tiền đề không trích dẫn
#       nào đọc ⇒ không còn COMPLETE. Khoá Route D không đổi ⇒ mọi row `138:route-d` phải MISS
#       (`tests/test_cache_grounded_understanding_invalidation.py`).
# 140 — 2026-11-15 (dimension-aware-verified-construction): đại số thứ nguyên chính xác (`expression.py`), tiền đề diện
#       tích / thể tích / lượng giác tiếng Việt (`local-geometry-parser/2`), dựng hình lượng giác & tam giác vuông có chứng
#       chỉ kiểm máy (`trig-construction-certificate/1`) gắn vào `route_d` và kiểm tại `adapter4_route.py`, cùng mở rộng
#       vân tay ngữ nghĩa `hybrid_surface`. Mọi row `139:route-d` phải MISS
#       (`tests/test_cache_dimension_trig_invalidation.py`).
# 141 — 2026-11-16 (simulation-first-mvp-stabilization): `hop_dong_to_po_da_khai` nhận lăng trụ viết liền có dấu phẩy
#       (`ABCDA'B'C'D'`, cùng quy tắc `_tach_lang_tru_lien`) nên `Scene3D` khôi phục đủ mặt đáy, mặt trên, cạnh bên kèm
#       `perpendicular_witness` và 6 bước dựng nhân quả thay vì khung suy biến 10 đối tượng. Mọi row `140:route-d` phải MISS
#       (`tests/geometry/test_undotted_prism_scene3d_topology.py`).
# 142 — 2026-11-16 (planner-autonomous-composition-and-search-efficiency): planner khử trùng phép dựng đồng vai trong cùng
#       mục tiêu (vd đường Euler @orthocenter/@circumcenter giảm 10 → 8 phép phụ, loại điểm phụ trùng H4 == H trong Scene3D),
#       siết kiểm chứng độ dài/góc trên đường dẫn xuất (`ask_distance_lines`) và nối trích dẫn tái sử dụng đa luật; khoá
#       cache chỉ băm chuỗi phiên bản nên mọi row `141:route-d` phải MISS
#       (`tests/geometry/test_planner_autonomous_composition.py`).
# 143 — 2026-11-16 (unified-geometry-understanding-ocr-autonomous-planning): mở rộng bộ đọc cục bộ tổ hợp
#       đệ quy (depth<=3), tách câu ghép/trắc nghiệm, A4 chứa `@id` trong `contains_points`, và đối chiếu OCR hai họ
#       có kiểm chứng hình học (`layout-aware-ocr-reconcile/2`).
# 144 — 2026-11-17 (real-world-geometry-input-verified-simulation): cổng nguồn `_cac_moc_cau` đồng bộ biên câu hỏi viết
#       hoa khuyết dấu chấm (vd `vmmu_r513`: `NOT_ASKED_IN_SOURCE` → `MISSING_DIMENSION` kèm `determinacy_audit`), OCR
#       họ hai kênh `layout-aware-ocr-reconcile/3` / `local-ocr-route/2` / `local-ocr-worker/3`, và hợp đồng provenance
#       `verified-input-provenance/1`; mọi row `143:route-d` phải MISS (`tests/geometry/test_real_world_input_verified_simulation.py`).
# 146 — 2026-11-20 (axo-hybrid-simulation-intent-generalization-grounded-slm-recovery): Source Gate `_VAT_MO_PHONG`
#       nhận danh từ khối/hình có nhãn ("mô phỏng hình chóp S.ABCD", "chỉ cần vẽ hình, không cần tính toán"), bộ đọc
#       cục bộ chọn đích yêu cầu mô phỏng theo nhãn/loại khối và phủ đủ mệnh đề, SLM `local-slm-extractor/5` hạ 0 mục
#       tiêu số cho đề chỉ-mô-phỏng. Khoá Route D không băm Source Gate, và `local-geometry-parser/2` không đổi ⇒ mọi row
#       `145:route-d` phải MISS (`tests/test_cache_simulation_intent_invalidation.py`).
# 147 — 2026-11-20 (axo-hybrid-compositional-geometry-language-grounded-simulation):
#       cô lập cache Route D sau khi mở rộng parser mệnh đề phức hợp
#       (`local-geometry-parser/3`), extractor (`local-slm-extractor/6`), Source Gate
#       phức hợp (`geometry-functions/33`), domain gate không dấu và căn khung camera
#       Scene3D (`V11-VIS-1`); bản ghi `146:route-d` cũ phải MISS
#       (`tests/geometry/test_cache_v12_compositional_invalidation.py`).
# 148 — 2026-11-20 (axo-hybrid-local-model1-finalization-test-consolidation, merge of main): a served section's
#       `ordered_vertex_*`, `polygon` and `vertex_sources` are permuted together (index i = the same vertex) and the
#       cycle is read from the cutting plane's name ((MNP) ⇒ MNPQ). A `147:route-d` row may carry names rotated away
#       from their coordinates, which main's frontend reads as a false right angle (`SA ⊥ SC tại S` on (SAC)) ⇒ MISS
#       (`tests/geometry/test_backend_geometry_handoff_resolution.py`).
# 149 — 2026-11-20 (axo-hybrid-local-model1-finalization-test-consolidation, scope compliance): the informatics domain
#       leaves the product — `detect_domain` answers `hinh_hoc` | `out_of_scope` (was `tin_hoc`), its obligation set,
#       snake_case naming descriptions and `SEMANTIC_ANALYZE_SCHEMA` are deleted, so the hashed `analyze_schema` surface
#       changes. Served scenes are unchanged; a `148:route-d` row MISSES by the lock rule
#       (`tests/semantic_program/test_domain_string.py`).
# 150 — 2026-11-20 (axo-hybrid-local-model1-finalization-test-consolidation, scope compliance step B): the IR loses the
#       informatics container vocabulary — container memory types, container statements/expressions/conditions,
#       `visual_bindings`, the eleven informatics obligations and their checkers, the full grammar card — so the hashed
#       synthesis schema and grammar surface change. The geometry card is byte-identical and served scenes unchanged
#       (samples regenerate identically); a `149:route-d` row MISSES by the lock rule
#       (`tests/semantic_program/test_taxonomy_frozen.py`).
# 151 — 2026-11-21 (axo-hybrid-local-model1-finalization-test-consolidation): Model 1 residual closures (§6.D),
#       unit similarity representative policy `UNIT_SIMILARITY_REPRESENTATIVE` for unitless similarity-determined
#       `SIMULATE_ONLY` solids (§17), explicit geometric construction of derived polygon center `O` without
#       `LAYOUT_DERIVED` (§19), and missing-data `route-d-clarification/1` surfacing across parser & SLM refusals
#       (§6.G); `150:route-d` rows MISS (`tests/geometry/test_unit_similarity_and_center_provenance.py`).
# 152 — 2026-11-21 (axo-hybrid-local-model1-finalization-test-consolidation, T3 gate fix): tighten `_VAT_MO_PHONG` to
#       role-verified segment terms only so calling diagonals edges returns `REFUSED` (`test_route_d_student_language`),
#       and restore clause-level `cent` GBNF rule emission in `local-slm-extractor/6` when `c_segs` is empty
#       (`test_slm_normalizer_composition_and_security`); `151:route-d` rows MISS.
# 153 — 2026-11-21 (local-model1-recovery-offline-vision): local domain and source-role parsing,
#       underdetermined-prism clarification, and OCR/document source provenance changed.
# 154 — 2026-11-21 (local-model1-recovery-offline-vision, takeover): "⟂" (U+27C2) is read as "⊥" by
#       `normalize_problem_text`; the Source Gate closed grammar reads "trong đó" as a data lead, a sentence opening with a
#       request for a quantity of the solid itself ("Tính thể tích khối chóp … biết / có …") and a locative solid after the
#       asked object. A sentence that bound no role before may now bind one ⇒ `153:route-d` rows MISS
#       (`tests/geometry/test_model1_phrase_families.py::test_v14_cache_policy_isolates_cache_153_rows`).
# 155 — 2026-11-21 (grounded-geometry-language-recovery): `slm-verified-normalizer` composition rules `VN12`–`VN17`
#       (pairwise perpendicular edges from a vertex / three right angles, one segment with length and perpendicularity,
#       named altitude, ordered list-value alignment, prism height form, bare drawing request, question-first sentence
#       reordered premises-first) and the Source Gate reading "không đôi một / cùng … vuông góc" as a negation. A
#       `154:route-d` row may hold a scene served from a negated pairwise perpendicularity ⇒ MISS
#       (`tests/geometry/test_model1_phrase_families.py::test_v15_cache_policy_isolates_cache_154_rows`).
# 156 — 2026-11-21 (semantic-grounding-slm-recovery): two-layer semantic rewrite safety checks against original source
#       spans, deferring incomplete non-base `perpendicular_line_plane` checks in `engine._mot_buoc` (B18), reading bare
#       prism height + 3-vertex unnamed right prism base (E02), polite `"Hãy cho biết …"` questions (G08), exam header
#       prefixes (`"Đề bài: / Yêu cầu:"`), and `local-slm-extractor/6` dense clause splitting / carrier grammar / 3-pair
#       closure ⇒ MISS (`tests/geometry/test_model1_phrase_families.py::test_cache_156_policy_isolates_cache_155_rows`).
# 157 — 2026-11-21 (semantic-grounding-slm-recovery, T3 alignment): restore 4 Source Gate (`registry.py`) invariants:
#       remove imperative `đừng/chớ` from `_KHONG_KHANG_DINH` so `_LOAI_TRU_YEU_CAU` returns `NEGATED_CLAUSE`; scope
#       `liệu` in `_HOI_QUAN_HE` with `(?![^,;:?]*\?)` so endswith(`?`) remains load-bearing; check `ambiguous_base`
#       before `SOURCE_OBJECT_MISMATCH` in `_kiem_mat_chung`; move `"trong không gian,"` lead strip from `_GIAN_DAN`
#       into `_kiem_vung_tien_de` ⇒ MISS (`tests/geometry/test_model1_phrase_families.py::test_cache_157_policy_isolates_cache_156_rows`).
# 158 — 2026-11-21 (model1-integration-readiness, routing integrity): `local_geometry_parser.py` reads "Độ dài XY = v"
#       as a premise (the length-goal rule no longer fires on an assignment) and the pairwise-perpendicular synonym
#       "… vuông góc (với nhau) từng đôi (một)"; texts the SLM served are now served by the parser ⇒ the extraction
#       route of a cached envelope changes ⇒ MISS
#       (`tests/geometry/test_parser_routing_integrity.py::test_cache_158_policy_isolates_cache_157_rows`).
# 159 — 2026-11-27 (axo-coordinated-integration-candidate159): wire `compute_model1_semantic_fingerprint()` into
#       `runtime_identity` (P1), add sanitized wire diagnostics in `typed_fact_next_extraction.py` (P2), generalize
#       cube-from-diagonal derivation in Planner/Kernel (P3), and complete `/api/analyze` dynamic construction hook
#       with unified unit `'1'` handling (P4, dormant default off); row `158:route-d` MISS
#       (`tests/geometry/test_dynamic_cache_identity_and_plan_attachment.py`, `tests/geometry/test_cube_from_diagonal.py`).
# 160 — 2026-11-28 (local-first-cutover-acceptance, owner decision): verified normalizer v3 reads elliptical classroom
#       forms and the scope gate reads through whitespace / a bare cube (Model 1 semantic fingerprint changes);
#       construction learner names replace ids ending in a prime (`construction-scene3d-bridge/3`); row `159:route-d`
#       MISS (`tests/test_cache_local_first_cutover_invalidation.py`).
# 161 — 2026-11-28 (semantic-grounding-adaptive-construction, owner decision Phase 12): verified normalizer v4 + Source
#       Gate generalization, CMR proof-goal refusal on the parser path, scope gate, local-first runs the full local chain
#       before any provider fallback, construction coverage, Model 2 `trained_policy` reaches the `/api/analyze` hook;
#       row `160:route-d` MISS (`tests/test_cache_semantic_grounding_v4_invalidation.py`).
# 162 — 2026-11-29 (production-runtime-default-cutover, owner Stage 2 independent cutover): Phase C grounding closure
#       + Phase E `_cached_regex` parser parity + `DYNAMIC_CONSTRUCTION_MODE="experimental"` Optimized M0 process-worker
#       source default cutover (`HYBRID_ROUTE_MODE="live"` retained pending `typed-fact-next/2` curved/sphere fix);
#       rows `161:route-d` / `161:route-d:dyn:*` MISS (`tests/test_cache_candidate_162_invalidation.py`).
# 163 — 2026-11-30 (local-native-default-adoption, Candidate 163): switch `HYBRID_ROUTE_MODE` source default from
#       `live` to `local-only-scoped` (`0` external AI calls, `GEMINI_API_KEY` not required by default; explicit `live`/
#       `local-first` preserved), `local-curved-sphere-lowering/2`, `slm_verified_normalizer` v4 closure & cgroup threads;
#       rows `162:route-d` / `162:route-d:dyn:*` MISS (`tests/test_cache_candidate_163_invalidation.py`).
# 164 — 2026-12-01 (coordinated-geometry-integration-learnable-policy, Candidate 164): coordinated Session 1 + Session 2
#       merge, Phase D isotropic Gram circumsphere + coincident-plane soundness closure, Session 2 UI & parser maturation,
#       and pinned opt-in Model 2 V5 policy artifact (`default="off"`, `86`-dim `construction-policy-features/1`);
#       rows `163:route-d` / `163:route-d:dyn:*` MISS (`tests/test_cache_candidate_164_invalidation.py`).
# 165 — 2026-12-01 (local-native-finalization-learned-policy-adoption, Candidate 165): complete active Gemini runtime
#       removal (`gemini.py` removed, legacy live modes HTTP 503), offline-first zero-CDN frontend closure, and Step 21
#       Owner-approved Option 1 (`Arm_C_Runtime_Adaptive_V5`) selective default (`MODEL2_ADVISOR_MODE=trained_policy`,
#       V5 pin `bd190eae...479abb`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`);
#       rows `164:route-d*` MISS (`tests/test_cache_candidate_165_invalidation.py`).
# 166 — 2026-12-01 (candidate-166-freeze-final-release-gate, Candidate 166): integrated release candidate unifying
#       Candidate 165 (`local-only-scoped`, Gemini removal, `AxoV9`, `Arm_C_Runtime_Adaptive_V5` default, `libgomp1`) with
#       `main` `d5db916eb` (auth/OTP, sharing, PNG/PDF export, Admin UI, observability, Alembic `e1b4c9d7a2f8` 24 tables),
#       pure-stdlib worker cache path isolation, and `model1_semantic_fingerprint`/`hybrid_route_surface` lock update;
#       rows `165:route-d*` MISS (`tests/test_cache_candidate_166_invalidation.py`).
# 167 — 2026-12-08 (release-gate-closure-candidate-167, Candidate 167): release gate closure unifying SS1 P11 wire r2,
#       SS2 CINSL/SPIQ/GDCFQ pedagogical step formatting & canonical method deduplication, D2 SQL query optimization,
#       DCP line-plane angle witness closure, `SCENE3D_BRIDGE_VERSION = "construction-scene3d-bridge/4"`, hardened
#       `semantic_environment_fingerprint`, sharing/history envelope lifecycle fixes, and `fixtures-hybrid-preview-v167`;
#       rows `166:route-d*` MISS (`tests/test_cache_candidate_167_invalidation.py`).
# 168 — 2026-12-13 (final-integration-construction-quality-qualification, Candidate 168): Product Security completion sync,
#       generalized sphere great-circle foundation & in-plane diameter rotation, `khối cầu` volume distinction,
#       unambiguous auxiliary plane method wording, 22-official-sample alignment, hardened freeze/cache CLI guards,
#       and `fixtures-hybrid-preview-v168`; rows `167:route-d*` MISS (`tests/test_cache_candidate_168_invalidation.py`).
# 169 — 2026-12-13 (system-finalization, Candidate 169): topological construction dependency ordering & causal
#       point ranking for inscribed/circumscribed sphere witnesses, lossless projection/Metric optimization, portable
#       runtime path consolidation, and hygiene/CI hardening; rows `168:route-d*` MISS (`tests/test_cache_candidate_169_invalidation.py`).
# 170 — 2026-12-14 (system-finalization, Candidate 170): unified semantic visibility & 3D/2D parity (`AUXILIARY_PLANE`
#       bounded dashed sheets, base right-angle & equal-segment tick marks, step-aware `min_step` witness gating,
#       `_ensure_readout_deps_created` visual dep resolution, strict Section 0-2 conclusion-step arc gating, and
#       corpus-wide SVPR invariants); rows `169:route-d*` MISS (`tests/test_cache_candidate_169_invalidation.py`).
# 171 — 2026-12-14 (system-quality-closure, Candidate 171): rational Gram insphere for regular bases, preserved
#       `AUXILIARY_PLANE`/`edge_line_ref` lifecycles, spoken `căn` & apex-distance/multi-host deterministic NLU + v4
#       normalizer fixes, restrained sphere great-circle equators, neutral multi-lateral prism edges, 90° angle-arc
#       suppression + right-angle squares (3D & 2D), co-foot right-angle dedup, and 22-sample `surface_role` cleanup;
#       rows `170:route-d*` MISS.
# 172 — 2026-12-14 (final-quality-and-documentation-acceptance, Candidate 172): systematic dihedral linear-angle
#       witness pairing, quad face labels, base center O provenance, AUXILIARY_PLANE overlap guard, and sphere formation reset.
# 173 — 2026-12-14 (construction-presentation-consolidation, Candidate 173): unified solid-face & curved-cap suppression,
#       interior altitude causal ordering, non-base 3-perpendiculars face narration, opposing dihedral hinge markers,
#       multi-goal passive-volume witness retention, student contract projection parity, and selective step explanations;
#       rows `172:route-d*` MISS.
# 175: Causal base-foot construction integrity, unified 2D/3D presentation, selective explain policy, NLU curved/pentagon generalization, and slim docs hygiene.
# 176 — 2026-12-16 (live-construction-integrity, Candidate 176): perpendicular witness marker arms never rest on a
#       later construction (`quantity_annotations` step order), never-drawn superseded helpers excluded from step
#       highlights, helper/marker lifecycle fixes; rows `175:route-d*` MISS.
# 177 — 2026-12-17 (system-integrity-consolidation, Candidate 177): exact great circle in any chart, given data kept
#       in the base title, step explanations only for steps that need reasoning, explicit line-plane construction
#       witnesses, reused segments/feet across goals, step text naming only drawn points; rows `176:route-d*` MISS.
# 178 — 2026-12-18 (system-integrity-consolidation, Candidate 177 re-freeze): a plane is never named after three
#       collinear points (`learner_display_names`, e.g. mediator plane "(ACO)" → "(ACM)"); rows `177:route-d*` MISS.
# 179 — 2026-12-18 (system-integrity-consolidation, Candidate 177 re-freeze): a goal readout folds onto the step
#       completing the given solid when no constructed step shows all it reads (oblique prism volume no longer falls
#       back to the static presentation); rows `178:route-d*` MISS.
# 180 — 2026-12-18 (system-integrity-consolidation, Candidate 177 re-freeze): that fold applies only to a goal resting
#       on a construction; a goal read off the given solid alone keeps its own observation step; rows `179:route-d*` MISS.
# 181 — 2026-12-18 (system-closure-c178, not frozen): a section's intersection point appears with the first trace that
#       uses it (one trace per step), a dihedral's foot and rays ⊥ edge get their own steps, stated base angles carry a
#       Gram-verified arc, and the Source Gate reads three more servable wordings; rows `180:route-d*` MISS.
# 184 — 2026-12-23 (v1.0.0 review): every plan of a line–line angle ends with the angle drawn, perpendicularity is argued
#       from known facts only, axial sections and lone spheres are worded by what is drawn; rows `183:route-d*` MISS.
# 185 — 2026-12-24 (final cleanup): feet of perpendiculars are located in more solids, solids, edges and planes keep the
#       problem's names, points defined inside the question are read, and no main object hangs on a helper; rows
#       `184:route-d*` MISS.
CACHE_VERSION = "185"

#: Chế độ định tuyến Hybrid `/4` do máy chủ sở hữu (`local-native`, `0` gọi AI ngoài):
#: - `local-only-scoped` (mặc định sản phẩm): local parser / lowering / normalizer v4 / `AxoV9`.
#: - `local-slm` / `offline-lab` / `local-only-general`: các chế độ local phục vụ kiểm định.
#: - `staging-replay`: chạy đường `/4` với kho trích xuất đã ghi (`HYBRID_REPLAY_CORPUS`), đánh dấu mô phỏng tường minh.
#: Mọi chế độ đám mây đã ngừng (`live`, `local-first`, `local-shadow`, `off`) ⇒ fail closed HTTP 503 (`INVALID_HYBRID_ROUTE_MODE`).
HYBRID_ROUTE_MODES = (
    "staging-replay",
    "local-slm",
    "offline-lab",
    "local-only-scoped",
    "local-only-general",
)
LOCAL_ONLY_HYBRID_MODES = ("local-slm", "offline-lab", "local-only-scoped", "local-only-general")


def hybrid_route_mode() -> str:
    """Đọc chế độ định tuyến Hybrid `/4`. Trống/chưa đặt ⇒ `local-only-scoped` (mặc định cục bộ).
    Giá trị lạ (kể cả `off` đã ngừng sử dụng) ⇒ `invalid` để fail-closed HTTP 503, không lùi về kiến trúc cũ."""
    raw = os.getenv("HYBRID_ROUTE_MODE")
    if raw is None or not raw.strip():
        return "local-only-scoped"
    cleaned = raw.strip()
    return cleaned if cleaned in HYBRID_ROUTE_MODES else "invalid"


class InputSourceProvenance(BaseModel):
    """Nguồn gốc văn bản đã xác minh gửi lên `/api/analyze` — không bao giờ dùng để nới Source Gate."""

    model_config = ConfigDict(extra="forbid")
    origin: Literal[
        "direct_text",
        "local_ocr_auto_verified",
        "local_ocr_student_confirmed",
        "vision_auto_verified",
        "vision_student_confirmed",
        "document_extracted",
    ] = "direct_text"
    raw_ocr_text_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    prepared_region_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    student_edited: bool | None = None
    confirmed_span_count: int | None = Field(default=None, ge=0, le=200)
    selected_candidate_id: str | None = Field(default=None, max_length=120)
    selected_bbox: tuple[float, float, float, float] | None = None


def build_verified_input_provenance(
    text: str,
    source_provenance: InputSourceProvenance | None,
) -> dict[str, Any] | None:
    """Tính provenance tất định; văn bản do học sinh sửa không bao giờ được tính là auto-OCR nguyên gốc."""
    if source_provenance is None:
        return None
    confirmed_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    raw_sha = source_provenance.raw_ocr_text_sha256.lower() if source_provenance.raw_ocr_text_sha256 else None
    edited_from_raw_ocr = bool(raw_sha and confirmed_sha != raw_sha) or bool(source_provenance.student_edited)
    effective_origin = source_provenance.origin
    if edited_from_raw_ocr:
        if effective_origin == "local_ocr_auto_verified":
            effective_origin = "local_ocr_student_confirmed"
        elif effective_origin == "vision_auto_verified":
            effective_origin = "vision_student_confirmed"
    return {
        "contract_version": "verified-input-provenance/1",
        "origin": effective_origin,
        "declared_origin": source_provenance.origin,
        "edited_from_raw_ocr": edited_from_raw_ocr,
        "counted_as_unmodified_auto_ocr": (
            effective_origin in ("local_ocr_auto_verified", "vision_auto_verified")
            and not edited_from_raw_ocr
        ),
        "raw_ocr_text_sha256": raw_sha,
        "confirmed_text_sha256": confirmed_sha,
        "prepared_region_sha256": (
            source_provenance.prepared_region_sha256.lower() if source_provenance.prepared_region_sha256 else None
        ),
        "confirmed_span_count": source_provenance.confirmed_span_count,
        "selected_candidate_id": source_provenance.selected_candidate_id,
        "selected_bbox": list(source_provenance.selected_bbox) if source_provenance.selected_bbox is not None else None,
    }


class InputPayload(BaseModel):
    """Đầu vào chuẩn hóa — M4 thêm document/code/image, contract không đổi."""

    type: Literal["text", "document", "code", "image"]
    content: str
    filename: str | None = Field(default=None, max_length=255)
    mime_type: str | None = Field(default=None, max_length=128)
    source_provenance: InputSourceProvenance | None = None


class AnalyzeBody(BaseModel):
    input: InputPayload


class HybridPreviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    problem_text: str = Field(min_length=10, max_length=20000)


class ImageExtractBody(BaseModel):
    """Ảnh đề bài cho TẦNG A của đường ảnh → mô phỏng.

    `filename` chỉ để hiển thị — KHÔNG đi vào khoá cache (§8). `rotation` là góc
    người học xoay thêm, THEO CHIỀU KIM ĐỒNG HỒ, áp sau khi đã xoay theo EXIF.
    """

    content: str
    mime_type: str | None = Field(default=None, max_length=128)
    filename: str | None = Field(default=None, max_length=255)
    rotation: Literal[0, 90, 180, 270] = 0


class InputPrepareAttachment(BaseModel):
    """Một tệp đính kèm trong yêu cầu chuẩn bị đầu vào đa ảnh/đa tệp."""

    model_config = ConfigDict(extra="forbid")
    attachment_id: str = Field(min_length=1, max_length=120)
    order_index: int = Field(default=0, ge=0, le=50)
    source_type: Literal["camera", "upload", "image", "pdf", "docx", "document", "paste"] = "upload"
    content: str
    mime_type: str | None = Field(default=None, max_length=128)
    filename: str | None = Field(default=None, max_length=255)


class InputPrepareBody(BaseModel):
    """Yêu cầu chuẩn bị đầu vào thống nhất (1 hoặc nhiều Ảnh / PDF / DOCX + văn bản chỉ dẫn trong ô nhập)."""

    model_config = ConfigDict(extra="forbid")
    request_id: str | None = Field(default=None, max_length=120)
    content: str | None = None
    mime_type: str | None = Field(default=None, max_length=128)
    filename: str | None = Field(default=None, max_length=255)
    attachments: list[InputPrepareAttachment] | None = Field(default=None, max_length=32)
    user_text: str | None = Field(default=None, max_length=8000)
    selected_candidate_id: str | None = Field(default=None, max_length=120)


def _cache_key(text: str) -> str:
    """M7.13B: version KHÔNG nướng vào key nữa — lưu ở CỘT (dsl_version/
    policy_version) và lọc lúc lookup. Row version cũ nhìn thấy được để
    dọn/thống kê thay vì thành rác vô hình."""
    normalized = " ".join(text.strip().lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _policy_identity(route_policy: RoutePolicy) -> str:
    """`policy_version` của hàng cache sản phẩm sau cutover Hybrid `/4` (`ROUTE_D_CACHE_POLICY`).
    Chế độ xem trước nội bộ (`hybrid_preview_enabled=True`) tuyệt đối không được dùng cache sản phẩm."""
    if route_policy.hybrid_preview_enabled:
        raise ValueError("Route D preview must never use the product cache")
    return _effective_route_d_cache_policy()


def _cache_lookup(session, key: str, policy_version: str | None = None) -> SimulationCache | None:
    """Exact cache hit CHỈ khi version còn tương thích (version-aware) và cùng identity tuyến."""
    row = session.query(SimulationCache).filter_by(key=key).first()
    if row is None:
        return None
    want = CACHE_VERSION if policy_version is None else policy_version
    if row.policy_version != want or row.dsl_version not in SUPPORTED_VERSIONS:
        return None  # version lệch → miss, không dùng mù (row giữ lại để dọn)
    return row


# `/api/manifest` đã gỡ: nó phơi manifest của DSL Tin học, thứ không còn tồn
# tại. Hợp đồng mà LLM đọc cho miền hình học là THẺ VĂN PHẠM, và nó sinh từ
# `contract.py` rồi ghép thẳng vào user message — không có bề mặt HTTP nào để
# phơi, và cũng không nên có: một endpoint thứ hai mô tả cùng hợp đồng là một
# nguồn sự thật thứ hai chờ trôi.


@app.get("/api/health")
def health():
    from app.ai.hybrid_offline import build_local_ai_ux_descriptor, local_slm_ready_status

    sys_settings: dict[str, Any] = {}
    try:
        with SessionLocal() as session:
            count = session.query(SimulationCache).count()
            patterns = session.query(SimulationPattern).count()
            reuse = read_metrics(session)
            try:
                sys_settings = _load_system_settings(session)
            except Exception:
                sys_settings = {}
    except Exception:
        _telemetry_log.warning("health database check failed", exc_info=True)
        return JSONResponse(
            status_code=503,
            headers={"Cache-Control": "no-store"},
            content={
                "ok": False,
                "dbConnected": False,
                "db": db_dialect(),
            },
        )
    route_mode = hybrid_route_mode()
    local_stat = local_slm_ready_status(os.environ, route_mode)
    has_key = False
    ai_available = (
        bool(local_stat["localSlmReady"])
        if local_stat["localOnlyMode"]
        else (route_mode == "staging-replay" and bool(os.getenv("HYBRID_REPLAY_CORPUS", "").strip()))
    )
    payload: dict[str, Any] = {
        "ok": True,
        "dbConnected": True,
        "hasKey": has_key,
        "cachedProblems": count,
        "patterns": patterns,
        "reuse": reuse,
        "db": db_dialect(),
        "routeMode": route_mode,
        "localOnlyMode": local_stat["localOnlyMode"],
        "localSlmReady": local_stat["localSlmReady"],
        "localSlmModel": local_stat["localSlmModel"],
        "extractionBackend": local_stat["extractionBackend"],
        "aiAvailable": ai_available,
        "cacheVersion": CACHE_VERSION,
        "policyVersion": _effective_route_d_cache_policy(),
        "maintenanceMode": bool(sys_settings.get("maintenanceMode", False)),
        "allowNewRegistrations": bool(sys_settings.get("allowNewRegistrations", True)),
    }
    if local_stat["localOnlyMode"]:
        ux_body = payload if local_stat["localSlmReady"] else {"reason_code": "MODEL_RUNTIME_UNAVAILABLE"}
        payload["local_ai_ux"] = build_local_ai_ux_descriptor(
            status_code=200,
            body=ux_body,
            local_only=True,
        )
    return payload


_DIAGNOSTICS_NO_STORE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Pragma": "no-cache",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
}


def _runtime_diagnostics_authorized(request: Request) -> bool:
    flag = os.getenv("EXPOSE_RUNTIME_DIAGNOSTICS", "").strip().lower()
    restricted = flag in ("0", "false", "no", "off") or (
        flag not in ("1", "true", "yes", "on") and _is_production_env()
    )
    if not restricted:
        return True
    token = (os.getenv("ALGOSIM_DIAGNOSTICS_TOKEN") or "").strip()
    supplied = (request.headers.get("x-algosim-diagnostics-token") or "").strip()
    if token and len(token) >= 16 and supplied and hmac.compare_digest(supplied, token):
        return True
    cookie = request.cookies.get(accounts_service.SESSION_COOKIE)
    if cookie:
        try:
            with SessionLocal() as db:
                auth = accounts_service.load_session(db, cookie, touch=False)
                if auth is not None and auth.user_id is not None:
                    u = db.get(AccountUser, auth.user_id)
                    if u is not None and u.role == "admin" and not bool(getattr(u, "must_change_password", False)):
                        return True
        except Exception:
            return False
    return False


@app.get("/api/diagnostics/runtime")
def diagnostics_runtime(request: Request):
    """M17-RC1 §A — danh tính runtime máy-đọc (nguồn cho `runtime-doctor`).
    Tách khỏi /api/health để công cụ chẩn đoán không phụ thuộc DB; bật gate theo môi trường production (F-11)."""
    if not _runtime_diagnostics_authorized(request):
        return JSONResponse(
            status_code=403,
            content={"detail": "Runtime diagnostics bị hạn chế hoặc yêu cầu quyền Quản trị viên."},
            headers=_DIAGNOSTICS_NO_STORE_HEADERS,
        )
    return JSONResponse(
        status_code=200,
        content=runtime_identity(),
        headers=_DIAGNOSTICS_NO_STORE_HEADERS,
    )


@app.get("/api/diagnostics/semantic")
def diagnostics_semantic(
    request_id: str | None = None,
    n: int = 5,
    caller: Caller = depends_caller(),
):
    """Chuỗi sự kiện của các lượt phân tích gần nhất — CHỈ QUẢN TRỊ VIÊN (fail-closed)."""
    try:
        caller.require_admin()
    except HTTPException as exc:
        merged_headers = {**(exc.headers or {}), **_DIAGNOSTICS_NO_STORE_HEADERS}
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
            headers=merged_headers,
        ) from exc
    clamped_n = max(1, min(20, int(n)))
    if not bat_telemetry():
        return JSONResponse(
            status_code=200,
            content={"bat": False, "cach_bat": "SEMANTIC_TELEMETRY=1 ở container backend"},
            headers=_DIAGNOSTICS_NO_STORE_HEADERS,
        )
    if request_id:
        return JSONResponse(
            status_code=200,
            content={"bat": True, "ban_ghi": theo_id(request_id)},
            headers=_DIAGNOSTICS_NO_STORE_HEADERS,
        )
    return JSONResponse(
        status_code=200,
        content={"bat": True, "ban_ghi": lan_gan_nhat(clamped_n)},
        headers=_DIAGNOSTICS_NO_STORE_HEADERS,
    )


def _cong_luot_thu(algosim_session: str | None, request: Request | None = None) -> JSONResponse | None:
    """Cổng lượt dùng thử (M18) — CHUNG cho `/api/analyze` và `/api/image/extract`.

    Đọc ảnh cũng tiêu một lượt gọi provider, nên khách đã hết lượt không được
    đọc ảnh vô hạn. Nhưng CHỈ `/api/analyze` ra được mô phỏng mới TIÊU lượt —
    cổng này chỉ KIỂM, không ghi.
    """
    with SessionLocal() as session:
        auth = accounts_service.load_session(session, algosim_session)
        if auth is None:                      # no provider call without a server-issued session
            maint_gate = check_analyze_quota_and_maintenance(session, None, enforce_quota=False)
            if maint_gate is not None:
                session.commit()
                return JSONResponse(
                    status_code=maint_gate[0],
                    content=maint_gate[1],
                    headers={"Cache-Control": "no-store"},
                )
            token = issue_guest_session(session)
            session.commit()
            refused = JSONResponse(status_code=SESSION_REQUIRED[0], content=SESSION_REQUIRED[1],
                                   headers={"Cache-Control": "no-store"})
            set_session_cookie(refused, token, request=request)
            return refused
        if auth is not None and auth.user_id is not None:
            user = session.get(AccountUser, auth.user_id)
            if user is not None and bool(getattr(user, "must_change_password", False)):
                session.commit()
                return JSONResponse(
                    status_code=403,
                    headers={"Cache-Control": "no-store", "X-Axo-Error-Code": "PASSWORD_CHANGE_REQUIRED"},
                    content={
                        "error": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
                        "detail": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
                        "errorCode": "PASSWORD_CHANGE_REQUIRED",
                    },
                )
            if user is not None and getattr(user, "role", None) == "admin":
                can_run = True
            else:
                role = AccountRole(user.role) if user else None
                used = auth.guest_trials_used
                can_run = entitlement_for(
                    role,
                    guest_trials_used=used,
                    guest_trial_limit=effective_guest_trial_limit(session) if role is None else None,
                ).can_run_simulation
        else:
            used = auth.guest_trials_used if auth is not None else 0
            can_run = entitlement_for(
                None,
                guest_trials_used=used,
                guest_trial_limit=effective_guest_trial_limit(session),
            ).can_run_simulation
        if not can_run:
            session.commit()
            return JSONResponse(status_code=402, content={
                "error": "Em đã dùng hết lượt mô phỏng thử. Đăng nhập để tiếp tục thực hành.",
                "reason_code": "guest_trial_exhausted",
            })
        quota_gate = check_analyze_quota_and_maintenance(session, algosim_session)
        if quota_gate is not None:
            session.commit()
            return JSONResponse(status_code=quota_gate[0], content=quota_gate[1])
        session.commit()
    return None


@app.post("/api/preview/hybrid", include_in_schema=False)
async def hybrid_preview(request: Request):
    """Operator-only offline preview. No production cache, quota, credentials or provider transport.

    The body is read and validated only AFTER the OFF and operator gates (a body parameter would make FastAPI answer
    422 with the schema to disabled / unauthorized callers first)."""
    policy = route_policy_snapshot(preview=True)
    headers = {"Cache-Control": "no-store"}
    if not policy.hybrid_preview_enabled:
        return JSONResponse(status_code=404, headers=headers,
                            content={"reason_code": "PREVIEW_DISABLED", "error": "Chế độ xem trước đang tắt."})
    token = os.getenv("HYBRID_ROUTE_D_PREVIEW_TOKEN", "")
    supplied = request.headers.get("X-AlgoSim-Preview-Token", "")
    try:
        local = request.client is not None and ipaddress.ip_address(request.client.host).is_loopback
    except ValueError:
        local = False
    # CORS allows any origin and a page in the operator's browser connects from loopback, so loopback alone proves
    # nothing; an operator tool sends no Origin header — refuse any request that carries one.
    browser = request.headers.get("origin") is not None
    if (browser or not local or len(token) < HYBRID_PREVIEW_TOKEN_MIN_LENGTH
            or not hmac.compare_digest(token.encode(), supplied.encode())):
        return JSONResponse(status_code=403, headers=headers,
                            content={"reason_code": "PREVIEW_FORBIDDEN", "error": "Không được phép mở chế độ xem trước."})
    try:
        body = HybridPreviewBody.model_validate_json(await request.body())
    except ValueError:   # pydantic ValidationError subclasses ValueError
        return JSONResponse(status_code=422, headers=headers,
                            content={"reason_code": "PREVIEW_BODY_INVALID", "error": "Yêu cầu xem trước không hợp lệ."})
    # Declared Route D execution boundary, reached only after the OFF and operator gates.
    from starlette.concurrency import run_in_threadpool

    from app.ai.hybrid_preview import run_preview

    result = await run_in_threadpool(
        run_preview, body.problem_text, getattr(request.app.state, "hybrid_preview_fixtures", None), policy)
    if result is None:
        return JSONResponse(status_code=503, headers=headers, content={"reason_code": "OFFLINE_FIXTURE_REQUIRED",
                            "error": "Chế độ xem trước chỉ chạy dữ liệu kiểm thử offline đã cấu hình trên máy chủ."})
    return JSONResponse(content=result.model_dump(mode="json"), headers=headers)


def _ngoai_pham_vi(text: str) -> dict | None:
    """Phạm vi sản phẩm: hình học không gian, fail closed (xem chú thích ở `analyze`). `None` = trong phạm vi."""
    from app.simulation.error_codes import ErrorCode
    from app.simulation.semantic_program.domain_profile import (
        DOMAIN_HINH_HOC as _MIEN_HH,
        detect_domain as _do_mien,
    )

    if _do_mien(text) == _MIEN_HH:
        return None
    return {
        "status": "unsupported",
        "reason": "Hệ thống này mô phỏng HÌNH HỌC KHÔNG GIAN (Toán 11–12). "
                  "Đề bạn gửi không thuộc phạm vi ấy.",
        "failure_category": "out_of_scope",
        "error_code": ErrorCode.GATE_OUT_OF_SCOPE.value,
        "stage_reached": "domain",
    }


#: `policy_version` of Route D rows (hybrid-master D-02). Their key is `prepare_local_replay(...).cache_key` (exact source
#: + recorded extraction + Route D surface), a namespace the normalized `LLM_ONLY` key never produces; this tag makes the
#: isolation two-way: an `LLM_ONLY` lookup wants `CACHE_VERSION[:fp]`, a Route D lookup wants this, so neither reads the
#: other's row. Bumping `CACHE_VERSION` retires Route D rows too.
#: A process that attaches dynamic construction plans (`DYNAMIC_CONSTRUCTION_MODE=experimental`, read at startup) caches
#: envelopes carrying them: its suffix keeps those rows apart. Off (default) ⇒ suffix `""` ⇒ unchanged `"<CACHE_VERSION>:route-d"`.
from app.simulation.construction.integration import dynamic_cache_policy_suffix as _dynamic_cache_policy_suffix  # noqa: E402

_DEFAULT_ROUTE_D_CACHE_POLICY = f"{CACHE_VERSION}:route-d" + _dynamic_cache_policy_suffix()
ROUTE_D_CACHE_POLICY = _DEFAULT_ROUTE_D_CACHE_POLICY


def _effective_route_d_cache_policy() -> str:
    """Resolve current Route D cache policy, honoring `ROUTE_D_CACHE_POLICY` overrides while separating runtime `off`/`experimental`/`trained_policy` env modes."""
    if ROUTE_D_CACHE_POLICY != _DEFAULT_ROUTE_D_CACHE_POLICY:
        return ROUTE_D_CACHE_POLICY
    return f"{CACHE_VERSION}:route-d" + _dynamic_cache_policy_suffix()


def _served_route_d(row: SimulationCache | None) -> dict | None:
    """A stored Route D response is reused only if it still is a SERVED /4 response; anything else is a MISS."""
    try:
        body = json.loads(row.envelope_json) if row is not None else None
    except ValueError:
        return None
    return body if isinstance(body, dict) and (body.get("route_d") or {}).get("status") == "SERVED" else None


def _dynamic_construction_deferred(response: Any) -> bool:
    """Experimental dynamic construction skipped for a TRANSIENT reason (capacity / timeout / fault): the Hybrid answer
    is served, but caching it would pin "no plans" on every later request for the same problem."""
    env = response.get("envelope") if isinstance(response, dict) else None
    return isinstance(env, dict) and (env.get("dynamic_construction") or {}).get("status") == "DEFERRED"


def _store_route_d(session, key: str, text: str, response: dict) -> None:
    stale = session.query(SimulationCache).filter_by(key=key).first()
    if stale is not None:
        session.delete(stale)
        session.flush()        # same INSERT-before-DELETE trap as the LLM_ONLY write (see `analyze`)
    session.add(SimulationCache(key=key, problem_text=text, simulation_id=str(response["envelope"].get("simulation_id", "")),
                                envelope_json=json.dumps(response, ensure_ascii=False), dsl_version=DSL_VERSION,
                                policy_version=_effective_route_d_cache_policy()))
    session.commit()


_HYBRID_PROVIDER_502_CODES = frozenset({
    "PROVIDER_ERROR", "PROVIDER_BLOCKED", "PROVIDER_REFUSED", "NO_CANDIDATE",
    "PROVIDER_RESPONSE_INVALID", "MALFORMED_RESPONSE_PART", "JSON_INVALID",
    "RESPONSE_TRUNCATED", "MAX_TOKENS", "SCHEMA_VERSION_MISMATCH",
    "REPLAY_SOURCE_IDENTITY_MISMATCH", "LOCAL_SLM_RESPONSE_INVALID",
})


def _hybrid_infra_error(code: str, local: dict | None = None, *, local_only: bool = False) -> JSONResponse:
    """Ánh xạ sự cố hạ tầng / cấu hình / nhà cung cấp trên tuyến Hybrid sang lỗi HTTP có thể khôi phục.
    Tuyệt đối không gán nhãn thành từ chối toán học và không rò rỉ khóa API hay stack trace.

    `local` (chẩn đoán của tuyến cục bộ khi nó đọc thiếu đề và lối dự phòng AI bị khoá): lời báo nói PHẦN NÀO của đề
    chưa đọc được thay vì chỉ "live AI bị khoá"; phân loại vẫn là INFRASTRUCTURE_FAILURE, mã máy ở `local_understanding`."""
    headers = {"Cache-Control": "no-store"}
    if code in ("HYBRID_DEADLINE_EXCEEDED", "LOCAL_SLM_TIMEOUT"):
        status, msg = 504, "Quá trình trích xuất và dựng hình trên máy chủ vượt quá thời gian cho phép. Em hãy thử gửi lại đề bài."
    elif code == "LIVE_AI_DISABLED":
        status, msg = 503, "Máy chủ vận hành bằng mô hình xử lý nội bộ; các chế độ AI đám mây đã ngừng sử dụng."
    elif code == "INVALID_HYBRID_ROUTE_MODE":
        status, msg = 503, "Cấu hình tuyến xử lý trên máy chủ chưa hợp lệ hoặc đã ngừng hỗ trợ. Vui lòng thử lại sau."
    elif code == "LOCAL_ONLY_GENERAL_NOT_APPROVED":
        status, msg = 503, "Chế độ xử lý nội bộ mở rộng chưa được kích hoạt trên máy chủ."
    elif code == "LOCAL_ONLY_CLOUD_VISION_DISABLED":
        status, msg = 503, "Máy chủ hiện xử lý nội bộ và không gửi ảnh tới dịch vụ đọc ảnh đám mây. Em hãy gõ đề hoặc tải tệp DOCX/PDF có chữ."
    elif code == "STAGING_CORPUS_UNAVAILABLE":
        status, msg = 503, "Kho dữ liệu phát lại kiểm thử chưa sẵn sàng trên máy chủ. Vui lòng kiểm tra cấu hình hoặc thử lại sau."
    elif code == "LOCAL_SLM_BUSY":
        status, msg = 503, "Máy chủ đang xử lý nhiều yêu cầu phân tích cùng lúc nên tạm thời quá tải. Em hãy thử gửi lại sau vài giây."
    elif code in ("MODEL_RUNTIME_UNAVAILABLE", "MODEL_CHECKSUM_MISMATCH", "LOCAL_SLM_PROCESS_CRASHED", "INVALID_LOCAL_SLM_MODEL"):
        status, msg = 503, "Bộ đọc đề trên máy chủ tạm thời chưa sẵn sàng. Em vẫn có thể xem các bài mô phỏng mẫu hoặc thử lại sau."
    elif code in _HYBRID_PROVIDER_502_CODES:
        status, msg = 502, "Bộ trích xuất đề bài trên máy chủ gặp sự cố kết nối nội bộ hoặc phản hồi chưa hợp lệ. Em hãy thử gửi lại sau ít phút."
    else:
        status, msg = 503, "Máy chủ gặp sự cố kỹ thuật tạm thời khi xử lý đề bài. Em hãy thử gửi lại sau."
    content: dict[str, Any] = {
        "error": msg,
        "reason_code": code,
        "failure_kind": "INFRASTRUCTURE_FAILURE",
        "failure_dimension": "INFRASTRUCTURE_AVAILABILITY",
        "taxonomy_class": "INFRASTRUCTURE_UNAVAILABLE",
    }
    if local_only:
        from app.ai.hybrid_offline import build_local_ai_ux_descriptor

        ux_desc = build_local_ai_ux_descriptor(status_code=status, body=content, local_only=True)
        content["local_ai_ux"] = ux_desc
        content["error"] = ux_desc["learner_message"]
    summary = (local or {}).get("learner_summary") if code == "LIVE_AI_DISABLED" else None
    if summary and isinstance(local, dict):
        seen = "".join(f" Phần chưa đọc được: «{t}»." for t in summary["unread_excerpts"])
        tail = (
            " Máy chủ đang chạy hoàn toàn cục bộ không dùng AI đám mây; em có thể viết phần đó rõ hơn rồi gửi lại."
            if summary.get("rewrite_may_help")
            else " Máy chủ đang chạy hoàn toàn cục bộ không dùng AI đám mây nên chưa xử lý thêm được bài này."
        )
        content["error"] = f"{summary['message']}{seen}{tail}"
        content["local_understanding"] = {
            "root_cause": local.get("root_cause"),
            "failure_dimension": local.get("failure_dimension"),
            "taxonomy_class": local.get("taxonomy_class"),
            "determinacy_status": local.get("determinacy_status"),
            **summary,
        }
    return JSONResponse(status_code=status, headers=headers, content=content)


async def _analyze_hybrid_route(
    text: str,
    mode: str,
    api_key: str | None,
    algosim_session: str | None,
    source_provenance: InputSourceProvenance | None = None,
) -> Any:
    """Tuyến thực thi chính thức duy nhất của AlgoSim (`HYBRID_ROUTE_MODE` = `local-only-scoped` mặc định | `staging-replay` | local modes).
    Tuyệt đối không còn bất kỳ nhánh hay fallback nào về `LLM_ONLY` hoặc AI đám mây."""
    if mode not in HYBRID_ROUTE_MODES:
        return _hybrid_infra_error("INVALID_HYBRID_ROUTE_MODE")
    is_local_only = mode in LOCAL_ONLY_HYBRID_MODES
    if mode == "local-only-general" and os.getenv("ALLOW_GENERAL_LOCAL_CUTOVER") != "1":
        return _hybrid_infra_error("LOCAL_ONLY_GENERAL_NOT_APPROVED", local_only=True)

    from starlette.concurrency import run_in_threadpool

    from app.ai.hybrid_offline import (
        HYBRID_INFRASTRUCTURE_CODES,
        build_local_ai_ux_descriptor,
        prepare_local_slm_hybrid,
        prepare_local_slm_v9_hybrid,
        prepare_staging_replay,
    )

    from app.ai.local_slm_runtime import LocalSlmRuntimeError

    with record_stage("S04_route_plan_cache_key"):
        try:
            if mode == "staging-replay":
                corpus_path = os.getenv("HYBRID_REPLAY_CORPUS", "")
                plan = await run_in_threadpool(prepare_staging_replay, text, corpus_path)
                if plan is None:
                    return _hybrid_infra_error("STAGING_CORPUS_UNAVAILABLE")
            elif mode == "local-slm":
                plan = await run_in_threadpool(prepare_local_slm_hybrid, text)
            elif mode in ("offline-lab", "local-only-scoped", "local-only-general"):
                plan = await run_in_threadpool(lambda: prepare_local_slm_v9_hybrid(text, mode_tag=mode))
            else:
                return _hybrid_infra_error("INVALID_HYBRID_ROUTE_MODE")
        except LocalSlmRuntimeError as exc:
            return _hybrid_infra_error(exc.reason_code or "INVALID_LOCAL_SLM_MODEL", local_only=is_local_only)

    eff_cache_policy = _effective_route_d_cache_policy()
    response, state = None, "none"
    if plan.cache_key is not None:
        with record_stage("S05_cache_lookup"):
            with SessionLocal() as session:
                row = _cache_lookup(session, plan.cache_key, eff_cache_policy)
                response = _served_route_d(row)
                if response is not None:
                    bg_meta = _analyze_bg_meta.get()
                    if bg_meta is not None:
                        bg_meta["cache_hit_key"] = plan.cache_key
                    else:
                        row.hit_count += 1
                        row.last_used_at = datetime.now(timezone.utc)
                        bump_metrics(session, {"exact_cache_hits": 1, "estimated_llm_calls_saved": 1})
                        session.commit()
                    state = "hit"

    if response is None:
        with record_stage("S06_domain_scope_gate"):
            ngoai = _ngoai_pham_vi(text)
        if ngoai is not None:
            ngoai_body = attach_learner_reason(ngoai)
            if is_local_only:
                ngoai_body = {
                    **ngoai_body,
                    "local_ai_ux": build_local_ai_ux_descriptor(status_code=200, body=ngoai_body, local_only=True),
                }
            return JSONResponse(content=ngoai_body, headers={"Cache-Control": "no-store"})

        async def _compute_miss_once() -> tuple[str, Any, Any]:
            # Double-check cache inside leader in case a previous leader committed just before we entered.
            if plan.cache_key is not None:
                with SessionLocal() as session:
                    rechecked = _served_route_d(_cache_lookup(session, plan.cache_key, eff_cache_policy))
                if rechecked is not None:
                    return ("cache_hit", rechecked, None)

            with record_stage("S07_S12_pipeline_execution"):
                result = await run_in_threadpool(lambda: plan.run())
            code = str(result.receipt.get("code") or "")
            fkind = result.receipt.get("failure_kind")
            obs = DiagnosticObserver(text) if bat_telemetry() else None
            if obs is not None:
                obs.emit("hybrid_route", {"mode": mode, "receipt": result.receipt})
            if (fkind in ("TECHNICAL_FAILURE", "INTEGRITY", "DISABLED")
                    or code in HYBRID_INFRASTRUCTURE_CODES):
                if obs is not None:
                    obs.ket_thuc(None)
                return (
                    "infra",
                    code or "ROUTE_INTERNAL_ERROR",
                    ((result.response or {}).get("route_d") or {}).get("local_diagnostics"),
                )
            response = result.response
            if obs is not None:
                obs.ket_thuc(response.get("envelope") if isinstance(response, dict) else None)
            if plan.cache_key is not None and response["route_d"]["status"] == "SERVED":
                if _dynamic_construction_deferred(response):
                    return ("served_deferred", response, None)
                def _store_result() -> None:
                    with SessionLocal() as session:
                        try:
                            _store_route_d(session, plan.cache_key, text, response)
                            bump_metric(session, "compose_new_count")
                            session.commit()
                        except SQLAlchemyError:  # the answer is already verified: a missed cache write must not lose it
                            session.rollback()

                with record_stage("S13_cache_store"):
                    await run_in_threadpool(_store_result)  # may wait for a lock
                return ("served", response, None)
            from app.ai.hybrid_preview import refine_refusal_response_for_learner

            refined = refine_refusal_response_for_learner(response, text, result.receipt)
            return ("refused", refined, None)

        if plan.cache_key is not None:
            sf_key = (
                plan.cache_key,
                eff_cache_policy,
                mode,
            )
            sf_out = await _analyze_single_flight.do(sf_key, _compute_miss_once)
            kind, payload_or_code, local_diag = sf_out.value
            sf_role = sf_out.role
        else:
            kind, payload_or_code, local_diag = await _compute_miss_once()
            sf_role = "leader"

        if kind == "infra":
            return _hybrid_infra_error(payload_or_code, local_diag, local_only=is_local_only)
        response = payload_or_code
        if kind == "cache_hit":
            bg_meta = _analyze_bg_meta.get()
            if bg_meta is not None and plan.cache_key is not None:
                bg_meta["cache_hit_key"] = plan.cache_key
            state = "hit"
        elif kind == "served":
            state = "coalesced" if sf_role == "follower" else "miss"
        elif kind == "served_deferred":
            state = "coalesced" if sf_role == "follower" else "none"
        else:
            state = "none"

    # The guest trial / daily quota of a SERVED result is charged by the usage ledger (`_analyze_counted`).
    verified_provenance = build_verified_input_provenance(text, source_provenance)
    out_response = (
        {**response, "input_provenance": verified_provenance}
        if verified_provenance is not None and isinstance(response, dict)
        else response
    )
    if is_local_only and isinstance(out_response, dict):
        out_response = {
            **out_response,
            "local_ai_ux": build_local_ai_ux_descriptor(status_code=200, body=out_response, local_only=True),
        }
    return JSONResponse(
        content=out_response,
        headers={
            "Cache-Control": "no-store, private",
            "Vary": "Cookie",
            "X-Algosim-Cache": state,
            "X-Algosim-Cache-Version": CACHE_VERSION,
            "X-Algosim-Policy-Version": eff_cache_policy,
        },
    )


def _analyze_refusal_response(
    status_code: int,
    payload: dict[str, Any],
    *,
    guest_token: str | None = None,
    extra_headers: tuple[tuple[str, str], ...] = (),
    request: Request | None = None,
) -> JSONResponse:
    resp_headers = {"Cache-Control": "no-store", **dict(extra_headers)}
    if isinstance(payload, dict) and payload.get("reason_code") == "PASSWORD_CHANGE_REQUIRED":
        resp_headers["X-Axo-Error-Code"] = "PASSWORD_CHANGE_REQUIRED"
    refused = JSONResponse(status_code=status_code, content=payload, headers=resp_headers)
    if guest_token:
        set_session_cookie(refused, guest_token, request=request)
    return refused


def _ingestion_busy_response(reason_code: str = IngestionBusyError.code) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        headers={"Cache-Control": "no-store", "Retry-After": "5"},
        content={
            "error": (
                "Quá thời gian xử lý tệp. Vui lòng thử lại sau."
                if reason_code == "INGESTION_TIMEOUT"
                else "Hệ thống đang xử lý nhiều tệp cùng lúc. Em thử lại sau vài giây nhé."
            ),
            "reason_code": reason_code,
        },
    )


@app.post("/api/analyze")
async def analyze(body: AnalyzeBody, request: Request, algosim_session: str | None = Cookie(default=None)):
    """Điểm vào sản phẩm chính thức: đề bài tiếng Việt -> Hybrid `/4`.

    Cổng xác thực/phiên đứng TRƯỚC idempotency cache (F-12, Product Security) và phạm vi idempotency gắn với
    phiên + người dùng + vai trò; sau đó quyền hiện hành được áp lên MỌI response (Integrated D2): replay và
    cache-miss chậm luôn xác minh lại trạng thái tài khoản/`must_change_password`, cache-hit nhanh dùng audience
    vừa tính trong chính request này."""
    from starlette.concurrency import run_in_threadpool
    from app.ai.response_projection import project_api_response_for_role

    key = request.headers.get(idempotency.HEADER)
    if key is None:
        result = await _analyze_counted(body, algosim_session, None, request=request)
    else:
        if not idempotency.KEY_RE.fullmatch(key):
            return JSONResponse(
                status_code=400,
                content={"error": "Mã lượt gửi không hợp lệ.", "reason_code": "IDEMPOTENCY_KEY_INVALID"},
                headers={"Cache-Control": "no-store"},
            )
        try:
            access = await run_in_threadpool(verify_analyze_session_access, algosim_session)
        except Exception:
            _telemetry_log.exception("session verification before idempotency failed; the analysis was not run")
            return _hybrid_infra_error("USAGE_LEDGER_UNAVAILABLE")
        if isinstance(access, AnalyzeSessionRefusal):
            return _analyze_refusal_response(
                access.status_code,
                access.payload,
                guest_token=access.guest_token,
                extra_headers=access.headers,
                request=request,
            )

        async def _reverify_before_replay() -> JSONResponse | None:
            latest = await run_in_threadpool(verify_analyze_session_access, algosim_session)
            if isinstance(latest, AnalyzeSessionRefusal):
                return _analyze_refusal_response(
                    latest.status_code,
                    latest.payload,
                    guest_token=latest.guest_token,
                    extra_headers=latest.headers,
                    request=request,
                )
            if latest.scope_key != access.scope_key:
                return _analyze_refusal_response(SESSION_REQUIRED[0], dict(SESSION_REQUIRED[1]), request=request)
            return None

        result = await idempotency.run_once(
            key,
            access.scope_key,
            body.model_dump_json(),
            lambda: _analyze_counted(body, algosim_session, key, request=request),
            user_id=access.user_id,
            verify_before_replay=_reverify_before_replay,
        )
    if result.status_code != 200:
        return result

    bg_meta = _analyze_bg_meta.get()
    cached_aud = bg_meta.get("audience") if bg_meta else None
    is_replay = result.headers.get("Idempotent-Replayed") == "true"
    is_fast_cache_hit = (not is_replay) and (result.headers.get("X-Algosim-Cache") == "hit")

    # Idempotency stores the canonical result. Re-verify current access/role on replays and
    # non-hit responses (e.g., slow cache-MISS runs); keep fast cache-hit SQL overhead bounded.
    if is_fast_cache_hit and cached_aud in ("student", "internal"):
        audience = cached_aud
    else:
        try:
            audience_or_denial = await run_in_threadpool(resolve_analysis_replay_access, algosim_session)
        except Exception:
            _telemetry_log.exception("analysis replay access check failed")
            return _hybrid_infra_error("USAGE_LEDGER_UNAVAILABLE")
        if isinstance(audience_or_denial, tuple):
            return _analysis_access_response(audience_or_denial, request=request)
        audience = "student" if cached_aud == "student" else audience_or_denial
    if audience == "internal":
        return result
    payload = project_api_response_for_role(json.loads(result.body), audience=audience)
    projected = JSONResponse(content=payload, background=result.background)
    content_length = projected.headers["content-length"].encode("ascii")
    projected.raw_headers = [
        (name, value) for name, value in result.raw_headers if name != b"content-length"
    ] + [(b"content-length", content_length)]
    return projected


def _served(resp: Any) -> bool:
    if getattr(resp, "status_code", None) != 200:
        return False
    try:
        return json.loads(resp.body).get("route_d", {}).get("status") == "SERVED"
    except Exception:
        return False


def _analysis_access_response(denial: AnalysisAccessDenial, *, request: Request | None) -> JSONResponse:
    return _analyze_refusal_response(
        denial[0],
        denial[1],
        guest_token=denial[2] if len(denial) == 3 else None,
        request=request,
    )


async def _analyze_counted(
    body: AnalyzeBody,
    algosim_session: str | None,
    attempt_key: str | None,
    *,
    request: Request | None = None,
):
    """Usage ledger around one execution: reserve (gate + atomic counter) BEFORE any provider work, then charge when
    SERVED or release + refund otherwise (`app/accounts/router.py`). A ledger failure answers 503 and runs nothing."""
    from starlette.concurrency import run_in_threadpool

    try:
        with record_stage("S02_usage_ledger_reserve"):
            res = await run_in_threadpool(reserve_analysis_usage, algosim_session, attempt_key)
    except Exception:
        _telemetry_log.exception("usage ledger reservation failed; the analysis was not run")
        return _hybrid_infra_error("USAGE_LEDGER_UNAVAILABLE")
    if isinstance(res, tuple):
        return _analysis_access_response(res, request=request)
    bg_meta = _analyze_bg_meta.get()
    if bg_meta is not None:
        bg_meta["user_id"] = res.user_id
        bg_meta["role"] = res.role
        bg_meta["audience"] = res.audience
    served = False
    try:
        resp = await _analyze_once(body, algosim_session)
        served = _served(resp)
        return resp
    finally:
        with record_stage("S14_usage_ledger_finalize"):
            await run_in_threadpool(finalize_analysis_usage, res, served)


async def _analyze_once(body: AnalyzeBody, algosim_session: str | None):
    che_do_hybrid = hybrid_route_mode()
    if che_do_hybrid not in HYBRID_ROUTE_MODES:
        return _hybrid_infra_error("INVALID_HYBRID_ROUTE_MODE")

    if body.input.type == "image":
        return JSONResponse(
            status_code=400,
            headers={"Cache-Control": "no-store"},
            content={
                "error": "Tuyến phân tích chính thức nhận đề văn bản (hoặc văn bản đã đọc từ ảnh qua bước xem lại `/api/image/extract`). Hãy nhập nội dung đề để dựng hình.",
                "reason_code": "IMAGE_DIRECT_UNSUPPORTED",
            },
        )

    if che_do_hybrid == "local-only-general" and os.getenv("ALLOW_GENERAL_LOCAL_CUTOVER") != "1":
        return _hybrid_infra_error("LOCAL_ONLY_GENERAL_NOT_APPROVED", local_only=True)

    api_key = None
    try:
        with record_stage("S03_input_ingestion_normalization"):
            text = await ingest_to_text(
                body.input.type,
                body.input.content,
                body.input.filename,
                body.input.mime_type,
                api_key,
            )
    except IngestionBusyError as err:
        return _ingestion_busy_response(err.code)
    except IngestError as err:
        return JSONResponse(status_code=400, content={"error": str(err)})

    if len(text) < 10:
        return JSONResponse(
            status_code=400,
            content={"error": "Nội dung đề quá ngắn — hãy nhập/chọn đầy đủ bài toán."},
        )

    if body.input.source_provenance is not None:
        return await _analyze_hybrid_route(
            text,
            che_do_hybrid,
            api_key,
            algosim_session,
            source_provenance=body.input.source_provenance,
        )
    return await _analyze_hybrid_route(
        text,
        che_do_hybrid,
        api_key,
        algosim_session,
    )


@app.post("/api/image/extract")
async def image_extract(
    body: ImageExtractBody, request: Request, algosim_session: str | None = Cookie(default=None)
):
    """TẦNG A: xác thực ảnh và từ chối an toàn ở chế độ local-native (không gọi dịch vụ đọc ảnh đám mây)."""
    from starlette.concurrency import run_in_threadpool

    chan = await run_in_threadpool(_cong_luot_thu, algosim_session, request)
    if chan is not None:
        return chan
    try:
        await run_bounded_ingestion(
            lambda: normalize_image(decode_image_base64(body.content), body.mime_type, body.rotation)
        )
    except IngestionBusyError as err:
        return _ingestion_busy_response(err.code)
    except ImageRejected as err:
        return JSONResponse(status_code=400, content={"error": str(err), "reason_code": err.code})

    return _hybrid_infra_error("LOCAL_ONLY_CLOUD_VISION_DISABLED", local_only=True)


@app.post("/api/input/prepare")
async def input_prepare(
    body: InputPrepareBody, request: Request, algosim_session: str | None = Cookie(default=None)
):
    """Chuẩn bị đầu vào thống nhất sau khi học sinh bấm 'Dựng hình' (Ảnh · PDF · DOCX · Văn bản kèm tệp).

    Tài liệu có text layer sạch (PDF text / DOCX + công thức OMML) được đọc tất định với 0 lượt gọi AI;
    chỉ ảnh hoặc trang scan mới đi qua phát hiện vùng CV nhẹ rồi gọi VLM khi cần.
    """
    from starlette.concurrency import run_in_threadpool

    # SQLite may wait for another response's transaction cleanup on this event loop.
    chan = await run_in_threadpool(_cong_luot_thu, algosim_session, request)
    if chan is not None:
        return chan

    from app.ingestion.document_reader import InputPrepareRejected
    from app.ingestion.unified_input import (
        LiveVisionDisabledError,
        LocalOnlyCloudVisionDisabledError,
        MissingVisionKeyError,
        prepare_unified_input,
    )

    local_only = True
    api_key = None
    try:
        ket_qua = await prepare_unified_input(
            content=body.content,
            declared_mime=body.mime_type,
            filename=body.filename,
            attachments=[a.model_dump() for a in body.attachments] if body.attachments is not None else None,
            request_id=body.request_id,
            user_text=body.user_text,
            selected_candidate_id=body.selected_candidate_id,
            api_key=api_key,
            cache_version=CACHE_VERSION,
            local_only=local_only,
        )
    except IngestionBusyError as err:
        return _ingestion_busy_response(err.code)
    except InputPrepareRejected as err:
        err_payload: dict[str, Any] = {"error": str(err), "reason_code": err.code}
        if body.request_id is not None:
            err_payload["request_id"] = body.request_id
        return JSONResponse(
            status_code=400,
            headers={"Cache-Control": "no-store"},
            content=err_payload,
        )
    except (LocalOnlyCloudVisionDisabledError, MissingVisionKeyError, LiveVisionDisabledError):
        return _hybrid_infra_error("LOCAL_ONLY_CLOUD_VISION_DISABLED", local_only=True)
    except VisionBusy:
        return JSONResponse(
            status_code=429,
            headers={"Cache-Control": "no-store"},
            content={
                "error": "Máy chủ đang xử lý một tệp ảnh khác. Em thử lại sau vài giây nhé.",
                "reason_code": VisionBusy.code,
            },
        )
    except VisionContractError:
        return JSONResponse(
            status_code=502,
            headers={"Cache-Control": "no-store"},
            content={
                "error": "Chưa đọc được nội dung ảnh theo đúng khuôn. Em thử lại, hoặc gõ đề vào ô nhập.",
                "reason_code": VisionContractError.code,
            },
        )
    except VisionUnavailable:
        return JSONResponse(
            status_code=503,
            headers={"Cache-Control": "no-store"},
            content={
                "error": "Dịch vụ đọc ảnh đang bận hoặc mất kết nối. Em thử lại sau, hoặc gõ đề vào ô nhập.",
                "reason_code": VisionUnavailable.code,
            },
        )

    return JSONResponse(content=ket_qua.to_dict(), headers={"Cache-Control": "no-store"})


# ── `/api/edit` ĐÃ GỠ (LEGACY_INFORMATICS_REMOVAL) ─────────────────────────
#
# Endpoint ấy nhận đúng một `simulation_id`: `generic.rule_scene` — một target
# Tin học không còn tồn tại. Sau khi danh mục Tin học thôi tới được sản phẩm,
# nó chỉ có thể trả 400 cho mọi request, tức nó là một cửa dẫn vào tường.
#
# Chỉnh sửa tăng dần cho tuyến hình học là chuyện KHÁC HẲN và chưa được thiết
# kế: config hình học là artifact ĐÃ BIÊN DỊCH (chuỗi khung do interpreter
# sinh), không phải một đặc tả người dùng sửa được bằng patch. Dựng lại nó
# bằng cách vá endpoint cũ sẽ là đặt một nguồn sự thật thứ hai bên cạnh
# compiler — nên nó thuộc một wave thiết kế, không phải một wave dọn dẹp.


# ── `/api/explain` ĐÃ GỠ (repo-cleanup) ────────────────────────────────────
#
# Trợ giúp giải thích trạng thái engine của miền Tin học: người gọi duy nhất là `AIHelpPanel` (không còn gắn vào giao
# diện từ khi gỡ Tin học, `ui-hygiene.test.ts` đã cấm nó hiện ra). Prompt `skills/explain.md` cùng các prompt legacy
# của `LLM_ONLY` đã được gỡ hoàn toàn ở `CACHE_VERSION = "132"`. Khoá: `tests/test_api.py::test_endpoint_tutor_flow_da_xoa` (404).


# ── Editable Construction Steps & Verified Feedback (`step_edit_router`) ─────
from app.simulation.step_edit_router import router as step_edit_router  # noqa: E402

app.include_router(step_edit_router)

# ── Read-only Simulation Sharing (`sharing_router`) ──────────────────────────
from app.sharing import router as sharing_router  # noqa: E402

app.include_router(sharing_router)

# ── Authenticated Personal Library (`library_router`) ────────────────────────
from app.library import router as library_router  # noqa: E402

app.include_router(library_router)

