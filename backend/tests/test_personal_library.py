# -*- coding: utf-8 -*-
"""Tests for Personal Library (`saved_simulations`, `/api/library/*`, LRU retention, and DP-1..DP-5 semantics)."""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from sqlalchemy import select, text

from app.accounts import router as accounts_router
from app.persistence.classroom_models import LearningHistoryEntry, User, UserAccountMeta
from app.sharing.snapshot import SHARE_SNAPSHOT_SCHEMA_VERSION
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


@pytest.fixture(autouse=True)
def _clear_rate_buckets():
    accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()


def _sample_scene(label: str = "S.ABC") -> dict:
    return {
        "objects": [
            {"id": "pt_S", "type": "point3", "label": "S", "coords": [0, 0, 3]},
            {"id": "pt_A", "type": "point3", "label": "A", "coords": [-1, -1, 0]},
            {"id": "pt_B", "type": "point3", "label": "B", "coords": [1, -1, 0]},
            {"id": "pt_C", "type": "point3", "label": "C", "coords": [0, 1, 0]},
            {
                "id": "sol_SABC",
                "type": "solid",
                "label": label,
                "vertex_ids": ["pt_S", "pt_A", "pt_B", "pt_C"],
                "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 2, 3]],
            },
        ],
        "events": [
            {"step": 0, "reveal": ["pt_A", "pt_B", "pt_C"], "explain": "Dựng đáy"},
            {"step": 1, "reveal": ["pt_S", "sol_SABC"], "explain": "Dựng hình chóp"},
        ],
        "free_objects": [],
    }


def _history_payload(history_key: str, title: str, sample_id: str | None = None) -> dict:
    scene = _sample_scene()
    return {
        "id": history_key,
        "sampleId": sample_id,
        "title": title,
        "simulationId": "generic.semantic_program",
        "domain": "geometry",
        "envelope": {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "title": title,
            "scene3d": scene,
            "config": {"spec_version": "1.0", "title": title, "frames": [], "view_steps": []},
        },
        "originalInput": f"Đề bài kiểm thử {title}",
        "lastCursor": 1,
        "stepCount": 2,
        "visualMode": "3d",
    }


