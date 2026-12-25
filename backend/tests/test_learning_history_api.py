# -*- coding: utf-8 -*-
"""Kiểm chứng API lịch sử tự học gắn với tài khoản (`learning_history_entries`)."""

from __future__ import annotations

from tests.conftest_classroom import api, new_client, register  # noqa: F401


def _sample_payload(history_id: str = "generic.semantic_program::abc12345", title: str = "Thiết diện hình chóp S.ABCD") -> dict:
    return {
        "id": history_id,
        "sampleId": "thiet-dien-chop",
        "title": title,
        "simulationId": "generic.semantic_program",
        "domain": "geometry",
        "envelope": {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "title": title,
            "config": {"spec_version": "1.0", "title": title, "frames": [], "view_steps": []},
        },
        "originalInput": "Cho hình chóp S.ABCD có đáy là hình vuông cạnh a.",
        "lastCursor": 1,
        "stepCount": 5,
        "visualMode": "3d",
    }


def test_history_requires_authentication(api):  # noqa: F811
    assert api.get("/api/history").status_code == 401
    assert api.post("/api/history", json=_sample_payload()).status_code == 401
    assert api.patch("/api/history/abc", json={"lastCursor": 2}).status_code == 401
    assert api.delete("/api/history/abc").status_code == 401
    assert api.delete("/api/history").status_code == 401


def test_history_crud_and_step_progress_persistence(api):  # noqa: F811
    res = register(api, email="hs1@algosim.edu.vn", name="Học sinh 1")
    assert res.status_code == 200

    # Ban đầu rỗng
    empty = api.get("/api/history")
    assert empty.status_code == 200
    assert empty.json()["items"] == []

    # Ghi mục thứ nhất
    p1 = _sample_payload("generic.semantic_program::item1", "Bài 1: Thiết diện hình chóp")
    c1 = api.post("/api/history", json=p1)
    assert c1.status_code == 200
    item1 = c1.json()["item"]
    assert item1["id"] == "generic.semantic_program::item1"
    assert item1["sampleId"] == "thiet-dien-chop"
    assert item1["lastCursor"] == 1
    assert item1["stepCount"] == 5

    # Ghi mục thứ hai
    p2 = _sample_payload("generic.semantic_program::item2", "Bài 2: Giao của mặt phẳng và mặt cầu")
    p2["sampleId"] = "cau-cat-mat-phang"
    c2 = api.post("/api/history", json=p2)
    assert c2.status_code == 200

    # Danh sách sắp theo mới xem gần nhất trước (item2 đứng đầu)
    listed = api.get("/api/history").json()["items"]
    assert [x["id"] for x in listed] == [
        "generic.semantic_program::item2",
        "generic.semantic_program::item1",
    ]

    # Cập nhật bước dựng cho item1 → nhảy lên đầu danh sách và lưu lastCursor = 3
    patched = api.patch(
        "/api/history/generic.semantic_program::item1",
        json={"lastCursor": 3, "stepCount": 5, "visualMode": "3d"},
    )
    assert patched.status_code == 200
    assert patched.json()["item"]["lastCursor"] == 3

    listed_after_patch = api.get("/api/history").json()["items"]
    assert listed_after_patch[0]["id"] == "generic.semantic_program::item1"
    assert listed_after_patch[0]["lastCursor"] == 3

    # Mở lại cùng id không nhân bản bản ghi
    reopen = api.post("/api/history", json={**p1, "lastCursor": 4})
    assert reopen.status_code == 200
    assert len(api.get("/api/history").json()["items"]) == 2
    assert api.get("/api/history").json()["items"][0]["lastCursor"] == 4

    # Xóa 1 mục
    del_one = api.delete("/api/history/generic.semantic_program::item1")
    assert del_one.status_code == 200
    remaining = api.get("/api/history").json()["items"]
    assert [x["id"] for x in remaining] == ["generic.semantic_program::item2"]

    # Xóa toàn bộ
    del_all = api.delete("/api/history")
    assert del_all.status_code == 200
    assert del_all.json()["deleted"] == 1
    assert api.get("/api/history").json()["items"] == []


