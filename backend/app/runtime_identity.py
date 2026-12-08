# -*- coding: utf-8 -*-
"""M17-RC1 §A — DANH TÍNH RUNTIME máy-đọc (chống "container chạy code cũ").

Vì sao cần: container backend từng chạy CACHE_VERSION "7" (thời M10) suốt nhiều
milestone mà KHÔNG gì báo — người dùng chỉ phát hiện khi thử một đề duyệt cây và
nó rơi xuống generic. Không có cách nào biết "runtime ≠ source" ngoài việc đọc
lỗi lạ. Module này phơi bày danh tính runtime để `runtime_doctor` so khớp.

Nguyên tắc: MỌI giá trị DẪN XUẤT từ registry sống — KHÔNG hard-code target/
family nào (thêm target thứ 20 tự vào hash, không phải sửa file này).
"""

from __future__ import annotations

import hashlib
import json
import os

def capability_fingerprint() -> dict:
    """Ảnh chụp NĂNG LỰC ĐANG CHẠY dùng để băm — ổn định, không phụ thuộc thứ
    tự dict hay chi tiết trình bày.

    ─── ĐỔI CHỦ THỂ, KHÔNG ĐỔI MỤC ĐÍCH (LEGACY_INFORMATICS_REMOVAL) ───────

    Bản trước băm `CATALOG` — 24 target Tin học, family, selector, menu LLM.
    Danh mục ấy đã gỡ, và băm một thứ không còn tồn tại thì `runtime_doctor`
    mất đúng khả năng nó sinh ra để có: phát hiện *"container đang chạy mã
    cũ"*.

    Thứ tương đương cho sản phẩm hiện tại là **thẩm quyền của IR hình học** —
    tập phép dựng, toán hạng, phép đo và kiểu bộ nhớ. Thêm một primitive, đổi
    một chữ ký, hẹp một kiểu toán hạng: hash đổi. Đó đúng là lớp thay đổi mà
    một container cũ sẽ im lặng bỏ qua.

    Nguyên tắc cũ giữ nguyên: MỌI giá trị DẪN XUẤT từ bảng sống, không
    hard-code tên phép nào.
    """
    import typing

    from app.simulation.semantic_program.contract import MemoryType
    from app.simulation.semantic_program.ir_static_check import (
        _CHU_KY, _KIEU_DUNG, _KIEU_DO, _TOAN_HANG_LENH,
    )
    from app.simulation.semantic_program.geometry_obligations import (
        GEOMETRY_CHECKERS,
        kieu_kiem_chung_duoc,
    )
    from app.simulation.semantic_program.measure_contract import NGHIA_VU_DO
    from app.simulation.semantic_program.obligations import OBLIGATION_KINDS

    return {
        "domain": "hinh_hoc",
        "bieu_thuc": {
            k: {"tham_so": [[t, sorted(kieu)] for t, kieu in ts], "tra_ve": ra}
            for k, (ts, ra) in sorted(_CHU_KY.items())
        },
        "cau_lenh_dung": dict(sorted(_KIEU_DUNG.items())),
        "toan_hang_lenh": {
            k: [[t, sorted(kieu), ds] for t, kieu, ds in ts]
            for k, ts in sorted(_TOAN_HANG_LENH.items())
        },
        "phep_do": {
            q: [sorted(of), sorted(wrt) if wrt else None]
            for q, (of, wrt) in sorted(_KIEU_DO.items())
        },
        "kieu_bo_nho": sorted(typing.get_args(MemoryType)),
        # Nghĩa vụ CÓ CHECKER — tức thứ hệ thật sự kiểm chứng được, không phải
        # thứ taxonomy khai là tồn tại.
        "nghia_vu": sorted(GEOMETRY_CHECKERS),
        # ── NGỮ NGHĨA CHẤP NHẬN CỦA CỔNG PHỦ (2026-09-03) ───────────────────
        #
        # Thêm sau khi `CURVED_OBLIGATION_COVERAGE_BRIDGE` đo được một lỗ danh
        # tính thật: bảng kiểu chủ thể của nghĩa vụ **quyết định chương trình
        # nào được nhận**, mà đổi nó thì băm này KHÔNG nhúc nhích. Ba chương
        # trình cong đúng bị bác rồi được nhận, cùng một băm năng lực — tức
        # `runtime_doctor` không phân biệt nổi hai container ấy.
        #
        # `_KIEU_DO` ngay trên đã phủ *chữ ký phép đo*; bảng này phủ *cái cổng
        # phủ dùng để phán quyết*. Hai thứ nay dẫn từ một nguồn, nhưng nguồn ấy
        # có thể lại tách ra, và lần tách sau phải làm băm đổi ngay.
        "nghia_vu_chu_the": {
            k: sorted(v) for k, v in sorted(OBLIGATION_KINDS.items())
        },
        # ── NĂNG LỰC KIỂM CHỨNG THẬT SỰ (2026-09-03) ───────────────────────
        #
        # Thêm sau khi `VOLUME_VERIFICATION_BRIDGE` đo được lỗ danh tính thứ
        # BA, nằm sâu hơn một tầng so với `nghia_vu_chu_the`:
        #
        #   container A   check_volume BÁC `curved_solid`
        #   container B   check_volume CHỨNG THỰC `curved_solid`
        #   → cùng `stable_capability_hash`
        #
        # Vì sao hai trường trên không bắt được: `nghia_vu` băm **tên** checker
        # (cả hai đều có "volume"), `nghia_vu_chu_the` băm thứ **cổng phủ cho
        # phép** (cả hai đều {solid, curved_solid} — nó dẫn từ `BANG_PHEP_DO`,
        # vốn đã đúng từ `CURVED_OBLIGATION_COVERAGE_BRIDGE`). Không trường nào
        # hỏi *"bộ kiểm có với tới được không"*. Hai hệ nhận và PHỤC VỤ hai tập
        # chương trình khác nhau mà `runtime_doctor` không phân biệt nổi.
        #
        # KHÔNG băm mã nguồn checker: sửa một chú thích, đổi tên biến hay tách
        # hàm sẽ thành "đổi năng lực", và báo động giả là cách nhanh nhất để một
        # cổng bị tắt (xem `_bam`). Ở đây băm **hợp đồng ngữ nghĩa** — dẫn xuất
        # từ `BANG_PHEP_DO` trừ đi `KHONG_KIEM_DUOC`.
        #
        # PHẠM VI có chủ đích: chỉ nghĩa vụ **ĐO**. Đó đúng là tập mà
        # `test_measure_checker_subject_drift` CHỨNG MINH được, và là tập có
        # tầng so-giá-trị để một chỗ lệch nấp trong đó. Khai rộng hơn là tuyên
        # bố một thứ chưa đo — đúng cái nết đã đẻ ra ba lỗ trước.
        "kiem_chung_do": {
            nv: sorted(kieu_kiem_chung_duoc(nv))
            for nv in sorted(NGHIA_VU_DO)
            if nv in GEOMETRY_CHECKERS
        },
    }