def _share_payload(title: str = "Bài chia sẻ bí mật của giáo viên") -> dict:
    return {
        "sourceKey": "personal:share-src-1",
        "snapshot": {
            "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
            "title": title,
            "problemStatement": "Đề bài riêng tư chỉ xem qua link chia sẻ hợp lệ.",
            "simulationId": "generic.semantic_program",
            "domain": "geometry",
            "scene3d": _sample_scene(),
        },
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


class TestPersonalLibraryCatalogAndAuth:
    def test_backend_public_catalog_matches_frontend_sample_meta_11_public_entries(self):
        from app.library.catalog import PUBLIC_SAMPLE_CATALOG, resolve_public_sample

        meta_path = (
            Path(__file__).resolve().parents[2]
            / "frontend"
            / "src"
            / "data"
            / "sample-catalog-meta.ts"
        )
        raw = meta_path.read_text(encoding="utf-8")
        marker = "export const ALL_SAMPLE_META: readonly SampleCatalogMeta[] = Object.freeze("
        start = raw.index(marker) + len(marker)
        end = raw.index("\n]);", start) + 2
        entries = json.loads(raw[start:end])
        frontend_public = [e for e in entries if e.get("visibility") == "public"]
        assert len(frontend_public) == 11
        assert len(PUBLIC_SAMPLE_CATALOG) == 11

        by_slug = {item.slug: item for item in PUBLIC_SAMPLE_CATALOG}
        for fe in frontend_public:
            item = by_slug[fe["slug"]]
            assert item.id == fe["id"]
            assert item.history_id == fe["historyId"]
            assert item.solid_family == fe["solidFamily"]
            assert item.step_count == fe["stepCount"]
            assert resolve_public_sample(fe["id"]) == item
            assert resolve_public_sample(fe["slug"]) == item

        # Internal fixture must NOT be accepted
        assert resolve_public_sample("thiet-dien-chop") is None
        assert resolve_public_sample("pyramid-cross-section") is None

    def test_guest_requires_authentication_and_no_cache_headers(self, api):
        assert api.get("/api/library/saved").status_code == 401
        assert api.get("/api/library/saved/status?sourceKind=public_sample&sourceRef=pyramid-three-point-section").status_code == 401
        assert api.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 401
        assert api.get("/api/library/saved/1/open").status_code == 401
        assert api.delete("/api/library/saved/1").status_code == 401
        assert api.delete("/api/library/saved/by-source?sourceKind=public_sample&sourceRef=pyramid-three-point-section").status_code == 401


class TestPersonalLibraryCrudAndAuthorization:
    def test_save_all_three_sources_idempotent_concurrent_and_open(self, api):
        teacher = api
        student = new_client(api)
        assert register(teacher, email="gv@algosim.edu.vn", name="Giáo viên").status_code == 200
        assert register(student, email="hs@algosim.edu.vn", name="Học sinh").status_code == 200
        _verify_user("gv@algosim.edu.vn", role="teacher")
        _verify_user("hs@algosim.edu.vn", role="student")

        # 1. Teacher creates a share link
        share_res = teacher.post("/api/shares", json=_share_payload())
        assert share_res.status_code == 201
        share_id = share_res.json()["shareId"]

        # 2. Student creates a personal problem
        hist_key = "generic.semantic_program::personal-1"
        assert student.post("/api/history", json=_history_payload(hist_key, "Bài cá nhân 1")).status_code == 200

        # 3a. Save public sample (accepts Vietnamese ID and normalizes to canonical slug)
        r_pub = student.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "chop-thiet-dien-ba-diem"},
        )
        assert r_pub.status_code == 201
        assert r_pub.headers.get("cache-control", "").startswith("no-store")
        pub_item = r_pub.json()["item"]
        assert pub_item["sourceKind"] == "public_sample"
        assert pub_item["sourceRef"] == "pyramid-three-point-section"
        assert pub_item["availability"] == "available"
        assert pub_item["canOpen"] is True

        # Duplicate save is idempotent (200)
        r_pub_dup = student.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"},
        )
        assert r_pub_dup.status_code == 200
        assert r_pub_dup.json()["alreadySaved"] is True
        assert r_pub_dup.json()["item"]["id"] == pub_item["id"]

        # 3b. Save personal problem
        r_per = student.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": hist_key},
        )
        assert r_per.status_code == 201
        per_saved_id = r_per.json()["item"]["id"]

        # 3c. Concurrent saves on shared_link produce 1 row without 500
        def _do_save():
            c = new_client(api)
            assert login(c, email="hs@algosim.edu.vn", password=TEST_PASSWORD).status_code == 200
            return c.post(
                "/api/library/saved",
                json={"sourceKind": "shared_link", "sourceRef": share_id},
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            concurrent_responses = list(pool.map(lambda _: _do_save(), range(4)))
        statuses = [r.status_code for r in concurrent_responses]
        assert all(code in (200, 201) for code in statuses)
        assert statuses.count(201) == 1

        # List shows 3 items, search filters properly
        listed = student.get("/api/library/saved").json()
        assert listed["total"] == 3
        assert len(listed["items"]) == 3
        assert listed["maxItems"] == 100

        q_res = student.get("/api/library/saved", params={"q": "cá nhân"}).json()
        assert q_res["total"] == 1
        assert q_res["items"][0]["sourceKind"] == "personal_history"

        # Status check works
        st_res = student.get(
            "/api/library/saved/status",
            params={"sourceKind": "shared_link", "sourceRef": share_id},
        ).json()
        assert st_res["saved"] is True
        assert st_res["availability"] == "available"

        # Open personal problem returns envelope cleanly
        open_per = student.get(f"/api/library/saved/{per_saved_id}/open")
        assert open_per.status_code == 200
        assert open_per.json()["sourceKind"] == "personal_history"
        assert open_per.json()["item"]["id"] == hist_key
        assert open_per.json()["item"]["envelope"]["title"] == "Bài cá nhân 1"

        # Open shared item returns readOnly=True & shareId without owner PII
        shared_row = next(x for x in listed["items"] if x["sourceKind"] == "shared_link")
        open_shared = student.get(f"/api/library/saved/{shared_row['id']}/open")
        assert open_shared.status_code == 200
        assert open_shared.json()["readOnly"] is True
        assert open_shared.json()["shareId"] == share_id
        assert "ownerUserId" not in json.dumps(open_shared.json())

        # Unsave by source works
        del_src = student.delete(
            "/api/library/saved/by-source",
            params={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"},
        )
        assert del_src.status_code == 200
        assert student.get("/api/library/saved").json()["total"] == 2

    def test_idor_spoofing_and_validation_guards(self, api):
        alice = api
        bob = new_client(api)
        assert register(alice, email="alice@algosim.edu.vn", name="Alice").status_code == 200
        assert register(bob, email="bob@algosim.edu.vn", name="Bob").status_code == 200
        alice_id = _verify_user("alice@algosim.edu.vn")
        _verify_user("bob@algosim.edu.vn")

        alice_key = "generic.semantic_program::alice-secret"
        assert alice.post("/api/history", json=_history_payload(alice_key, "Bài riêng tư Alice")).status_code == 200
        alice_saved = alice.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": alice_key},
        )
        assert alice_saved.status_code == 201
        alice_saved_id = alice_saved.json()["item"]["id"]

        # Bob cannot view, open, or delete Alice's saved item
        assert bob.get("/api/library/saved").json()["total"] == 0
        assert bob.get(f"/api/library/saved/{alice_saved_id}/open").status_code == 404
        assert bob.delete(f"/api/library/saved/{alice_saved_id}").status_code == 404

        # Bob cannot save Alice's private history key
        r_idor = bob.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": alice_key},
        )
        assert r_idor.status_code == 404

        # Owner spoofing rejected with 403
        for spoof_key in ("userId", "user_id", "ownerId", "owner_id", "ownerUserId", "owner_user_id"):
            r_spoof = bob.post(
                "/api/library/saved",
                json={
                    "sourceKind": "public_sample",
                    "sourceRef": "pyramid-three-point-section",
                    spoof_key: alice_id,
                },
            )
            assert r_spoof.status_code == 403
            assert r_spoof.json()["errorCode"] == "OWNER_SPOOFING_REJECTED"

        # Invalid sourceKind & unknown sample slug
        assert bob.post("/api/library/saved", json={"sourceKind": "bad_kind", "sourceRef": "x"}).status_code == 400
        assert bob.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "thiet-dien-chop"}).status_code == 404

    def test_configurable_limit_cap_without_auto_eviction(self, api, monkeypatch):
        monkeypatch.setenv("PERSONAL_LIBRARY_MAX_ITEMS", "3")
        assert register(api, email="cap@algosim.edu.vn", name="Cap User").status_code == 200
        _verify_user("cap@algosim.edu.vn")

        slugs = [
            "pyramid-three-point-section",
            "cube-hexagonal-plane-section",
            "point-to-inclined-plane-distance",
            "dihedral-angle-between-planes",
        ]
        for s in slugs[:3]:
            res = api.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": s})
            assert res.status_code == 201

        # 4th distinct item rejected cleanly with 409, no eviction of earlier items
        r4 = api.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": slugs[3]})
        assert r4.status_code == 409
        assert r4.json()["errorCode"] == "LIBRARY_LIMIT_REACHED"
        listed = api.get("/api/library/saved").json()
        assert listed["total"] == 3
        assert {item["sourceRef"] for item in listed["items"]} == set(slugs[:3])

        # Re-saving existing item when at limit stays idempotent (200)
        r_dup = api.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": slugs[0]})
        assert r_dup.status_code == 200