def test_history_isolated_between_users(api):  # noqa: F811
    client_a = new_client(api)
    client_b = new_client(api)

    assert register(client_a, email="usera@algosim.edu.vn", name="User A").status_code == 200
    assert register(client_b, email="userb@algosim.edu.vn", name="User B").status_code == 200

    payload_a = _sample_payload("generic.semantic_program::sharedkey", "Bài của User A")
    assert client_a.post("/api/history", json=payload_a).status_code == 200

    # User B không nhìn thấy lịch sử của User A
    assert client_b.get("/api/history").json()["items"] == []

    # User B không sửa hoặc xóa được mục của User A
    assert (
        client_b.patch(
            "/api/history/generic.semantic_program::sharedkey",
            json={"lastCursor": 4},
        ).status_code
        == 404
    )
    assert (
        client_b.delete("/api/history/generic.semantic_program::sharedkey").status_code
        == 404
    )

    # User B xóa toàn bộ lịch sử của mình không làm mất lịch sử của User A
    assert client_b.delete("/api/history").status_code == 200
    items_a = client_a.get("/api/history").json()["items"]
    assert len(items_a) == 1
    assert items_a[0]["title"] == "Bài của User A"


def test_history_order_holds_when_writes_share_one_clock_tick(api, monkeypatch):  # noqa: F811
    """Windows' clock ticks every ~15.6 ms: several writes can read the same `now`. The most recently viewed entry must
    still list first (and overflow pruning, which uses the same order, must drop the oldest)."""
    import app.accounts.router as router_mod
    from datetime import datetime as real_dt, timezone as tz

    frozen = real_dt(2026, 11, 6, 12, 0, 0, tzinfo=tz.utc)

    class _Frozen(real_dt):
        @classmethod
        def now(cls, tz=None):  # noqa: ARG003
            return frozen

    monkeypatch.setattr(router_mod, "datetime", _Frozen)
    assert register(api, email="tick@algosim.edu.vn", name="Tick").status_code == 200
    for k in ("k1", "k2", "k3"):
        assert api.post("/api/history", json=_sample_payload(f"generic.semantic_program::{k}", k)).status_code == 200
    assert api.patch("/api/history/generic.semantic_program::k1", json={"lastCursor": 2}).status_code == 200
    ids = [x["id"].split("::")[1] for x in api.get("/api/history").json()["items"]]
    assert ids == ["k1", "k3", "k2"]


def test_history_keeps_hybrid_answer_evidence_and_attempt_identity_verbatim(api):  # noqa: F811
    """Teacher history keeps the exact scene, primed labels, `hybrid_preview` answers + coefficient,
    stamped statement, and attempt ID verbatim on create and update; Student history receives F6 projection."""
    import json
    from pathlib import Path
    from app.accounts.policy import Role
    from tests.route_client import sign_in

    layers = Path(__file__).resolve().parents[2] / (
        "backend/tests/fixtures/rendering/scene3d-usability/inputs/prism-layers.json")
    response = json.loads(layers.read_text(encoding="utf-8"))["rows"]["reference"]["response"]
    envelope = {**response["envelope"], "problem_statement": response["envelope"]["title"],
                "hybrid_preview": {"answers": [{"quantity_id": "kq_q", "coefficient": "30", "symbolic": "30",
                                                "dim": 0, "unit": None}],
                                   "source_provenance": response["route_d"]["source_provenance"]}}
    attempt = "a" + "0123456789abcdef" * 2
    statement = "Cho hình lăng trụ đứng A′B′C′.DEF — √41, ½"
    payload = {"id": attempt, "sampleId": None, "title": "Lăng trụ", "simulationId": envelope["simulation_id"],
               "domain": "geometry", "envelope": envelope, "originalInput": statement, "lastCursor": 3,
               "stepCount": 4, "visualMode": "3d"}

    teacher_client = new_client(api)
    sign_in(teacher_client, role=Role.TEACHER)
    for _ in range(2):                                   # create, then the update path
        assert teacher_client.post("/api/history", json=payload).status_code == 200
        (item,) = teacher_client.get("/api/history").json()["items"]
        assert item["envelope"] == envelope
        assert (item["id"], item["originalInput"], item["sampleId"]) == (attempt, statement, None)

    student_client = new_client(api)
    assert register(student_client, email="hs-evidence@algosim.edu.vn", name="HS").status_code == 200
    assert student_client.post("/api/history", json=payload).status_code == 200
    (stu_item,) = student_client.get("/api/history").json()["items"]
    stu_env = stu_item["envelope"]
    assert (stu_item["id"], stu_item["originalInput"], stu_item["sampleId"]) == (attempt, statement, None)
    assert stu_env["audience"] == "student"
    assert stu_env["hybrid_preview"]["answers"] == []
    assert stu_env["hybrid_preview"]["source_provenance"] == response["route_d"]["source_provenance"]
    assert len(stu_env["scene3d"]["objects"]) == len(envelope["scene3d"]["objects"])


