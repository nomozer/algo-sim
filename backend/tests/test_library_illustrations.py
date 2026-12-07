# -*- coding: utf-8 -*-
"""Tests for bounded Personal Library Illustration batch retrieval (`POST /api/library/saved/illustrations`)."""

from __future__ import annotations

import importlib
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import event, select

from app.accounts import router as accounts_router
from app.library.service import MAX_ILLUSTRATION_BATCH_IDS

library_router = importlib.import_module("app.library.router")
from app.persistence.classroom_models import LearningHistoryEntry, User, UserAccountMeta
from app.sharing.snapshot import SHARE_SNAPSHOT_SCHEMA_VERSION
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


@pytest.fixture(autouse=True)
def _clear_rate_buckets():
    accounts_router._AUTH_RATE_BUCKETS.clear()
    library_router._BATCH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()
    library_router._BATCH_RATE_BUCKETS.clear()


def _valid_scene(apex_z: str = "3", label: str = "S.ABC") -> dict:
    return {
        "objects": [
            {"id": "pt_S", "type": "point3", "label": "S", "notation": "S", "xyz": ["0", "0", apex_z]},
            {"id": "pt_A", "type": "point3", "label": "A", "notation": "A", "xyz": ["-1", "-1", "0"]},
            {"id": "pt_B", "type": "point3", "label": "B", "notation": "B", "xyz": ["1", "-1", "0"]},
            {"id": "pt_C", "type": "point3", "label": "C", "notation": "C", "xyz": ["0", "1", "0"]},
            {
                "id": "sol_SABC",
                "type": "solid",
                "label": label,
                "vertices": [
                    ["0", "0", apex_z],
                    ["-1", "-1", "0"],
                    ["1", "-1", "0"],
                    ["0", "1", "0"],
                ],
                "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 2, 3]],
            },
        ],
        "events": [
            {
                "step_index": 0,
                "action": "show",
                "object": "sol_SABC",
                "objects": ["pt_S", "pt_A", "pt_B", "pt_C", "sol_SABC"],
                "depends": [],
                "explanation": "Dựng hình chóp",
            }
        ],
        "free_objects": [],
    }


def _history_payload(
    history_key: str,
    title: str,
    *,
    apex_z: str = "3",
    domain: str = "geometry",
    scene3d: dict | None = None,
) -> dict:
    sc = _valid_scene(apex_z=apex_z) if scene3d is None else scene3d
    return {
        "id": history_key,
        "sampleId": None,
        "title": title,
        "simulationId": "generic.semantic_program",
        "domain": domain,
        "envelope": {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": domain,
            "title": title,
            "scene3d": sc,
            "config": {"spec_version": "1.0", "title": title, "frames": [], "view_steps": []},
        },
        "originalInput": f"Đề bài {title}",
        "lastCursor": 0,
        "stepCount": 1,
        "visualMode": "3d",
    }


def _verify_user(email: str, *, role: str = "student") -> int:
    from app.accounts import tokens as account_tokens

    with accounts_router.SessionLocal() as db:
        u = db.execute(select(User).where(User.email == email)).scalar_one()
        u.role = role
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is None:
            meta = UserAccountMeta(user_id=u.id, status="active")
            db.add(meta)
        else:
            meta.status = "active"
        account_tokens.mark_email_verified(db, u, method="test")
        db.commit()
        return u.id


def test_library_illustration_batch_validation_and_authorization(api):
    anon = api
    owner = new_client(api)
    other = new_client(api)
    if True:
        assert anon.post("/api/library/saved/illustrations", json={"savedIds": [1]}).status_code == 401

        assert register(owner, email="owner-illus@axo.edu.vn", name="Owner").status_code == 200
        assert register(other, email="other-illus@axo.edu.vn", name="Other").status_code == 200
        _verify_user("owner-illus@axo.edu.vn")
        _verify_user("other-illus@axo.edu.vn")

        assert owner.post("/api/history", json=_history_payload("h-own-1", "Bài riêng tư")).status_code == 200
        saved_res = owner.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "h-own-1"})
        assert saved_res.status_code == 201
        own_saved_id = saved_res.json()["item"]["id"]

        # Validation guards
        assert owner.post("/api/library/saved/illustrations", content=b"{bad-json").status_code == 400
        assert owner.post("/api/library/saved/illustrations", json=[1]).status_code == 422
        assert owner.post("/api/library/saved/illustrations", json={"savedIds": []}).status_code == 422
        assert owner.post("/api/library/saved/illustrations", json={"savedIds": [True]}).status_code == 422
        assert owner.post("/api/library/saved/illustrations", json={"savedIds": [-5]}).status_code == 422
        assert owner.post(
            "/api/library/saved/illustrations",
            json={"savedIds": list(range(1, MAX_ILLUSTRATION_BATCH_IDS + 2))},
        ).status_code == 422
        oversized = "{" + '"pad":"' + ("x" * 5000) + '"}'
        assert owner.post("/api/library/saved/illustrations", content=oversized.encode("utf-8")).status_code == 413

        # Spoofing owner ID -> 403
        spoof = owner.post("/api/library/saved/illustrations", json={"savedIds": [own_saved_id], "userId": 99999})
        assert spoof.status_code == 403
        assert spoof.json()["errorCode"] == "OWNER_SPOOFING_REJECTED"

        # IDOR prevention: other user requesting owner's savedId receives empty list
        idor = other.post("/api/library/saved/illustrations", json={"savedIds": [own_saved_id]})
        assert idor.status_code == 200
        assert idor.json()["items"] == []