class TestPersonalLibraryLifecycleAndLruRetention:
    def test_lru_retention_protects_saved_personal_history_beyond_30_and_reclaims_on_unsave(self, api):
        assert register(api, email="lru@algosim.edu.vn", name="LRU Student").status_code == 200
        uid = _verify_user("lru@algosim.edu.vn")

        # Create problem A and B
        key_a = "generic.semantic_program::problem-A"
        key_b = "generic.semantic_program::problem-B"
        assert api.post("/api/history", json=_history_payload(key_a, "Bài A Quan Trọng Đã Lưu")).status_code == 200
        assert api.post("/api/history", json=_history_payload(key_b, "Bài B Chưa Lưu")).status_code == 200

        # Save A into Personal Library (do NOT save B)
        save_a = api.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": key_a})
        assert save_a.status_code == 201
        saved_a_id = save_a.json()["item"]["id"]

        # Create 35 newer problems to exceed _MAX_HISTORY_PER_USER = 30
        for idx in range(1, 36):
            r = api.post(
                "/api/history",
                json=_history_payload(f"generic.semantic_program::filler-{idx}", f"Bài mới {idx}"),
            )
            assert r.status_code == 200

        # Rolling History UI & API stay strictly capped at 30 items (neither A nor B in 30 recent items)
        hist_items = api.get("/api/history").json()["items"]
        assert len(hist_items) == 30
        hist_ids = {item["id"] for item in hist_items}
        assert key_a not in hist_ids
        assert key_b not in hist_ids

        # Saved item A is STILL available and openable from Personal Library
        saved_list = api.get("/api/library/saved").json()["items"]
        assert len(saved_list) == 1
        assert saved_list[0]["availability"] == "available"
        opened = api.get(f"/api/library/saved/{saved_a_id}/open")
        assert opened.status_code == 200
        assert opened.json()["item"]["id"] == key_a
        assert opened.json()["item"]["envelope"]["title"] == "Bài A Quan Trọng Đã Lưu"

        # Unsave A -> LRU prune immediately reclaims unreferenced overflow row A from DB, leaving strictly 30 rows
        assert api.delete(f"/api/library/saved/{saved_a_id}").status_code == 200
        with accounts_router.SessionLocal() as db:
            db_count = len(
                db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid)).scalars().all()
            )
            assert db_count == 30

        # Saving & unsaving a problem STILL inside top 30 does NOT delete it from history
        recent_key = "generic.semantic_program::filler-35"
        save_recent = api.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": recent_key})
        assert save_recent.status_code == 201
        assert api.delete(f"/api/library/saved/{save_recent.json()['item']['id']}").status_code == 200
        hist_after = [x["id"] for x in api.get("/api/history").json()["items"]]
        assert recent_key in hist_after

    def test_dp1_revoked_share_scrubs_private_metadata_and_blocks_open(self, api):
        teacher = api
        student = new_client(api)
        assert register(teacher, email="gv-rev@algosim.edu.vn", name="GV").status_code == 200
        assert register(student, email="hs-rev@algosim.edu.vn", name="HS").status_code == 200
        _verify_user("gv-rev@algosim.edu.vn", role="teacher")
        _verify_user("hs-rev@algosim.edu.vn", role="student")

        secret_title = "Đề thi mật chuyên toán 2026"
        sh = teacher.post("/api/shares", json=_share_payload(secret_title)).json()
        share_id = sh["shareId"]

        saved = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id})
        assert saved.status_code == 201
        saved_id = saved.json()["item"]["id"]

        # Teacher revokes share link
        assert teacher.delete(f"/api/shares/{share_id}").status_code == 200

        # Student lists Personal Library -> unavailable tombstone with ZERO private leak
        listed = student.get("/api/library/saved").json()
        assert listed["total"] == 1
        row = listed["items"][0]
        assert row["availability"] == "revoked"
        assert row["title"] == "Mô phỏng không còn khả dụng"
        assert row["solidFamily"] is None
        assert row["stepCount"] == 0
        assert row["sourceRef"] is None
        assert row["canOpen"] is False
        assert secret_title not in json.dumps(listed, ensure_ascii=False)
        assert share_id not in json.dumps(listed, ensure_ascii=False)

        # Search query cannot act as an oracle on revoked private title
        assert student.get("/api/library/saved", params={"q": "chuyên toán"}).json()["total"] == 0

        # Saving revoked link directly or opening saved revoked item returns 410 SHARE_REVOKED
        assert student.get(f"/api/library/saved/{saved_id}/open").status_code == 410
        assert student.get(f"/api/library/saved/{saved_id}/open").json()["errorCode"] == "SHARE_REVOKED"
        assert (
            student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id}).status_code
            == 410
        )

        # Student can unsave tombstoned item cleanly
        assert student.delete(f"/api/library/saved/{saved_id}").status_code == 200
        assert student.get("/api/library/saved").json()["total"] == 0

    def test_dp2_history_delete_preserves_saved_library_and_active_shares_while_reclaiming_unreferenced(self, api):
        owner = api
        student = new_client(api)
        admin = new_client(api)
        outsider = new_client(api)
        assert register(owner, email="owner-del@algosim.edu.vn", name="Owner").status_code == 200
        assert register(student, email="stu-del@algosim.edu.vn", name="Student").status_code == 200
        assert register(admin, email="adm-del@algosim.edu.vn", name="Admin").status_code == 200
        assert register(outsider, email="out-del@algosim.edu.vn", name="Outsider").status_code == 200
        owner_id = _verify_user("owner-del@algosim.edu.vn", role="teacher")
        student_id = _verify_user("stu-del@algosim.edu.vn", role="student")
        _verify_user("adm-del@algosim.edu.vn", role="admin")
        _verify_user("out-del@algosim.edu.vn", role="student")

        hist_key = "owner-del-saved-shared"
        unsaved_key = "owner-del-unsaved"
        pub_hist_key = "h3f-sample-open"
        assert owner.post("/api/history", json=_history_payload(hist_key, "Bài đã lưu & chia sẻ")).status_code == 200
        assert owner.post("/api/history", json=_history_payload(unsaved_key, "Bài chưa lưu")).status_code == 200
        pub_hist = _history_payload(pub_hist_key, "Mẫu hình chóp", sample_id="chop-thiet-dien-ba-diem")
        pub_hist["originalInput"] = None
        assert owner.post("/api/history", json=pub_hist).status_code == 200

        sv_personal = owner.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": hist_key})
        assert sv_personal.status_code == 201
        sv_personal_id = sv_personal.json()["item"]["id"]
        assert owner.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 201

        sh = owner.post(
            "/api/shares",
            json={
                "sourceKey": f"personal:{hist_key}",
                "sourceHistoryKey": hist_key,
                "snapshot": _share_payload("Chia sẻ từ bài cá nhân")["snapshot"],
            },
        )
        assert sh.status_code == 201
        share_id = sh.json()["shareId"]
        sv_stu = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id})
        assert sv_stu.status_code == 201
        sv_stu_id = sv_stu.json()["item"]["id"]

        # Outsider cannot delete owner's history item
        assert outsider.delete(f"/api/history/{hist_key}").status_code == 404

        # Deleting saved & shared personal history hides it from history ONLY:
        # Personal Library & active share link MUST survive cleanly.
        assert owner.delete(f"/api/history/{hist_key}").status_code == 200
        assert hist_key not in [x["id"] for x in owner.get("/api/history").json()["items"]]
        assert owner.patch(f"/api/history/{hist_key}", json={"lastCursor": 0}).status_code == 404

        owner_saved = owner.get("/api/library/saved").json()
        assert owner_saved["total"] == 2
        personal_card = next(x for x in owner_saved["items"] if x["sourceKind"] == "personal_history")
        assert personal_card["availability"] == "available"
        assert personal_card["canOpen"] is True
        opened_saved = owner.get(f"/api/library/saved/{sv_personal_id}/open")
        assert opened_saved.status_code == 200
        assert opened_saved.json()["item"]["id"] == hist_key

        assert student.get(f"/api/shares/{share_id}").status_code == 200
        stu_saved_before_revoke = student.get("/api/library/saved").json()["items"][0]
        assert stu_saved_before_revoke["availability"] == "available"
        assert student.get(f"/api/library/saved/{sv_stu_id}/open").status_code == 200

        # Deleting public sample history removes from history WITHOUT touching saved public sample
        assert owner.delete(f"/api/history/{pub_hist_key}").status_code == 200
        assert pub_hist_key not in [x["id"] for x in owner.get("/api/history").json()["items"]]
        assert any(
            x["sourceKind"] == "public_sample" and x["availability"] == "available"
            for x in owner.get("/api/library/saved").json()["items"]
        )

        # Deleting unsaved personal history hard-deletes DB row immediately (0 orphans)
        assert owner.delete(f"/api/history/{unsaved_key}").status_code == 200
        with accounts_router.SessionLocal() as db:
            rem_unsaved = db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == owner_id,
                    LearningHistoryEntry.history_key == unsaved_key,
                )
            ).scalars().all()
            assert rem_unsaved == []

        # Re-opening saved personal item via POST /api/history restores visibility cleanly without duplicating rows
        assert owner.post("/api/history", json=_history_payload(hist_key, "Bài đã lưu & chia sẻ")).status_code == 200
        assert hist_key in [x["id"] for x in owner.get("/api/history").json()["items"]]

        # Delete from history again, then Unsave from Library -> reclaims hidden LearningHistoryEntry row completely
        assert owner.delete(f"/api/history/{hist_key}").status_code == 200
        assert owner.delete(f"/api/library/saved/{sv_personal_id}").status_code == 200
        with accounts_router.SessionLocal() as db:
            rem_hist = db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == owner_id,
                    LearningHistoryEntry.history_key == hist_key,
                )
            ).scalars().all()
            assert rem_hist == []

        # Clear all history preserves saved library items and active shares
        k_keep = "owner-keep-saved-clear"
        assert owner.post("/api/history", json=_history_payload(k_keep, "Bài giữ khi clear all")).status_code == 200
        assert owner.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": k_keep}).status_code == 201
        assert owner.delete("/api/history").status_code == 200
        assert owner.get("/api/history").json()["items"] == []
        assert owner.get("/api/library/saved").json()["total"] == 2
        assert student.get(f"/api/shares/{share_id}").status_code == 200

        # Explicit share revocation STILL revokes and scrubs student's saved tombstone
        assert owner.delete(f"/api/shares/{share_id}").status_code == 200
        assert student.get(f"/api/shares/{share_id}").status_code == 410
        assert student.get("/api/library/saved").json()["items"][0]["availability"] == "revoked"

        # Account deletion via Admin STILL removes all remaining user records cleanly -> zero orphans
        assert admin.delete(f"/api/admin/users/{owner_id}").status_code == 200
        assert admin.delete(f"/api/admin/users/{student_id}").status_code == 200
        with accounts_router.SessionLocal() as db:
            rem = db.execute(text("SELECT COUNT(*) FROM saved_simulations")).scalar_one()
            assert rem == 0
            rem_hist_all = db.execute(
                select(LearningHistoryEntry).where(LearningHistoryEntry.user_id.in_([owner_id, student_id]))
            ).scalars().all()
            assert rem_hist_all == []

    def test_unmigrated_database_degrades_gracefully_with_503_and_never_breaks_history(self, api):
        assert register(api, email="unmigrated@algosim.edu.vn", name="Unmigrated").status_code == 200
        _verify_user("unmigrated@algosim.edu.vn")

        with accounts_router.SessionLocal() as db:
            db.execute(text("DROP TABLE IF EXISTS saved_simulations"))
            db.commit()

        res = api.get("/api/library/saved")
        assert res.status_code == 503
        assert res.json()["errorCode"] == "LIBRARY_UNAVAILABLE"

        # Existing history workflow stays intact even before migration
        h = api.post("/api/history", json=_history_payload("generic.semantic_program::still-works", "Still works"))
        assert h.status_code == 200
        assert api.delete("/api/history/generic.semantic_program::still-works").status_code == 200

    def test_ae6_infer_solid_family_distinguishes_cube_prism_pyramid_and_curved_solids(self, api):
        from app.library.service import _infer_solid_family

        # 8-vertex equal-edge orthogonal solid (even with PRISM_LIKE shape_class or generic title) -> cube
        cube_scene = {
            "objects": [
                {"id": "A", "type": "point", "label": "A", "xyz": ["0", "0", "0"]},
                {"id": "B", "type": "point", "label": "B", "xyz": ["2", "0", "0"]},
                {"id": "C", "type": "point", "label": "C", "xyz": ["2", "2", "0"]},
                {"id": "D", "type": "point", "label": "D", "xyz": ["0", "2", "0"]},
                {"id": "A1", "type": "point", "label": "A'", "xyz": ["0", "0", "2"]},
                {"id": "B1", "type": "point", "label": "B'", "xyz": ["2", "0", "2"]},
                {"id": "C1", "type": "point", "label": "C'", "xyz": ["2", "2", "2"]},
                {"id": "D1", "type": "point", "label": "D'", "xyz": ["0", "2", "2"]},
                {"id": "solid_1", "type": "solid", "shape_class": "PRISM_LIKE", "label": "ABCD.A'B'C'D'", "vertex_ids": ["A", "B", "C", "D", "A1", "B1", "C1", "D1"], "faces": [[0, 1, 2, 3]]},
            ],
            "events": [{"step": 0, "reveal": ["A", "solid_1"], "explain": "Dựng lập phương"}],
            "free_objects": [],
        }
        assert _infer_solid_family(cube_scene, "Khối đa diện đều") == "cube"

        # 8-vertex rectangular prism -> prism (never pyramid or cube)
        rect_prism_scene = {
            "objects": [
                {"id": "A", "type": "point3", "xyz": ["0", "0", "0"]},
                {"id": "B", "type": "point3", "xyz": ["3", "0", "0"]},
                {"id": "C", "type": "point3", "xyz": ["3", "2", "0"]},
                {"id": "D", "type": "point3", "xyz": ["0", "2", "0"]},
                {"id": "A1", "type": "point3", "xyz": ["0", "0", "4"]},
                {"id": "B1", "type": "point3", "xyz": ["3", "0", "4"]},
                {"id": "C1", "type": "point3", "xyz": ["3", "2", "4"]},
                {"id": "D1", "type": "point3", "xyz": ["0", "2", "4"]},
                {"id": "solid_1", "type": "solid", "vertex_ids": ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]},
            ]
        }
        assert _infer_solid_family(rect_prism_scene, "Hình hộp chữ nhật") == "prism"

        # 6-vertex triangular prism ABC.A'B'C' -> prism (NEVER pyramid!)
        tri_prism_scene = {
            "objects": [
                {"id": "solid_1", "type": "solid", "label": "ABC.A'B'C'", "vertex_ids": ["A", "B", "C", "A1", "B1", "C1"]},
            ]
        }
        assert _infer_solid_family(tri_prism_scene, "Bài toán hình học") == "prism"
        assert _infer_solid_family({"objects": [{"id": "s1", "type": "solid", "vertex_ids": ["S", "A", "B", "C"]}]}, "") == "pyramid"
        assert _infer_solid_family({"objects": [{"id": "c1", "type": "curved_solid", "curved_kind": "cone"}]}, "") == "cone"
        assert _infer_solid_family({"objects": [{"id": "c2", "type": "curved_solid", "curved_kind": "cylinder"}]}, "") == "cylinder"
        assert _infer_solid_family({"objects": [{"id": "b1", "type": "ball"}]}, "") == "sphere"

        # Shared link snapshot fallback resolves cube even when saved.solid_family was previously misclassified as pyramid
        owner = api
        student = new_client(api)
        assert register(owner, email="ae6-owner@algosim.edu.vn", name="AE6 Owner").status_code == 200
        assert register(student, email="ae6-stu@algosim.edu.vn", name="AE6 Student").status_code == 200
        _verify_user("ae6-owner@algosim.edu.vn", role="teacher")
        _verify_user("ae6-stu@algosim.edu.vn", role="student")

        cube_hist = _history_payload("hist-ae6-cube", "Bài toán hình lập phương")
        cube_hist["envelope"]["scene3d"] = cube_scene
        assert owner.post("/api/history", json=cube_hist).status_code == 200
        sv_own = owner.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "hist-ae6-cube"})
        assert sv_own.status_code == 201
        assert sv_own.json()["item"]["solidFamily"] == "cube"

        sh_snap = _share_payload("Chia sẻ lập phương")["snapshot"]
        sh_snap["scene3d"] = cube_scene
        sh = owner.post("/api/shares", json={"sourceKey": "personal:hist-ae6-cube", "sourceHistoryKey": "hist-ae6-cube", "snapshot": sh_snap})
        assert sh.status_code == 201
        sv_stu = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": sh.json()["shareId"]})
        assert sv_stu.status_code == 201
        assert sv_stu.json()["item"]["solidFamily"] == "cube"