def stable_capability_hash() -> str:
    payload = json.dumps(capability_fingerprint(), ensure_ascii=False,
                         sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _bam(x: str) -> str:
    """Băm nội dung, chuẩn hoá CRLF→LF.

    Bắt buộc: file skill nằm trên bind mount từ host Windows, nên Git đổi cách
    xuống dòng khi chạm file. Không chuẩn hoá thì vân tay lệch giữa host và
    container **mà nội dung không đổi một chữ** — một báo động giả, và báo động
    giả là cách nhanh nhất để một cổng bị tắt.
    """
    return hashlib.sha256(
        x.replace("\r\n", "\n").encode("utf-8")
    ).hexdigest()


def skill_fingerprint() -> dict:
    """Vân tay prompt — ĐO THỨ TIẾN TRÌNH ĐANG GIỮ, không phải thứ trên đĩa.

    `skill_loader.load_skill()` cache nội dung `.md` **trong tiến trình**. Sửa một
    prompt mà quên restart thì tiến trình vẫn giữ bản cũ:

        tren_dia    băm MỌI file `skills/*.md` hiện có
        da_nap      băm nội dung `_skill_cache` — thứ TIẾN TRÌNH ĐANG GIỮ
        cu          skill nào đã nạp mà khác đĩa  ⇒ CẦN RESTART
    """
    from app.ai import skill_loader

    tren_dia = {
        f.stem: _bam(f.read_text(encoding="utf-8"))
        for f in sorted(skill_loader.SKILLS_DIR.glob("*.md"))
    }
    da_nap = {ten: _bam(noi_dung)
              for ten, noi_dung in sorted(skill_loader._skill_cache.items())}
    cu = sorted(t for t, h in da_nap.items() if tren_dia.get(t) != h)

    try:
        from app.simulation.semantic_program.grammar_card import grammar_card

        # ⚠️ BĂM CẢ HAI BẢN THẺ (2026-09-04, `CARD_CATEGORY_AFFORDANCE`).
        #
        # Bản trước băm `grammar_card()` — bản MẶC ĐỊNH, tức thẻ Tin học. Nhưng
        # sản phẩm hiện tại là hình học, và thứ THẬT SỰ ghép vào user message là
        # `grammar_card("hinh_hoc")`. Nghĩa là: đổi đúng cái thẻ mô hình đọc thì
        # vân tay **không nhúc nhích**, còn đổi một thẻ không ai gửi thì nó đỏ.
        #
        # Đây đúng lớp lỗi "nghĩa đổi mà danh tính không đổi" mà chính vân tay
        # này sinh ra để chặn, và nó nằm ngay trong vân tay ấy. Phát hiện khi
        # wave này sửa thẻ hình học và cổng khoá cache lẽ ra phải đỏ thì lại im.
        the = _bam(json.dumps({
            "mac_dinh": _bam(grammar_card()),
            "hinh_hoc": _bam(grammar_card("hinh_hoc")),
        }, sort_keys=True))
    except Exception:  # noqa: BLE001 — chẩn đoán không được giết tiến trình
        the = "unavailable"

    return {
        "tren_dia": tren_dia,
        "da_nap": da_nap,
        "cu": cu,
        "grammar_card": the,
        # Một con số để so nhanh. KHÔNG dùng nó thay `cu`: hai vân tay tổng thể
        # khớp nhau vẫn có thể che một skill đã nạp bị cũ, vì `da_nap` là tập con.
        "tong": _bam(json.dumps(tren_dia, sort_keys=True)),
    }


def _presentation_surface_hash() -> str:
    """Content-only hash of student presentation copy, canonical method dedup, and bridge versions."""
    from pathlib import Path
    import app.simulation.construction as construction_mod
    from app.simulation.construction import (
        educational_presentation as ep,
        graph as cg,
        integration as ci,
        presentation_adapter as pa,
    )

    payload = {
        "scene3d_bridge_version": construction_mod.SCENE3D_BRIDGE_VERSION,
        "presentation_validator_version": construction_mod.PRESENTATION_VALIDATOR_VERSION,
        "educational_presentation": _bam(Path(ep.__file__).read_text(encoding="utf-8")),
        "presentation_adapter": _bam(Path(pa.__file__).read_text(encoding="utf-8")),
        "construction_graph": _bam(Path(cg.__file__).read_text(encoding="utf-8")),
        "construction_integration": _bam(Path(ci.__file__).read_text(encoding="utf-8")),
    }
    return _bam(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def _role_projection_surface_hash() -> str:
    """Content-only hash of server-side F6 role projection policy & sanitizers."""
    from pathlib import Path
    import app.ai.response_projection as rp

    payload = {
        "student_projection_version": rp.STUDENT_PROJECTION_VERSION,
        "answer_disclosure_policy_student": rp.ANSWER_DISCLOSURE_POLICY_STUDENT,
        "response_projection": _bam(Path(rp.__file__).read_text(encoding="utf-8")),
    }
    return _bam(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def semantic_environment_fingerprint() -> dict:
    """MÔI TRƯỜNG SINH NGỮ NGHĨA — mọi đầu vào TĨNH quyết định nghĩa của một
    envelope, gom thành một vân tay.

    ─── LỖ NÓ BỊT ────────────────────────────────────────────────────────────

    Khoá cache là *text đã chuẩn hoá + `CACHE_VERSION`*. Đổi một prompt, một
    lược đồ gửi cho mô hình, hay một chữ ký IR mà **quên bump** thì đề đã phân
    tích tiếp tục được phục vụ bằng envelope sinh từ **một phiên bản hệ không
    còn tồn tại**, và không gì phát hiện. `CURRENT_ARCHITECTURE_GAP_AUDIT §12`
    gọi tên nó: *"meaning changes but cache identity does not"*.

    Hàm này KHÔNG đổi khoá cache. Nó cho một test khoá `CACHE_VERSION` vào môi
    trường sinh, để một thay đổi mang nghĩa **không thể lặng lẽ xanh**. Đó là
    **kỷ luật phiên bản được máy cưỡng chế**, không phải cache địa chỉ theo nội
    dung.

    ─── VÌ SAO NĂM THÀNH PHẦN NÀY, KHÔNG NHIỀU HƠN ──────────────────────────

    Chỉ gồm thứ **tĩnh** và **thật sự tới được mô hình** hoặc **quyết định
    chương trình nào được nhận**:

      `prompts`          mọi `skills/*.md`, dẫn từ `gemini.SKILLS_DIR` — CÙNG
                         thư mục runtime nạp, nên thêm một file prompt mới là
                         nó tự vào vân tay, không phải nhớ sửa danh sách nào.
      `grammar_card`     thẻ văn phạm ghép vào user message.
      `synthesis_schema` `responseSchema` của lượt tổng hợp.
      `analyze_schema`   `responseSchema` của lượt đọc đề.
      `capability`       `stable_capability_hash()` — chữ ký IR và tập checker.

    KHÔNG băm lại thứ đã được thành phần khác phủ: `manh_hop_dong` (mảnh hợp
    đồng gửi kèm lượt sửa) chọn **các dòng của chính thẻ**, nên `grammar_card`
    đã phủ nó; băm thêm là băm cùng một sự thật hai lần.

    KHÔNG băm `pipeline.py` nguyên tệp. Nó dài 794 dòng và gần hết là luồng
    điều khiển; băm cả tệp thì mọi lần sửa logic không liên quan đều làm cổng
    đỏ — và một báo động giả là cách nhanh nhất để một cổng bị tắt.

    ⚠️ **Giới hạn còn lại, khai chính xác:** vài câu bọc tiếng Việt nằm trong
    `pipeline.py` (*"Hãy sửa ĐÚNG chỗ đó…"*, tiêu đề khối dữ kiện/nghĩa vụ)
    **không** nằm trong vân tay. Chúng có tới mô hình, nên sửa chúng vẫn cần
    bump theo quy ước — chỉ là chưa có máy canh. Muốn phủ nốt thì mở rộng
    **chính hàm này**, đừng dựng vân tay thứ hai.
    """
    from app.ai.adapter4_route import ADAPTER_V4_VERSION, ROUTE_D_SIMULATION_V4_SCHEMA_VERSION
    from app.ai.adaptive_input_router import ADAPTIVE_INPUT_ROUTER_VERSION
    from app.ai.local_geometry_parser import LOCAL_GEOMETRY_PARSER_VERSION
    from app.ai.typed_fact_next_extraction import typed_fact_next_surface_fingerprint
    from app.simulation.geometry_functions import engine, planner, registry
    from app.simulation.geometry_functions.trig_construction_certificates import (
        TRIG_CONSTRUCTION_CERTIFICATE_VERSION,
    )
    from app.simulation.geometry_functions.typed_fact_next import TYPED_FACT_NEXT_V2_SCHEMA_VERSION
    from app.simulation.semantic_program.analyze_contract import analyze_schema_for
    from app.simulation.semantic_program.contract import generate_json_schema

    vt = skill_fingerprint()

    def _bam_json(x) -> str:
        return _bam(json.dumps(x, ensure_ascii=False, sort_keys=True))

    from app.ai.local_slm_runtime import (
        compute_model1_semantic_fingerprint,
        resolve_local_slm_model_spec,
        resolve_ss1_dev_baseline_enabled,
    )

    default_ptr = None if resolve_ss1_dev_baseline_enabled() else "v9-active"
    m1_spec = resolve_local_slm_model_spec(os.getenv("LOCAL_SLM_MODEL") or default_ptr)
    m1_semantic_fp = compute_model1_semantic_fingerprint(force_recompute=True)

    dyn_surface: dict[str, str] = {"mode": "off", "advisor_mode": "off", "integration_version": "none"}
    try:
        import app.simulation.construction as construction_mod
        from app.simulation.construction.integration import (
            INTEGRATION_ADAPTER_VERSION,
            resolve_dynamic_construction_mode,
        )
        from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode
        from app.simulation.construction.policy import (
            DEFAULT_SEARCH_ENGINE,
            SEARCH_ENGINES,
            operator_contract_hash,
            trained_policy_cache_identity,
        )

        eff_dyn_mode = resolve_dynamic_construction_mode()
        eff_adv_mode = resolve_model2_advisor_mode() if eff_dyn_mode != "off" else "off"
        eff_engine = (os.getenv("AXO_CONSTRUCTION_SEARCH_ENGINE") or DEFAULT_SEARCH_ENGINE).strip().lower()
        if eff_engine not in SEARCH_ENGINES:
            eff_engine = DEFAULT_SEARCH_ENGINE
        dyn_surface = {
            "mode": eff_dyn_mode,
            "advisor_mode": eff_adv_mode,
            "search_engine": eff_engine,
            "trained_policy_identity": trained_policy_cache_identity() if eff_dyn_mode != "off" else "",
            "integration_version": INTEGRATION_ADAPTER_VERSION,
            "operator_contract_hash": operator_contract_hash(),
            "scene3d_bridge_version": construction_mod.SCENE3D_BRIDGE_VERSION,
            "presentation_validator_version": construction_mod.PRESENTATION_VALIDATOR_VERSION,
        }
    except ImportError:
        pass

    hybrid_surface = {
        "registry_version": registry.REGISTRY_VERSION,
        "planner_version": planner.PLANNER_VERSION,
        "engine_version": engine.ENGINE_VERSION,
        "response_contract": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "adapter_version": ADAPTER_V4_VERSION,
        "envelope_version": ROUTE_D_SIMULATION_V4_SCHEMA_VERSION,
        "local_parser_version": LOCAL_GEOMETRY_PARSER_VERSION,
        "adaptive_router_version": ADAPTIVE_INPUT_ROUTER_VERSION,
        "trig_construction_certificate_version": TRIG_CONSTRUCTION_CERTIFICATE_VERSION,
        "model1_semantic_fingerprint": m1_semantic_fp,
        "model1_default_sha256": m1_spec.sha256,
        "dynamic_construction_surface": dyn_surface,
    }

    return {
        "prompts": vt["tong"],
        "grammar_card": vt["grammar_card"],
        "synthesis_schema": _bam_json(generate_json_schema()),
        # /13: chỉ schema hình học — schema Tin học đã gỡ khỏi sản phẩm.
        "analyze_schema": _bam_json([analyze_schema_for("hinh_hoc")]),
        "capability": stable_capability_hash(),
        "typed_fact_next_surface": typed_fact_next_surface_fingerprint(),
        "model1_semantic_fingerprint": m1_semantic_fp,
        "dynamic_construction_surface": _bam_json(dyn_surface),
        "presentation_surface": _presentation_surface_hash(),
        "role_projection_surface": _role_projection_surface_hash(),
        "hybrid_route_surface": _bam_json(hybrid_surface),
    }


def semantic_environment_hash() -> str:
    """Một chuỗi để so — băm của `semantic_environment_fingerprint()`."""
    return _bam(json.dumps(semantic_environment_fingerprint(),
                           ensure_ascii=False, sort_keys=True))


def _resolve_subject_code_identity() -> dict[str, Any]:
    """Resolve concrete source commit, backend tree hash, and build timestamp without shell drift."""
    import subprocess
    from pathlib import Path

    backend_dir = Path(__file__).resolve().parents[1]
    repo_root = backend_dir.parent
    git_sha = str(os.getenv("ALGOSIM_GIT_SHA") or "").strip()
    local_git_sha = ""
    git_tree = str(os.getenv("ALGOSIM_BACKEND_TREE_SHA") or "").strip()
    build_ts = str(os.getenv("ALGOSIM_BUILD_TIME") or "").strip()
    frontend_hash = str(os.getenv("ALGOSIM_FRONTEND_BUILD_SHA") or "").strip()

    if (repo_root / ".git").exists():
        try:
            local_git_sha = subprocess.check_output(
                ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=1.5,
            ).strip()
        except Exception:
            local_git_sha = ""
    if (not git_tree or git_tree.lower() == "unknown") and (repo_root / ".git").exists():
        try:
            git_tree = subprocess.check_output(
                ["git", "-C", str(repo_root), "rev-parse", "HEAD:backend"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=1.5,
            ).strip()
        except Exception:
            git_tree = ""
    if not build_ts or build_ts.lower() == "unknown":
        try:
            if (repo_root / ".git").exists():
                build_ts = subprocess.check_output(
                    ["git", "-C", str(repo_root), "show", "-s", "--format=%cI", "HEAD"],
                    text=True,
                    stderr=subprocess.DEVNULL,
                    timeout=1.5,
                ).strip()
        except Exception:
            build_ts = ""

    # Deterministic working-tree hash over `backend/app/**/*.py` (works offline & in Docker without `.git`)
    h_app = hashlib.sha256()
    app_dir = backend_dir / "app"
    for py_path in sorted(app_dir.rglob("*.py")):
        try:
            rel = py_path.relative_to(backend_dir).as_posix()
            raw = py_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            h_app.update(rel.encode("utf-8"))
            h_app.update(b"\0")
            h_app.update(hashlib.sha256(raw.encode("utf-8")).digest())
        except OSError:
            continue
    app_tree_sha = h_app.hexdigest()

    if not frontend_hash:
        fe_dist_idx = repo_root / "frontend" / "dist" / "index.html"
        if fe_dist_idx.is_file():
            try:
                frontend_hash = _bam(fe_dist_idx.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                frontend_hash = "unavailable"
        else:
            frontend_hash = "not_built"

    return {
        "git_sha": git_sha if (git_sha and git_sha.lower() != "unknown") else "unknown",
        "source_git_sha": local_git_sha or f"worktree:{app_tree_sha[:12]}",
        "backend_git_tree_sha": git_tree or "no_git_tree",
        "backend_app_tree_sha256": app_tree_sha,
        "frontend_build_identity": frontend_hash,
        "build_timestamp": build_ts or "source_worktree_untagged",
    }


def runtime_identity() -> dict:
    """Danh tính runtime máy-đọc cho kiến trúc chính thức Hybrid `/4`."""
    from app.main import CACHE_VERSION, hybrid_route_mode
    from app.ai.hybrid_offline import hybrid_route_identity
    from app.ai.route_policy import HYBRID_PREVIEW_TOKEN_MIN_LENGTH, route_policy_snapshot

    kn = capability_fingerprint()
    env = dict(os.environ)
    policy = route_policy_snapshot(env)
    preview = route_policy_snapshot(env, preview=True)
    route_d: dict = {"enabled": False}
    if preview.hybrid_preview_enabled:
        from app.ai.hybrid_preview import preview_runtime_identity

        route_d = {**preview_runtime_identity(preview), "token_configured":
                   len(env.get("HYBRID_ROUTE_D_PREVIEW_TOKEN", "")) >= HYBRID_PREVIEW_TOKEN_MIN_LENGTH}
    h_mode = hybrid_route_mode()
    hybrid_rt = hybrid_route_identity(h_mode, env)
    subj = _resolve_subject_code_identity()
    return {
        "route_policy": {"default_route_mode": policy.default_route_mode,
                         "fingerprint": policy.fingerprint()},
        "hybrid_route": hybrid_rt,
        "hybrid_route_mode": h_mode,
        "hybrid_route_d_preview": route_d,
        "git_sha": subj["git_sha"],
        "backend_git_tree_sha": subj["backend_git_tree_sha"],
        "backend_app_tree_sha256": subj["backend_app_tree_sha256"],
        "frontend_build_identity": subj["frontend_build_identity"],
        "build_timestamp": subj["build_timestamp"],
        "cache_version": CACHE_VERSION,
        "domain": "hinh_hoc",
        "expression_count": len(kn["bieu_thuc"]),
        "construct_statement_count": len(kn["cau_lenh_dung"]),
        "measure_count": len(kn["phep_do"]),
        "obligation_count": len(kn["nghia_vu"]),
        "stable_capability_hash": stable_capability_hash(),
        "skills": skill_fingerprint(),
        "semantic_telemetry": os.getenv("SEMANTIC_TELEMETRY", "0"),
        "local_slm_model": hybrid_rt.get("local_slm_model_key") or "qwen3-0.6b-axo-v9-q4_k_m",
        "dev_reload": os.getenv("DEV_RELOAD", "0"),
        "simulation_id": "generic.semantic_program",
        "expressions": sorted(kn["bieu_thuc"]),
        "construct_statements": sorted(kn["cau_lenh_dung"]),
        "measures": sorted(kn["phep_do"]),
    }