def test_library_illustration_batch_covers_dp2_dp3_shared_revisions_and_revocation(api):
    owner = new_client(api)
    viewer = new_client(api)
    if True:
        assert register(owner, email="owner2@axo.edu.vn", name="Owner 2").status_code == 200
        assert register(viewer, email="viewer2@axo.edu.vn", name="Viewer 2").status_code == 200
        _verify_user("owner2@axo.edu.vn")
        _verify_user("viewer2@axo.edu.vn")

        # 1. Create an oldest history item, save it (DP-3 > 30 boundary), and create + hide DP-2 item
        assert viewer.post("/api/history", json=_history_payload("h-old-saved", "Bài rất cũ DP-3", apex_z="4")).status_code == 200
        r_dp3 = viewer.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "h-old-saved"})
        assert r_dp3.status_code == 201
        dp3_id = r_dp3.json()["item"]["id"]

        assert viewer.post("/api/history", json=_history_payload("h-dp2-hidden", "Bài ẩn DP-2", apex_z="5")).status_code == 200
        r_dp2 = viewer.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "h-dp2-hidden"})
        assert r_dp2.status_code == 201
        dp2_id = r_dp2.json()["item"]["id"]
        assert viewer.delete("/api/history/h-dp2-hidden").status_code == 200

        # Push 32 newer history items after hiding h-dp2-hidden so h-old-saved sits outside top-30 /api/history
        for i in range(32):
            assert viewer.post("/api/history", json=_history_payload(f"h-new-{i}", f"Bài mới {i}")).status_code == 200

        # Confirm /api/history contains NEITHER h-old-saved (outside top 30) NOR h-dp2-hidden (DP-2 hidden)
        hist_keys_after = [h["id"] for h in viewer.get("/api/history").json()["items"]]
        assert len(hist_keys_after) == 30
        assert "h-old-saved" not in hist_keys_after
        assert "h-dp2-hidden" not in hist_keys_after

        # 2. Owner shares snapshot (apex_z="6"), viewer saves it, THEN owner edits own history (apex_z="9")
        assert owner.post("/api/history", json=_history_payload("h-owner-src", "Bài chia sẻ", apex_z="6")).status_code == 200
        sh_res = owner.post(
            "/api/shares",
            json={
                "sourceKey": "personal:h-owner-src",
                "sourceHistoryKey": "h-owner-src",
                "snapshot": {
                    "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
                    "title": "Ảnh chụp bất biến z=6",
                    "problemStatement": "Đề bài chia sẻ",
                    "simulationId": "generic.semantic_program",
                    "domain": "geometry",
                    "scene3d": _valid_scene(apex_z="6"),
                },
            },
        )
        assert sh_res.status_code == 201
        share_id = sh_res.json()["shareId"]

        r_sh = viewer.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id})
        assert r_sh.status_code == 201
        shared_saved_id = r_sh.json()["item"]["id"]

        # Owner mutates original history -> shared_link MUST keep immutable snapshot apex_z="6"
        assert owner.post("/api/history", json=_history_payload("h-owner-src", "Bài chia sẻ", apex_z="9")).status_code == 200

        # 3. Bookmark public_sample + corrupt scene entry
        r_pub = viewer.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"})
        assert r_pub.status_code == 201
        pub_id = r_pub.json()["item"]["id"]

        assert viewer.post(
            "/api/history",
            json=_history_payload("h-corrupt", "Bài thiếu Scene3D", scene3d={"objects": [], "events": [], "free_objects": []}),
        ).status_code == 200
        r_corrupt = viewer.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "h-corrupt"})
        assert r_corrupt.status_code == 201
        corrupt_id = r_corrupt.json()["item"]["id"]

        # Check GET /api/library/saved returns illustrationRevision on DP-2, DP-3, shared_link & None on public_sample/corrupt
        listed = {x["id"]: x for x in viewer.get("/api/library/saved").json()["items"]}
        assert listed[dp3_id]["illustrationRevision"].startswith("hist:")
        assert listed[dp2_id]["illustrationRevision"].startswith("hist:")
        assert listed[shared_saved_id]["illustrationRevision"].startswith("share:")
        assert listed[pub_id]["illustrationRevision"] is None
        assert listed[corrupt_id]["illustrationRevision"] is None

        # Check Batch endpoint returns exact Scene3D for DP-2, DP-3, shared snapshot; no History revival; O(1) bounded queries
        query_count = 0
        data_queries = 0

        def _count_sql(conn, cursor, statement, parameters, context, executemany):
            nonlocal query_count, data_queries
            upper = statement.lstrip().upper()
            if upper.startswith("SELECT"):
                query_count += 1
                if (
                    "FROM SAVED_SIMULATIONS" in upper
                    or "FROM LEARNING_HISTORY_ENTRIES" in upper
                    or "FROM SHARED_SIMULATIONS" in upper
                ):
                    data_queries += 1

        event.listen(accounts_router.SessionLocal.kw["bind"], "before_cursor_execute", _count_sql)
        try:
            batch = viewer.post(
                "/api/library/saved/illustrations",
                json={"savedIds": [dp3_id, dp2_id, shared_saved_id, pub_id, corrupt_id]},
            )
        finally:
            event.remove(accounts_router.SessionLocal.kw["bind"], "before_cursor_execute", _count_sql)

        assert batch.status_code == 200
        assert data_queries <= 3  # Bounded IN queries on SavedSimulation, LearningHistoryEntry, SharedSimulation
        assert query_count <= 7  # 3 auth (session/user/meta) + optional table check + <= 3 batch data SELECTs
        by_saved = {x["savedId"]: x for x in batch.json()["items"]}
        assert by_saved[dp3_id]["illustrationStatus"] == "ready"
        assert by_saved[dp3_id]["scene3d"]["objects"][0]["xyz"][2] == "4"
        assert by_saved[dp2_id]["illustrationStatus"] == "ready"
        assert by_saved[dp2_id]["scene3d"]["objects"][0]["xyz"][2] == "5"
        assert by_saved[shared_saved_id]["illustrationStatus"] == "ready"
        assert by_saved[shared_saved_id]["scene3d"]["objects"][0]["xyz"][2] == "6"  # NOT 9!
        assert by_saved[pub_id]["illustrationStatus"] == "public_sample_static_svg"
        assert by_saved[pub_id]["scene3d"] is None
        assert by_saved[corrupt_id]["illustrationStatus"] == "missing_scene"
        assert by_saved[corrupt_id]["scene3d"] is None

        # Verify DP-2 deleted item was NOT revived in LearningHistoryEntry visible list
        hist_keys_final = [h["id"] for h in viewer.get("/api/history").json()["items"]]
        assert "h-dp2-hidden" not in hist_keys_final
        with accounts_router.SessionLocal() as db:
            hidden_row = db.execute(
                select(LearningHistoryEntry).where(LearningHistoryEntry.history_key == "h-dp2-hidden")
            ).scalar_one()
            assert hidden_row.history_hidden_at is not None

        # Revision update on DP-2/personal history updates illustrationRevision & batch scene3d cleanly
        old_rev = listed[dp2_id]["illustrationRevision"]
        assert viewer.post(
            "/api/history",
            json={**_history_payload("h-dp2-hidden", "Bài ẩn DP-2", apex_z="11"), "hidden": True},
        ).status_code == 200
        new_rev = next(x for x in viewer.get("/api/library/saved").json()["items"] if x["id"] == dp2_id)["illustrationRevision"]
        assert new_rev != old_rev
        batch2 = viewer.post("/api/library/saved/illustrations", json={"savedIds": [dp2_id]})
        assert batch2.status_code == 200
        assert batch2.json()["items"][0]["scene3d"]["objects"][0]["xyz"][2] == "11"

        # Revoking share link immediately stops returning shared scene3d and scrubs metadata
        rev_res = owner.post(f"/api/shares/{share_id}/revoke")
        if rev_res.status_code == 404:
            # In single-flow Sharing, revoke via DB/service state to emulate admin/owner revocation
            from app.persistence.sharing_models import SharedSimulation
            from app.persistence.db import _now
            with accounts_router.SessionLocal() as db:
                sh_obj = db.execute(select(SharedSimulation).where(SharedSimulation.share_id == share_id)).scalar_one()
                sh_obj.access_state = "revoked"
                sh_obj.revoked_at = _now()
                db.commit()
        batch_after_revoke = viewer.post("/api/library/saved/illustrations", json={"savedIds": [shared_saved_id]})
        assert batch_after_revoke.status_code == 200
        rev_item = batch_after_revoke.json()["items"][0]
        assert rev_item["availability"] == "revoked"
        assert rev_item["canOpen"] is False
        assert rev_item["illustrationRevision"] is None
        assert rev_item["illustrationStatus"] == "unavailable"
        assert rev_item["scene3d"] is None

        # Concurrent batch reads succeed identically without SQL/session race
        def _worker(_):
            c = new_client(api)
            assert login(c, email="viewer2@axo.edu.vn", password=TEST_PASSWORD).status_code == 200
            return c.post("/api/library/saved/illustrations", json={"savedIds": [dp3_id, dp2_id]}).status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(_worker, range(4)))
        assert statuses == [200, 200, 200, 200]