class TestPersonalLibraryStepCountFamilyAndDeleteIndependence:
    def test_ag5_step_count_reconciled_across_all_5_sources(self, api):
        teacher = api
        student = new_client(api)
        assert register(teacher, email="ag5-gv@algosim.edu.vn", name="GV AG5").status_code == 200
        assert register(student, email="ag5-hs@algosim.edu.vn", name="HS AG5").status_code == 200
        _verify_user("ag5-gv@algosim.edu.vn", role="teacher")
        _verify_user("ag5-hs@algosim.edu.vn", role="student")

        # (a) Public sample catalog step counts match pedagogical Workspace step counts (12 / 11)
        r_pub_cube = student.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "cube-hexagonal-plane-section"},
        )
        assert r_pub_cube.status_code == 201
        assert r_pub_cube.json()["item"]["stepCount"] == 12

        r_pub_prism = student.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "triangular-prism-plane-section"},
        )
        assert r_pub_prism.status_code == 201
        assert r_pub_prism.json()["item"]["stepCount"] == 11

        # (b1) Personal history with explicit custom stepCount=8 in POST /api/library/saved backfills step_count=0
        hist_custom_key = "generic.semantic_program::ag5-custom-8"
        hist_custom_payload = _history_payload(hist_custom_key, "Bài tùy chỉnh 8 bước")
        hist_custom_payload["stepCount"] = 0
        assert teacher.post("/api/history", json=hist_custom_payload).status_code == 200
        r_per_custom = teacher.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": hist_custom_key, "stepCount": 8},
        )
        assert r_per_custom.status_code == 201
        assert r_per_custom.json()["item"]["stepCount"] == 8

        # (b2) Personal history with hist.step_count=0 and typed formation/events (6 raw events, 3 GEOMETRY_CONSTRUCTION steps)
        typed_scene = {
            "objects": [
                {"id": "pt_A", "type": "point3", "label": "A", "coords": [0, 0, 0]},
                {"id": "pt_B", "type": "point3", "label": "B", "coords": [2, 0, 0]},
                {"id": "pt_C", "type": "point3", "label": "C", "coords": [0, 2, 0]},
                {"id": "pt_S", "type": "point3", "label": "S", "coords": [0, 0, 3]},
                {"id": "edge_SA", "type": "segment", "depends": ["pt_S", "pt_A"]},
                {"id": "qty_vol", "type": "quantity", "render": "readout"},
            ],
            "events": [
                {"step_index": 0, "semantic_kind": "INIT", "reveal": ["pt_A", "pt_B", "pt_C"]},
                {"step_index": 1, "semantic_kind": "GEOMETRY_CONSTRUCTION", "reveal": ["pt_S"]},
                {"step_index": 2, "semantic_kind": "MEASURE", "reveal": ["qty_vol"]},
                {"step_index": 3, "semantic_kind": "GEOMETRY_CONSTRUCTION", "reveal": ["edge_SA"]},
                {"step_index": 4, "semantic_kind": "REASONING", "reveal": []},
                {"step_index": 5, "semantic_kind": "FINAL_RESULT", "reveal": []},
            ],
            "formation": {
                "steps": [
                    {"semantic_kind": "INIT", "visible_ids": ["pt_A", "pt_B", "pt_C"]},
                    {"semantic_kind": "GEOMETRY_CONSTRUCTION", "visible_ids": ["pt_A", "pt_B", "pt_C", "pt_S"]},
                    {"semantic_kind": "MEASURE", "visible_ids": ["pt_A", "pt_B", "pt_C", "pt_S", "qty_vol"]},
                    {"semantic_kind": "GEOMETRY_CONSTRUCTION", "visible_ids": ["pt_A", "pt_B", "pt_C", "pt_S", "qty_vol", "edge_SA"]},
                    {"semantic_kind": "REASONING", "visible_ids": ["pt_A", "pt_B", "pt_C", "pt_S", "qty_vol", "edge_SA"]},
                    {"semantic_kind": "FINAL_RESULT", "visible_ids": ["pt_A", "pt_B", "pt_C", "pt_S", "qty_vol", "edge_SA"]},
                ]
            },
            "free_objects": [],
        }
        hist_typed_key = "generic.semantic_program::ag5-typed-3"
        hist_typed_payload = _history_payload(hist_typed_key, "Bài 3 bước dựng từ 6 events")
        hist_typed_payload["stepCount"] = 0
        hist_typed_payload["envelope"]["scene3d"] = typed_scene
        assert teacher.post("/api/history", json=hist_typed_payload).status_code == 200
        r_per_typed = teacher.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": hist_typed_key},
        )
        assert r_per_typed.status_code == 201
        assert r_per_typed.json()["item"]["stepCount"] == 3

        # (c) Shared link preserves snapshot.stepCount=11 even when raw scene events differ
        share_snap = _share_payload("Lăng trụ chia sẻ 11 bước")["snapshot"]
        share_snap["stepCount"] = 11
        sh_res = teacher.post(
            "/api/shares",
            json={"sourceKey": "personal:ag5-share-11", "snapshot": share_snap},
        )
        assert sh_res.status_code == 201
        share_id_11 = sh_res.json()["shareId"]
        r_shared_11 = student.post(
            "/api/library/saved",
            json={"sourceKind": "shared_link", "sourceRef": share_id_11},
        )
        assert r_shared_11.status_code == 201
        assert r_shared_11.json()["item"]["stepCount"] == 11

        # (d) Legacy/no-stepCount typed share snapshot also resolves pedagogical count (3, not 6)
        legacy_snap = _share_payload("Share typed không có stepCount")["snapshot"]
        legacy_snap["scene3d"] = typed_scene
        sh_legacy = teacher.post(
            "/api/shares",
            json={"sourceKey": "personal:ag5-share-typed", "snapshot": legacy_snap},
        )
        assert sh_legacy.status_code == 201
        r_shared_typed = student.post(
            "/api/library/saved",
            json={"sourceKind": "shared_link", "sourceRef": sh_legacy.json()["shareId"]},
        )
        assert r_shared_typed.status_code == 201
        assert r_shared_typed.json()["item"]["stepCount"] == 3

        # (e) Re-listing after reload & opening preserve exact reconciled counts
        listed_student = student.get("/api/library/saved").json()["items"]
        by_ref = {x["sourceRef"]: x for x in listed_student}
        assert by_ref["cube-hexagonal-plane-section"]["stepCount"] == 12
        assert by_ref["triangular-prism-plane-section"]["stepCount"] == 11
        assert by_ref[share_id_11]["stepCount"] == 11
        assert by_ref[sh_legacy.json()["shareId"]]["stepCount"] == 3

        listed_teacher = teacher.get("/api/library/saved").json()["items"]
        teacher_by_ref = {x["sourceRef"]: x for x in listed_teacher}
        assert teacher_by_ref[hist_custom_key]["stepCount"] == 8
        assert teacher_by_ref[hist_typed_key]["stepCount"] == 3

        open_res = teacher.get(f"/api/library/saved/{teacher_by_ref[hist_custom_key]['id']}/open")
        assert open_res.status_code == 200
        assert open_res.json()["item"]["stepCount"] == 8

    def test_ag5_infer_solid_family_geometry_takes_precedence_over_misleading_title(self, api):
        from app.library.service import _infer_solid_family

        # Unit cube vertices + misleading prism title -> must classify as cube
        unit_cube_scene = {
            "objects": [
                {"id": "A", "type": "point", "xyz": [0, 0, 0]},
                {"id": "B", "type": "point", "xyz": [1, 0, 0]},
                {"id": "C", "type": "point", "xyz": [1, 1, 0]},
                {"id": "D", "type": "point", "xyz": [0, 1, 0]},
                {"id": "A1", "type": "point", "xyz": [0, 0, 1]},
                {"id": "B1", "type": "point", "xyz": [1, 0, 1]},
                {"id": "C1", "type": "point", "xyz": [1, 1, 1]},
                {"id": "D1", "type": "point", "xyz": [0, 1, 1]},
                {"id": "sol", "type": "solid", "label": "ABCD.A'B'C'D'", "vertex_ids": ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]},
            ]
        }
        assert _infer_solid_family(unit_cube_scene, "Bài toán lăng trụ tứ giác") == "cube"

        # Non-cube rectangular box vertices + misleading "lập phương" title -> must classify as prism, NOT cube
        rect_box_scene = {
            "objects": [
                {"id": "A", "type": "point3", "coords": [0, 0, 0]},
                {"id": "B", "type": "point3", "coords": [4, 0, 0]},
                {"id": "C", "type": "point3", "coords": [4, 2, 0]},
                {"id": "D", "type": "point3", "coords": [0, 2, 0]},
                {"id": "A1", "type": "point3", "coords": [0, 0, 3]},
                {"id": "B1", "type": "point3", "coords": [4, 0, 3]},
                {"id": "C1", "type": "point3", "coords": [4, 2, 3]},
                {"id": "D1", "type": "point3", "coords": [0, 2, 3]},
                {"id": "sol", "type": "solid", "label": "ABCD.A'B'C'D'", "vertex_ids": ["A", "B", "C", "D", "A1", "B1", "C1", "D1"]},
            ]
        }
        assert _infer_solid_family(rect_box_scene, "Hình lập phương giả") == "prism"

    def test_ag6_delete_public_sample_history_and_4_states_for_teacher_and_student(self, api):
        teacher = api
        student = new_client(api)
        guest = new_client(api)
        assert register(teacher, email="ag6-gv@algosim.edu.vn", name="GV AG6").status_code == 200
        assert register(student, email="ag6-hs@algosim.edu.vn", name="HS AG6").status_code == 200
        _verify_user("ag6-gv@algosim.edu.vn", role="teacher")
        _verify_user("ag6-hs@algosim.edu.vn", role="student")

        # Exercise all 4 states for public-sample history AND personal history across both teacher and student:
        # 1) neither, 2) savedOnly, 3) sharedOnly, 4) savedAndShared
        for role_client, prefix in ((teacher, "gv"), (student, "hs")):
            keys = {
                "neither": f"{prefix}-pub-neither",
                "saved_only": f"{prefix}-pub-saved",
                "shared_only": f"{prefix}-pub-shared",
                "saved_and_shared": f"{prefix}-pub-both",
            }
            for tag, hkey in keys.items():
                payload = _history_payload(
                    hkey,
                    f"Mẫu công khai {tag}",
                    sample_id="chop-thiet-dien-ba-diem",
                )
                assert role_client.post("/api/history", json=payload).status_code == 200

            sv_only = role_client.post(
                "/api/library/saved",
                json={"sourceKind": "personal_history", "sourceRef": keys["saved_only"]},
            )
            assert sv_only.status_code == 201
            sv_both = role_client.post(
                "/api/library/saved",
                json={"sourceKind": "personal_history", "sourceRef": keys["saved_and_shared"]},
            )
            assert sv_both.status_code == 201

            sh_only = role_client.post(
                "/api/shares",
                json={
                    "sourceKey": f"history:{keys['shared_only']}",
                    "sourceHistoryKey": keys["shared_only"],
                    "snapshot": _share_payload(f"Share {prefix} shared_only")["snapshot"],
                },
            )
            assert sh_only.status_code == 201
            sh_both = role_client.post(
                "/api/shares",
                json={
                    "sourceKey": f"history:{keys['saved_and_shared']}",
                    "sourceHistoryKey": keys["saved_and_shared"],
                    "snapshot": _share_payload(f"Share {prefix} saved_and_shared")["snapshot"],
                },
            )
            assert sh_both.status_code == 201

            for hkey in keys.values():
                assert role_client.delete(f"/api/history/{hkey}").status_code == 200

            hist_ids = {x["id"] for x in role_client.get("/api/history").json()["items"]}
            for hkey in keys.values():
                assert hkey not in hist_ids

            saved_items = role_client.get("/api/library/saved").json()["items"]
            saved_refs = {x["sourceRef"]: x for x in saved_items}
            for saved_key, saved_id in (
                (keys["saved_only"], sv_only.json()["item"]["id"]),
                (keys["saved_and_shared"], sv_both.json()["item"]["id"]),
            ):
                assert saved_refs[saved_key]["availability"] == "available"
                assert saved_refs[saved_key]["canOpen"] is True
                assert role_client.get(f"/api/library/saved/{saved_id}/open").status_code == 200

            assert guest.get(f"/api/shares/{sh_only.json()['shareId']}").status_code == 200
            assert guest.get(f"/api/shares/{sh_both.json()['shareId']}").status_code == 200

    def test_global_top30_lru_window_and_hidden_history_resave(self, api):
        assert register(api, email="global30@algosim.edu.vn", name="Global Top30").status_code == 200
        uid = _verify_user("global30@algosim.edu.vn")

        # 21 unsaved older rows, followed by 10 saved newer rows (total 31 > _MAX_HISTORY_PER_USER=30):
        # Global top-30 window must prune the oldest unsaved row (`unsaved-1`) so DB count == 30 (not 31),
        # while keeping total library save mutations under the 15/min rate limit.
        for idx in range(1, 22):
            assert api.post(
                "/api/history",
                json=_history_payload(f"generic.semantic_program::unsaved-{idx}", f"Unsaved {idx}"),
            ).status_code == 200
        for idx in range(1, 11):
            key = f"generic.semantic_program::saved-{idx}"
            assert api.post(
                "/api/history",
                json=_history_payload(key, f"Saved {idx}"),
            ).status_code == 200
            assert api.post(
                "/api/library/saved",
                json={"sourceKind": "personal_history", "sourceRef": key},
            ).status_code == 201

        with accounts_router.SessionLocal() as db:
            rows = db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid)).scalars().all()
            assert len(rows) == 30
            keys = {r.history_key for r in rows}
            assert "generic.semantic_program::unsaved-1" not in keys
            assert "generic.semantic_program::unsaved-2" in keys
            assert "generic.semantic_program::saved-10" in keys

        # Explicit hidden=True history upsert creates a hidden backing row for re-saving without History resurrection
        hidden_key = "generic.semantic_program::dp2-resave-hidden"
        payload_hidden = _history_payload(hidden_key, "Bài ẩn DP-2")
        payload_hidden["hidden"] = True
        assert api.post("/api/history", json=payload_hidden).status_code == 200
        assert hidden_key not in {x["id"] for x in api.get("/api/history").json()["items"]}
        sv_hidden = api.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": hidden_key},
        )
        assert sv_hidden.status_code == 201
        assert api.get(f"/api/library/saved/{sv_hidden.json()['item']['id']}/open").status_code == 200