def test_legacy_history_safe_lazy_refresh_and_protections(api, monkeypatch):  # noqa: F811
    """Real legacy-history E2E verification (§VIII):
    - Legacy row from an older cache/policy version is flagged `refreshEligible=True`.
    - Plain reopen `POST /api/history` without explicit version does NOT falsely stamp it current.
    - `POST /api/history/{key}/refresh` upgrades IN PLACE via current pipeline/cache with 0 quota charge,
      preserves row identity/createdAt/originalInput/title/visualMode/history_hidden_at, clamps cursor,
      creates 0 duplicates, updates SavedSimulation.step_count, and keeps SharedSimulation snapshots immutable.
    - Failure / refusal preserves legacy data verbatim (`preserved_legacy`).
    - Teacher-edited (`step_edit_sessions`) and public library sample rows are NEVER overwritten (`skipped`).
    """
    import json
    from datetime import datetime, timezone
    from pathlib import Path
    from sqlalchemy import select
    import app.accounts.router as router_mod
    from app.main import CACHE_VERSION, _effective_route_d_cache_policy
    from app.persistence.classroom_models import LearningHistoryEntry, User, UserAccountMeta
    from app.persistence.library_models import SavedSimulation
    from app.persistence.sharing_models import SharedSimulation
    from app.persistence.step_edit_models import StepEditSessionRecord, ensure_step_edit_tables

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")

    layers = Path(__file__).resolve().parents[2] / (
        "backend/tests/fixtures/rendering/scene3d-usability/inputs/prism-layers.json"
    )
    legacy_resp = json.loads(layers.read_text(encoding="utf-8"))["rows"]["reference"]["response"]
    legacy_env = dict(legacy_resp["envelope"])

    client = new_client(api)
    assert register(client, email="legacy-refresh@algosim.edu.vn", name="Legacy Student").status_code == 200

    real_prompt = "Cho tứ diện đều S.ABC có tất cả các cạnh bằng 6a. Tính bán kính mặt cầu nội tiếp hình chóp S.ABC."
    legacy_created = datetime(2025, 9, 15, 8, 30, 0)
    legacy_key = "legacy_hist_tet_insphere"
    hidden_key = "legacy_hist_hidden_dp2"
    fail_key = "legacy_hist_unsolvable"
    teacher_key = "legacy_hist_teacher_edited"
    sample_key = "legacy_hist_public_sample"

    with router_mod.SessionLocal() as db:
        ensure_step_edit_tables(db.get_bind())
        user = db.execute(select(User).where(User.email == "legacy-refresh@algosim.edu.vn")).scalar_one()
        uid = user.id

        # 1. Standard outdated legacy row + linked SavedSimulation + immutable SharedSimulation
        row_main = LearningHistoryEntry(
            user_id=uid,
            history_key=legacy_key,
            sample_id=None,
            title="Bài tứ diện cũ của em",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(legacy_env, ensure_ascii=False),
            original_input=real_prompt,
            last_cursor=99,
            step_count=4,
            visual_mode="3d",
            cache_version="166",
            policy_version="166:route-d",
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=None,
        )
        # 2. DP-2 hidden outdated row referenced by Personal Library
        row_hidden = LearningHistoryEntry(
            user_id=uid,
            history_key=hidden_key,
            sample_id=None,
            title="Bài ẩn lịch sử đã lưu thư viện",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(legacy_env, ensure_ascii=False),
            original_input=real_prompt,
            last_cursor=2,
            step_count=4,
            visual_mode="3d",
            cache_version=None,
            policy_version=None,
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=legacy_created,
        )
        # 3. Outdated row whose prompt fails/refuses under current strict pipeline -> must preserve legacy
        row_fail = LearningHistoryEntry(
            user_id=uid,
            history_key=fail_key,
            sample_id=None,
            title="Bài cũ không đủ dữ kiện",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(legacy_env, ensure_ascii=False),
            original_input="Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và chiều cao SO = 2a. Tính bán kính mặt cầu nội tiếp hình chóp S.ABCD.",
            last_cursor=1,
            step_count=4,
            visual_mode="3d",
            cache_version="160",
            policy_version="160:route-d",
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=None,
        )
        # 4. Outdated row with committed teacher step edits -> MUST NOT be overwritten
        row_teacher = LearningHistoryEntry(
            user_id=uid,
            history_key=teacher_key,
            sample_id=None,
            title="Bài đã chỉnh bước bởi giáo viên",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(legacy_env, ensure_ascii=False),
            original_input=real_prompt,
            last_cursor=1,
            step_count=4,
            visual_mode="3d",
            cache_version="166",
            policy_version="166:route-d",
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=None,
        )
        # 5. Outdated public sample history row (old 6-step copy with legacy hash, NULL sample_id,
        #    matching canonical sample problem_statement) -> MUST upgrade from verified canonical catalog (0 live AI)
        stale_sample_env = dict(legacy_env)
        stale_sample_env["title"] = "Khoảng cách từ điểm A đến mặt phẳng nghiêng (SBC)"
        stale_sample_env["problem_statement"] = (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, cạnh AB = 3, BC = 4, "
            "cạnh bên SA vuông góc với mặt phẳng đáy (ABC) và SA = 6. "
            "Xác định hình chiếu vuông góc H của A lên mặt phẳng (SBC) và tính khoảng cách d(A, (SBC))."
        )
        row_sample = LearningHistoryEntry(
            user_id=uid,
            history_key=sample_key,
            sample_id=None,
            title="Khoảng cách từ điểm A đến mặt phẳng nghiêng (SBC)",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(stale_sample_env, ensure_ascii=False),
            original_input=None,
            last_cursor=5,
            step_count=6,
            visual_mode="3d",
            cache_version=None,
            policy_version=None,
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=None,
        )
        # 6. Same CACHE_VERSION ("181") but older content-revision policy_version -> MUST be flagged outdated
        same_cv_key = "a_same_cv_old_rev"
        row_same_cv = LearningHistoryEntry(
            user_id=uid,
            history_key=same_cv_key,
            sample_id=None,
            title="Bài cùng CACHE_VERSION khác revision",
            simulation_id=legacy_env["simulation_id"],
            domain="geometry",
            envelope_json=json.dumps(legacy_env, ensure_ascii=False),
            original_input=real_prompt,
            last_cursor=1,
            step_count=4,
            visual_mode="3d",
            cache_version=CACHE_VERSION,
            policy_version=f"{CACHE_VERSION}:route-d:dyn:000000000000",
            created_at=legacy_created,
            updated_at=legacy_created,
            last_viewed_at=legacy_created,
            history_hidden_at=None,
        )
        db.add_all([row_main, row_hidden, row_fail, row_teacher, row_sample, row_same_cv])
        db.flush()
        orig_main_pk = row_main.id
        orig_legacy_json = row_fail.envelope_json

        saved_link = SavedSimulation(
            user_id=uid,
            source_kind="personal_history",
            source_ref=legacy_key,
            title_snapshot="Bài tứ diện cũ của em",
            simulation_id=legacy_env["simulation_id"],
            step_count=4,
            created_at=legacy_created,
            updated_at=legacy_created,
        )
        saved_hidden = SavedSimulation(
            user_id=uid,
            source_kind="personal_history",
            source_ref=hidden_key,
            title_snapshot="Bài ẩn lịch sử đã lưu thư viện",
            simulation_id=legacy_env["simulation_id"],
            step_count=4,
            created_at=legacy_created,
            updated_at=legacy_created,
        )
        share_snap_raw = json.dumps({"immutable": True, "envelope": legacy_env}, ensure_ascii=False)
        share_row = SharedSimulation(
            share_id="shrlegacyimmutable01",
            owner_user_id=uid,
            source_key=f"history:{legacy_key}",
            source_history_key=legacy_key,
            title="Snapshot chia sẻ cũ",
            snapshot_json=share_snap_raw,
            snapshot_sha256="0" * 64,
            access_state="public_link",
            created_at=legacy_created,
        )
        edit_sess = StepEditSessionRecord(
            owner_scope=f"user:{uid}",
            session_id="sess_teacher_01",
            problem_key=f"history:{teacher_key}",
            committed_scene_json=json.dumps({"edited": True}),
            step_overrides_json=json.dumps({"step_1": "Giáo viên tự chỉnh"}),
            revision_count=1,
        )
        db.add_all([saved_link, saved_hidden, share_row, edit_sess])
        db.commit()
        saved_hidden_id = saved_hidden.id

    # A. GET /api/history accurately identifies stale vs protected entries
    list_res = client.get("/api/history")
    assert list_res.status_code == 200
    by_id = {x["id"]: x for x in list_res.json()["items"]}
    assert by_id[legacy_key]["refreshEligible"] is True
    assert by_id[legacy_key]["cacheVersion"] == "166"
    assert by_id[legacy_key]["protectedReason"] is None
    assert by_id[teacher_key]["refreshEligible"] is False
    assert by_id[teacher_key]["protectedReason"] == "TEACHER_STEP_EDITS"
    assert by_id[sample_key]["refreshEligible"] is True
    assert by_id[sample_key]["sampleId"] == "khoang-cach-diem-mat-phang-nghieng"
    assert by_id[sample_key]["protectedReason"] is None
    assert by_id[same_cv_key]["refreshEligible"] is True
    assert by_id[same_cv_key]["cacheVersion"] == CACHE_VERSION

    # B. Plain reopen POST /api/history (no cacheVersion/policyVersion) preserves stale markers
    reopen_post = client.post(
        "/api/history",
        json={
            "id": legacy_key,
            "sampleId": None,
            "title": "Bài tứ diện cũ của em",
            "simulationId": legacy_env["simulation_id"],
            "domain": "geometry",
            "envelope": legacy_env,
            "originalInput": real_prompt,
            "lastCursor": 99,
            "stepCount": 4,
            "visualMode": "3d",
        },
    )
    assert reopen_post.status_code == 200
    assert reopen_post.json()["item"]["refreshEligible"] is True
    assert reopen_post.json()["item"]["cacheVersion"] == "166"

    # C0. A problem this server never solved is not redone for free: neither the record nor the versions the client
    #     sends count as proof, for a signed-in user or for a guest.
    from app.persistence.db import SimulationCache

    never_solved = client.post(f"/api/history/{legacy_key}/refresh")
    assert never_solved.status_code == 200
    assert (never_solved.json()["status"], never_solved.json()["reason"]) == ("preserved_legacy", "NOT_SOLVED_BEFORE")
    with router_mod.SessionLocal() as db:
        assert db.query(SimulationCache).count() == 0
        # The row an older release left behind when it solved the problem, under a key this release no longer computes.
        db.add(SimulationCache(key="0" * 64, problem_text=real_prompt, simulation_id="generic.semantic_program",
                               envelope_json="{}", dsl_version="1.0", policy_version="166:route-d"))
        db.commit()

    # C. Lazy refresh upgrades legacy_key IN PLACE with 0 quota charge
    with router_mod.SessionLocal() as db:
        meta_before = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid)).scalar_one_or_none()
        used_before = meta_before.used_today if meta_before else 0

    ref_res = client.post(f"/api/history/{legacy_key}/refresh")
    assert ref_res.status_code == 200
    ref_body = ref_res.json()
    assert ref_body["status"] == "refreshed", ref_body
    ref_item = ref_body["item"]
    assert ref_item["id"] == legacy_key
    assert ref_item["title"] == "Bài tứ diện cũ của em"
    assert ref_item["originalInput"] == real_prompt
    assert ref_item["cacheVersion"] == CACHE_VERSION
    assert ref_item["policyVersion"] == _effective_route_d_cache_policy()
    assert ref_item["refreshEligible"] is False
    assert ref_item["lastCursor"] < ref_item["stepCount"]
    balls = [o for o in ref_item["envelope"]["scene3d"]["objects"] if o.get("curved_kind") == "ball"]
    assert balls, ref_item["envelope"]["scene3d"]["objects"]
    assert (
        balls[0].get("semantic_role") == "INSCRIBED_SPHERE"
        or "nội tiếp" in str(balls[0].get("label") or "").lower()
    )
    assert ref_body["rawAnalyzePayload"]["route_d"]["status"] == "SERVED"

    # Verify DB invariants: 0 duplicates, same PK & created_at, 0 quota used, SavedSimulation updated, SharedSimulation immutable
    with router_mod.SessionLocal() as db:
        rows_after = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == uid,
                LearningHistoryEntry.history_key == legacy_key,
            )
        ).scalars().all()
        assert len(rows_after) == 1
        assert rows_after[0].id == orig_main_pk
        assert rows_after[0].created_at == legacy_created
        assert rows_after[0].history_hidden_at is None
        meta_after = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid)).scalar_one_or_none()
        assert (meta_after.used_today if meta_after else 0) == used_before
        saved_after = db.execute(
            select(SavedSimulation).where(
                SavedSimulation.user_id == uid,
                SavedSimulation.source_ref == legacy_key,
            )
        ).scalar_one()
        assert saved_after.step_count == ref_item["stepCount"]
        share_after = db.execute(
            select(SharedSimulation).where(SharedSimulation.share_id == "shrlegacyimmutable01")
        ).scalar_one()
        assert share_after.snapshot_json == share_snap_raw

    # D. Second refresh call is immediately up_to_date (idempotent, no re-compute)
    ref_again = client.post(f"/api/history/{legacy_key}/refresh")
    assert ref_again.status_code == 200
    assert ref_again.json()["status"] == "up_to_date"

    # E. DP-2 hidden personal_history entry opened from Personal Library shows refreshEligible=True & refreshes via cache while staying hidden
    open_saved_res = client.get(f"/api/library/saved/{saved_hidden_id}/open")
    assert open_saved_res.status_code == 200
    assert open_saved_res.json()["item"]["refreshEligible"] is True
    ref_hidden = client.post(f"/api/history/{hidden_key}/refresh")
    assert ref_hidden.status_code == 200
    assert ref_hidden.json()["status"] == "refreshed"
    assert ref_hidden.json()["cacheState"] == "hit"
    with router_mod.SessionLocal() as db:
        h_row = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == uid,
                LearningHistoryEntry.history_key == hidden_key,
            )
        ).scalar_one()
        assert h_row.history_hidden_at == legacy_created

    # F. Refusal/failure preserves legacy data verbatim (`preserved_legacy`)
    ref_fail = client.post(f"/api/history/{fail_key}/refresh")
    assert ref_fail.status_code == 200
    assert ref_fail.json()["status"] == "preserved_legacy"
    with router_mod.SessionLocal() as db:
        f_row = db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == uid,
                LearningHistoryEntry.history_key == fail_key,
            )
        ).scalar_one()
        assert f_row.envelope_json == orig_legacy_json
        assert f_row.cache_version == "160"

    # G. Teacher-edited rows are skipped and never overwritten
    ref_teacher = client.post(f"/api/history/{teacher_key}/refresh")
    assert ref_teacher.status_code == 200
    assert ref_teacher.json()["status"] == "skipped"
    assert ref_teacher.json()["reason"] == "TEACHER_STEP_EDITS"

    # H. Outdated PUBLIC_SAMPLE history row upgrades directly from verified canonical catalog (0 live AI)
    ref_sample = client.post(f"/api/history/{sample_key}/refresh")
    assert ref_sample.status_code == 200
    sample_body = ref_sample.json()
    assert sample_body["status"] == "refreshed", sample_body
    assert sample_body["cacheState"] == "canonical_sample"
    sample_item = sample_body["item"]
    assert sample_item["id"] == sample_key
    assert sample_item["sampleId"] == "khoang-cach-diem-mat-phang-nghieng"
    assert sample_item["stepCount"] == 5
    assert sample_item["lastCursor"] == 4
    assert sample_item["refreshEligible"] is False
    sample_objs = sample_item["envelope"]["scene3d"]["objects"]
    assert not any("HC" in str(o.get("id", "")) or str(o.get("label", "")) == "HC" for o in sample_objs if isinstance(o, dict))
    # Idempotent second call on canonical sample -> up_to_date
    ref_sample_again = client.post(f"/api/history/{sample_key}/refresh")
    assert ref_sample_again.status_code == 200
    assert ref_sample_again.json()["status"] == "up_to_date"

    # I. Same CACHE_VERSION with older content-revision policy upgrades cleanly via cache
    ref_same_cv = client.post(f"/api/history/{same_cv_key}/refresh")
    assert ref_same_cv.status_code == 200
    assert ref_same_cv.json()["status"] == "refreshed"
    assert ref_same_cv.json()["item"]["policyVersion"] == _effective_route_d_cache_policy()

    # J. Guest local history refresh endpoint (`POST /api/history/refresh-local`): 0 guest trials deducted,
    #    Mode A student zero-leak projection, /api/health exposes cacheVersion & policyVersion (without runtime key)
    health_res = api.get("/api/health")
    assert health_res.status_code == 200
    health_json = health_res.json()
    assert health_json["cacheVersion"] == CACHE_VERSION
    assert health_json["policyVersion"] == _effective_route_d_cache_policy()
    assert "runtime" not in health_json

    guest_client = api
    guest_ref = guest_client.post(
        "/api/history/refresh-local",
        json={
            "historyKey": "a_guest_legacy_01",
            "originalInput": real_prompt,
            "legacySimulationId": "generic.semantic_program",
            "legacyCacheVersion": CACHE_VERSION,
            "legacyPolicyVersion": f"{CACHE_VERSION}:route-d:dyn:000000000000",
        },
    )
    assert guest_ref.status_code == 200
    guest_body = guest_ref.json()
    assert guest_body["status"] == "refreshed", guest_body
    assert guest_body["cacheVersion"] == CACHE_VERSION
    assert guest_body["policyVersion"] == _effective_route_d_cache_policy()
    assert isinstance(guest_body["envelope"]["scene3d"]["objects"], list)
    # A new problem sent straight to the refresh address is not analysed (`/api/analyze` counts the trial).
    with router_mod.SessionLocal() as db:
        cached_before = db.query(SimulationCache).count()
    guest_new = guest_client.post(
        "/api/history/refresh-local",
        json={
            "historyKey": "a_guest_new_01",
            "originalInput": "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 5a. Tính thể tích khối lập phương ABCD.A'B'C'D'.",
            "legacySimulationId": "generic.semantic_program",
            "legacyCacheVersion": "160",
            "legacyPolicyVersion": "160:route-d",
        },
    )
    assert guest_new.status_code == 200
    assert (guest_new.json()["status"], guest_new.json()["reason"]) == ("preserved_legacy", "NOT_SOLVED_BEFORE")
    assert "envelope" not in guest_new.json()
    with router_mod.SessionLocal() as db:
        assert db.query(SimulationCache).count() == cached_before
    # Guest failure preserves legacy safely
    guest_fail = guest_client.post(
        "/api/history/refresh-local",
        json={
            "historyKey": "a_guest_fail_01",
            "originalInput": "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và chiều cao SO = 2a. Tính bán kính mặt cầu nội tiếp hình chóp S.ABCD.",
            "legacySimulationId": "generic.semantic_program",
            "legacyCacheVersion": "160",
            "legacyPolicyVersion": "160:route-d",
        },
    )
    assert guest_fail.status_code == 200
    assert guest_fail.json()["status"] == "preserved_legacy"


def test_sqlite_init_db_adds_missing_history_version_columns(tmp_path):
    """Legacy local SQLite dev DB (missing cache_version/policy_version/history_hidden_at) upgrades cleanly on init_db()."""
    from sqlalchemy import create_engine, text
    from app.persistence.db import init_db

    db_file = tmp_path / "legacy_local.db"
    eng = create_engine(f"sqlite:///{db_file}")
    with eng.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE learning_history_entries ("
                "id INTEGER PRIMARY KEY, user_id INTEGER, history_key VARCHAR(80), "
                "sample_id VARCHAR(80), title VARCHAR(240), simulation_id VARCHAR(80), "
                "domain VARCHAR(40), envelope_json TEXT, original_input TEXT, "
                "last_cursor INTEGER, step_count INTEGER, visual_mode VARCHAR(8), "
                "created_at DATETIME, updated_at DATETIME, last_viewed_at DATETIME)"
            )
        )
    init_db(eng)
    with eng.connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(learning_history_entries)")).fetchall()}
    assert "cache_version" in cols
    assert "policy_version" in cols
    assert "history_hidden_at" in cols
    eng.dispose()



