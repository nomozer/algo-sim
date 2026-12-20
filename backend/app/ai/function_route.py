# -*- coding: utf-8 -*-
"""ĐIỂM VÀO đường text → geometry functions (run `text-to-geometry-functions`, nhánh nghiên cứu).

    run_function_route(đề, {"calls": [...]}) → geometry_functions.dung_tu_loi_goi (dựng · kiểm · thực thi)
                                             → build_simulation_state → build_scene3d + chart_metric

Nằm ở `app/ai` vì đây là tầng điều phối được phép bày cảnh (cùng chỗ với `pipeline._dung_scene3d`; `app/simulation`
không nhập `scene3d`) và là nơi bước kế sẽ gắn bộ sinh lời gọi hàm (Gemini function calling). Hôm nay đầu vào là lời
gọi đã có sẵn: module này KHÔNG gọi provider, KHÔNG nhập `pipeline`/`gemini`, KHÔNG lùi về `LLM_ONLY` — không dựng
được ⇒ `REFUSED` có mã. `run_pipeline` / `/api/analyze` không tham chiếu module này: mặc định sản phẩm không đổi.
"""
from __future__ import annotations

from fractions import Fraction
import os
import re
from typing import Any

from app.simulation.geometry import metric as _metric
from app.simulation.geometry_functions import KetQuaTuyen, dung_tu_loi_goi
from app.simulation.semantic_program.quantity_annotations import _nhan_chung
from app.simulation.semantic_program.scene3d import build_scene3d
from app.simulation.semantic_program.simulation_state import build_simulation_state


def _gan_nhan_chung_hinh_chieu(canh: dict[str, Any], spec: Any, mem: dict[str, Any]) -> None:
    """Điểm dựng bằng `project_onto` mang đoạn vuông góc PHỤ (điểm → chân) + hai phương ký hiệu vuông góc tại chân, cùng
    helper với nhân chứng khoảng cách. Chân phải trùng toạ độ điểm đã dựng; lệch ⇒ ném (cảnh bị từ chối)."""
    theo_id = {o["id"]: o for o in canh["objects"]}
    for s in spec.statements:
        e = getattr(s, "expr", None)
        if getattr(s, "kind", None) != "construct_point" or getattr(e, "kind", None) != "project_onto":
            continue
        w = _nhan_chung(e.point, e.target, mem)
        o = theo_id.get(s.target_var)
        if w is None or o is None:
            continue
        if list(map(Fraction, w["foot"])) != list(map(Fraction, o["xyz"])):
            raise ValueError(f"chân vuông góc của {s.target_var} lệch toạ độ đã dựng")
        o["perpendicular_witness"] = w


def _gan_nhan_chung_duong_cao_chinh_xac(
    canh: dict[str, Any],
    chart_metric: Any = None,
    *,
    trace: list[dict[str, Any]] | None = None,
) -> None:
    """Gắn chứng chỉ vuông góc chính xác (`perpendicular_witness`) theo hệ đo Gram đối xứng xác định dương (SPD)
    và nguồn gốc dựng hình cho các đoạn thẳng vuông góc với mặt đáy (`certificates.py`)."""
    from app.simulation.geometry_functions.certificates import attach_scene_perpendicular_certificates

    attach_scene_perpendicular_certificates(canh, chart_metric, trace=trace)


def _dich_khoang_cach_diem_duong(canh: dict[str, Any], auxiliary: tuple[dict, ...]) -> None:
    """D-10, presentation only: the planner decomposes `distance(point, line)` through an AUXILIARY foot H, but the asked
    quantity is d(point, line). Read the certificate (`rule == distance(point,line)`, `ask`, `point`, named `line`) and
    name the result by the asked line; H stays in the construction step (`d = PH`). Renamed only when the foot carries a
    verified perpendicular witness from that very point — otherwise the old wording stays (nothing is inferred). Geometry,
    value, subjects and anchors are untouched."""
    from app.simulation.geometry_functions.engine import ir_name

    theo_id = {o["id"]: o for o in canh["objects"]}
    ky = lambda i: (theo_id.get(i) or {}).get("notation") or i
    for d in auxiliary:
        if d.get("rule") != "distance(point,line)" or len(d.get("line") or []) != 2 or not d.get("label"):
            continue
        q, h, p = theo_id.get(f"kq_{d['ask']}"), theo_id.get(ir_name(d["label"])), ir_name(d["point"])
        w = (h or {}).get("perpendicular_witness")
        if not (q and w and w.get("from") == p and (q.get("annotation") or {}).get("subject_ids") == [p, h["id"]]):
            continue
        # The planner keeps the line canonical; the asked name is the order the source quote wrote (BD vs DB).
        thu = ["".join(ky(ir_name(x)) for x in v) for v in (d["line"], d["line"][::-1])]
        duong = next((t for t in thu if any(t in qt for qt in d.get("quotes") or ())), thu[0])
        cu_n, moi_n = q["notation"], f"d({ky(p)}, {duong})"
        cu_l, moi_l = q["label"], f"Khoảng cách giữa {ky(p)} và {duong}"
        thuong = lambda s: s[:1].lower() + s[1:]
        sua = lambda s: (s.replace(cu_n, moi_n).replace(cu_l, moi_l).replace(thuong(cu_l), thuong(moi_l))
                         if isinstance(s, str) else s)
        q.update(label=moi_l, display_label=moi_l, notation=moi_n, reference=moi_n)
        q["formula"]["text"] = sua(q["formula"]["text"])
        for e in canh["events"]:
            if e.get("object") == q["id"]:
                e.update(display_label=moi_l, learner_text=sua(e["learner_text"]))
                canh["formation"]["steps"][e["step_index"]]["learner_text"] = e["learner_text"]
            elif e.get("object") == h["id"] and e.get("action") == "CREATE":
                e["learner_text"] = f"{e['learner_text'].rstrip('.')}, nên {moi_n} = {ky(p)}{ky(h['id'])}."
                canh["formation"]["steps"][e["step_index"]]["learner_text"] = e["learner_text"]


def _tinh_lai_phu_tro_du_thua(state: dict[str, Any], r: KetQuaTuyen) -> None:
    """Run `scene3d-causal-pedagogical-integrity`: "unused auxiliary" is decided only once the source's goals are known.

    `build_simulation_state` computes it with no targets (its third argument here is topology), so an object the SOURCE
    states but no goal consumes ("Gọi M, N …" with only M used) and an asked intersection line ("Tìm giao tuyến …") were
    flagged unused. The sinks are the engine's targets plus every object a source-gated call constructs (trace entries
    citing a call of `r.calls`); only what the system added and nothing reaches is an unused auxiliary."""
    from app.simulation.geometry_functions.engine import ir_name
    from app.simulation.semantic_program.simulation_state import _tim_phu_tro_du_thua

    objs = state["scene"]["objects"]
    call_ids = {c["id"] for c in r.calls if isinstance(c, dict) and c.get("id")}
    stated = {ir_name(t["object"]) for t in r.trace
              if isinstance(t.get("object"), str) and set(t.get("calls") or ()) & call_ids}
    for o in objs:
        o.pop("is_unused_auxiliary", None)
    state["unused_auxiliary_ids"] = _tim_phu_tro_du_thua(objs, state["dependencies"], r.exec_result.final_memory,
                                                         sorted({*r.targets, *stated}))


def _ke_diem_dung(canh: dict[str, Any], vai: dict[str, str]) -> None:
    """Lời kể bước dựng một điểm: nói PHÉP DỰNG từ producer + ký hiệu toán hạng, thay "Dựng M." (run
    `pedagogical-construction-sequencing`). Producer khác dùng vai do `display_names` đã phát; thiếu ký hiệu ⇒ giữ lời cũ.
    Sửa cả sự kiện lẫn bước hình thành cùng chỉ số (frame k ⇔ trace[k])."""
    theo_id = {o["id"]: o for o in canh["objects"]}
    ky = lambda i: (theo_id.get(i) or {}).get("notation")
    for e in canh["events"]:
        o = theo_id.get(e.get("object") or "")
        if e.get("action") != "CREATE" or not o or o["type"] != "point3" or not ky(o["id"]):
            continue
        n, nguon = ky(o["id"]), [ky(d) for d in o.get("depends") or ()]
        if o.get("producer") == "construct_point.midpoint" and len(nguon) == 2 and all(nguon):
            cau = f"Dựng {n} là trung điểm của đoạn {nguon[0]}{nguon[1]}."
        elif (o.get("producer") == "construct_point.translate" and len(nguon) == 2 and all(nguon)
              and [theo_id[d]["type"] for d in o["depends"]] == ["point3", "vector3"]):   # review C4: point, then vector
            cau = f"Qua {nguon[0]} dựng điểm {n} sao cho vectơ {nguon[0]}{n} bằng vectơ {nguon[1]}."
        elif vai.get(o["id"]):
            cau = f"Dựng {n}: {vai[o['id']][:1].lower()}{vai[o['id']][1:]}."
        else:
            continue
        e["learner_text"] = cau
        canh["formation"]["steps"][e["step_index"]]["learner_text"] = cau


class _KhoiKhongKhai(ValueError):
    """A solid named on unnamed cut vertices without the planner's `derived` record. The Source Gate admits that solid
    only through the record, so this is our own inconsistency, refused at the route boundary (run
    `scene3d-section-inspector-c0`), never labelled or valued by guesswork."""


def _thay_ten(s: str, cu: list[tuple[str, str]]) -> str:
    """Rewrite each old notation (longest first) as a WHOLE name: never inside a dotted or primed name ("MII1" in
    "S.MII1", review F3). "Thiết diện HMH1" becomes the new name; a sentence that starts with it keeps its capital."""
    for truoc, sau in cu:
        hoa = sau[:1].upper() + sau[1:]
        s = re.sub(rf"[Tt]hiết diện {re.escape(truoc)}(?![\w'′])", lambda m: hoa if m[0][0] == "T" else sau, s)
        s = re.sub(rf"(?<![\w'′.]){re.escape(truoc)}(?![\w'′])",
                   lambda m: hoa if m.start() == 0 or s[:m.start()].rstrip().endswith((".", ":")) else sau, s)
    return s


def _vai_mat_cat(canh: dict[str, Any], auxiliary: tuple[dict, ...]) -> None:
    """Presentation only (run `scene3d-plane-section-display-identity`): a section plane's role states the SOURCE relation
    the planner read ("qua M và song song với (ABC)"), not its construction points ("qua M, H, H1": translates the source
    never names). Depends, coordinates and the construction itself are unchanged."""
    from app.simulation.geometry_functions.engine import ir_name
    from app.simulation.geometry_functions.registry import MAT_HAI_DUONG, MAT_RANG_BUOC, MAT_SONG_SONG, MAT_VUONG_DUONG

    objs = {o["id"]: o for o in canh["objects"]}
    ky = lambda xs: "".join(xs).replace("'", "′")

    def ten_nguon(d: dict, nhan: list[str]) -> str:
        """The reference plane as the SOURCE writes it (review F2): a source "(ABCD)" is planned through A, B, C only,
        while another source writes "(ABC)" for the same base. Pick the candidate its quotes contain."""
        cau = " ".join(d.get("quotes") or ()).replace("′", "'")
        mat_ = mat_khoi(d["solid"], nhan)
        return next((c for c in (mat_, f"({ky(nhan)})") if c.replace("′", "'") in cau), mat_)

    def mat_khoi(khoi: str, nhan: list[str]) -> str:
        """The solid face holding the planner's reference points; no such face ⇒ the planner's points."""
        can = {ir_name(x) for x in nhan}
        for o in objs.values():
            if o.get("type") != "solid" or o.get("notation") != ky([khoi]) or not o.get("faces"):
                continue
            for f in sorted(o["faces"], key=len):
                mat_ = [o["vertex_ids"][i] for i in f]
                if can <= set(mat_):
                    k = mat_.index(ir_name(nhan[0]))
                    mat_ = mat_[k:] + mat_[:k]
                    if mat_[1] != ir_name(nhan[1]):          # read the cycle in the source's direction
                        mat_ = mat_[:1] + mat_[1:][::-1]
                    return "(" + "".join((objs.get(v) or {}).get("notation") or v for v in mat_) + ")"
        return f"({ky(nhan)})"

    for d in auxiliary:
        gids = [g for g in dict.fromkeys([d.get("goal"), *(d.get("targets") or ())]) if isinstance(g, str) and g]
        mats = [objs[f"mp_td_{ir_name(g)}"] for g in gids if f"mp_td_{ir_name(g)}" in objs]
        if not mats:
            continue
        if d.get("rule") == MAT_SONG_SONG:
            quan_he = f"song song với {ten_nguon(d, d['parallel_to'])}"
            diem_qua = "điểm dựng phụ" if d.get("point_operand") else ky(d["point"])
        elif d.get("rule") == MAT_HAI_DUONG:
            quan_he = "song song với " + " và ".join(ky(x) for x in d["lines"])
            diem_qua = "điểm dựng phụ" if d.get("point_operand") else ky(d["point"])
        elif d.get("rule") == MAT_VUONG_DUONG:
            quan_he = f"vuông góc với {ky(d['perpendicular_to'])}"
            diem_qua = "điểm dựng phụ" if d.get("point_operand") else ky(d["point"])
        elif d.get("rule") == MAT_RANG_BUOC:
            quan_he = " và ".join(
                f"song song với {ky(c['points'])}"
                if c["kind"] == "parallel_to_line"
                else f"vuông góc với {ten_nguon(d, c['points'])}"
                for c in d.get("constraints") or ()
            )
            diem_qua = ", ".join(ky([p]) for p in (d["point"], *(d.get("contains") or ())))
        else:
            continue
        phu = ", ".join(ky([x]) for x in d.get("labels") or ())
        phu_mat = [
            x
            for x in (
                *(d.get("labels") or ()),
                *(d.get("feet") or ()),
                *(d.get("point_labels") or ()),
                *(w.get("foot") for w in d.get("witnesses") or () if isinstance(w, dict)),
            )
            if isinstance(x, str)
        ]
        for mat in mats:
            mat["role"] = f"Mặt phẳng qua {diem_qua} và {quan_he}"
            # Review R1 (run `scene3d-section-inspector-c0`): the fallback explanation read "Dựng mặt phẳng (α) qua ba điểm
            # M, H, H1." as if H, H1 defined (α). Source definition first, then the real construction and its auxiliaries.
            ten = mat.get("display_label") or mat.get("label")
            for e in canh["events"]:
                if e.get("object") == mat["id"] and e.get("action") == "CREATE" and phu:
                    e["explanation"] = (f"Dựng {ten}: mặt phẳng qua {diem_qua} và {quan_he}; dựng qua "
                                        f"{diem_qua} và các điểm dựng phụ {phu}.")
            if phu_mat and ten:
                an_mat = re.compile(
                    r"(?<![\w'])[A-Z0-9'.]*(?:"
                    + "|".join(map(re.escape, sorted(phu_mat, key=len, reverse=True)))
                    + r")[A-Z0-9'.]*(?![\w'])"
                )
                cu_mat: list[tuple[str, str]] = []
                for o in canh["objects"]:
                    if (o.get("type") in ("polygon3", "section")
                            and mat["id"] in (o.get("depends") or ())
                            and an_mat.search(str(o.get("notation") or o.get("label") or ""))):
                        truoc = o.get("notation")
                        nhan = f"Thiết diện bởi {ten}"
                        o.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], notation=None)
                        if truoc:
                            cu_mat.append((truoc, o["reference"]))
                if cu_mat:
                    cu_mat.sort(key=lambda p: len(p[0]), reverse=True)
                    thay_mat = lambda s: _thay_ten(s, cu_mat)
                    for o in canh["objects"]:
                        nguon = [o.get("label"), o.get("notation"), (o.get("formula") or {}).get("text")]
                        if o.get("type") != "quantity" or not any(isinstance(s, str) and thay_mat(s) != s for s in nguon):
                            continue
                        nhan = thay_mat(str(o.get("label") or ""))
                        o.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], notation=None)
                        if isinstance((o.get("formula") or {}).get("text"), str):
                            o["formula"]["text"] = thay_mat(o["formula"]["text"])
                        if isinstance(o.get("role"), str):
                            o["role"] = thay_mat(o["role"])
                    for e in canh["events"]:
                        for k in ("display_label", "learner_text", "explanation"):
                            if isinstance(e.get(k), str):
                                e[k] = thay_mat(e[k])
                    for s in canh.get("formation", {}).get("steps", []):
                        if isinstance(s.get("learner_text"), str):
                            s["learner_text"] = thay_mat(s["learner_text"])


def _an_dinh_thiet_dien_phu(canh: dict[str, Any], auxiliary: tuple[dict, ...]) -> None:
    """Presentation only (run `typedfactnext-planner-bridge`): a section vertex the source does not name (`DINH_CAT_CANH`
    fresh label) and anything built on it carry descriptive Vietnamese text and no notation, so a planner label (I, I1)
    never reaches the learner as if the problem had named it — the Adapter /3 policy. No id, coordinate or relation moves."""
    from app.simulation.geometry_functions.engine import ir_name
    from app.simulation.geometry_functions.registry import DINH_CAT_CANH

    objs = {o["id"]: o for o in canh["objects"]}
    buoc = canh.get("formation", {}).get("steps", [])

    def doi(oid: str, nhan: str, cau: str, lo: re.Pattern | None = None) -> None:
        """`lo`: rewrite only the events whose text leaks it (keeps a section's per-face steps informative)."""
        o = objs[oid]
        o.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], notation=None)
        for e in canh["events"]:
            if e.get("object") == oid and (lo is None or any(
                    lo.search(str(e.get(k) or "")) for k in ("display_label", "learner_text", "explanation"))):
                e.update(display_label=nhan, learner_text=cau, explanation=cau)
                if isinstance(e.get("details"), dict) and "label" in e["details"]:
                    e["details"]["label"] = nhan
                if 0 <= e["step_index"] < len(buoc):
                    buoc[e["step_index"]]["learner_text"] = cau

    for d in auxiliary:
        if d.get("rule") != DINH_CAT_CANH:
            continue
        mat = objs.get(f"mp_td_{ir_name(d['goal'])}") or {}
        ten = mat.get("display_label") or mat.get("label") or "mặt cắt"
        for v in d["vertices"]:                          # the IR operand plane of each cut is the section plane again:
            if v.get("call") and (dup := objs.get(f"derived_{ir_name(v['label'])}_plane")):   # one visible owner only
                dup.update(render="non_visual", display_role="non_visual")
                canh_cat = "".join(v["edge"]).replace("'", "′")      # primes as the UI writes them (review P1)
                doi(dup["id"], ten, f"Xét mặt phẳng {ten} để tìm giao điểm với {canh_cat}.")
        # The planner's point-built plane name ("(MHH1)") is not the source's: learner text says the source name (review 2).
        # Rebuilt from the planner's operand order (`depends` is sorted): the plane's own notation is already the source
        # name, but each cut's operand plane (`derived_*_plane`) still composes "(MHH1)" into "Giao điểm của SB và (MHH1)".
        ky = "(" + "".join(d["plane"]).replace("'", "′") + ")" if d.get("plane") else mat.get("notation")
        if ky and ky != ten:
            def ve_ten(x: Any) -> Any:
                return x.replace(ky, ten) if isinstance(x, str) else x
            for o in canh["objects"]:
                for k in ("role", "label", "display_label", "reference"):
                    if k in o:
                        o[k] = ve_ten(o[k])
            for e in canh["events"]:
                for k in ("display_label", "learner_text", "explanation"):
                    if k in e:
                        e[k] = ve_ten(e[k])
            for s in buoc:
                if "learner_text" in s:
                    s["learner_text"] = ve_ten(s["learner_text"])
        phu = {v["label"]: v["edge"] for v in d["vertices"] if v["choice"] in ("fresh_intersection", "derived_fresh")}
        # Primes as the rest of the UI writes them (BB′): the inspector shows this label (review N2).
        hien = {x: f"giao điểm của {''.join(e).replace(chr(39), '′')} và {ten}" for x, e in phu.items()}
        for x, mo_ta in hien.items():
            if ir_name(x) in objs:
                objs[ir_name(x)]["role"] = "Điểm dựng phụ"
                doi(ir_name(x), mo_ta[:1].upper() + mo_ta[1:], f"Xác định {mo_ta}.")
        kd = d.get("derived")
        if not phu:
            continue
        an = re.compile(r"(?<![\w'])[A-Z0-9'.]*(?:" + "|".join(map(re.escape, sorted(phu, key=len, reverse=True)))
                        + r")[A-Z0-9'.]*(?![\w'])")
        # Lateral edges of the derived pyramid (formation expansion `canh_ben_<apex>_<v>`; run
        # `backend-hybrid-contract-unification`): edges of that solid, not segments of the section.
        canh_ben = ({f"canh_ben_{ir_name(kd['apex'])}_{ir_name(v)}" for v in kd["base"]} if kd else set())
        ben = f"Cạnh bên của khối chóp đỉnh {kd['apex']} cắt bởi {ten}" if kd else ""
        # Old notation of a renamed section / derived solid → how learner text now calls it (run
        # `scene3d-plane-section-display-identity`): quantities and events naming them are rewritten through it.
        cu: list[tuple[str, str]] = []
        for o in canh["objects"]:
            # This cut's section never keeps a vertex cycle: a cycle would name an unnamed vertex, also when a
            # construction point coincides with it (prism: translate H ≡ cut BB′∩(α), so the cycle read "HMH1").
            la_td = o.get("type") == "section" and mat.get("id") in (o.get("depends") or ())
            if (o["id"] in {ir_name(x) for x in phu} or o.get("type") == "quantity"
                    or not (la_td or an.search(str(o.get("notation") or o.get("label") or "")))):
                continue
            truoc = o.get("notation")
            if o.get("type") == "solid" and not kd:
                raise _KhoiKhongKhai(o["id"])
            if o.get("type") == "solid" and kd:
                doi(o["id"], f"Khối chóp đỉnh {kd['apex']} cắt bởi {ten}", f"Dựng khối chóp đỉnh {kd['apex']} cắt bởi {ten}.")
                o["role"] = f"Đỉnh {kd['apex']}, đáy là thiết diện bởi {ten}"
            elif o.get("type") in ("polygon3", "section") and an.search(str(o.get("notation") or o.get("label") or "")):
                doi(o["id"], f"Thiết diện bởi {ten}", f"Dựng thiết diện bởi {ten}.", an)
            elif o.get("type") in ("polygon3", "section"):
                # Named only through a coincident construction point: rename the object; its events keep their own
                # text ("Thiết diện khép lại thành tam giác …") and only the old cycle name is rewritten below.
                nhan = f"Thiết diện bởi {ten}"
                o.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], notation=None)
            elif o["id"] in canh_ben:
                doi(o["id"], ben, f"Dựng {ben[:1].lower()}{ben[1:]}.", an)
            else:
                doi(o["id"], "Đoạn của thiết diện", "Nối các giao điểm của thiết diện.", an)
            if truoc and o.get("type") in ("solid", "polygon3", "section"):
                cu.append((truoc, o["reference"]))
            if isinstance(o.get("role"), str) and an.search(o["role"]):
                o["role"] = an.sub(lambda m: hien.get(m[0], "thiết diện"), o["role"])
        cu.sort(key=lambda p: len(p[0]), reverse=True)

        thay_cu = lambda s: _thay_ten(s, cu)

        def thay(s: str) -> str:
            return an.sub(lambda m: hien.get(m[0], "thiết diện"), thay_cu(s))

        # A quantity on a renamed object keeps its kind ("Diện tích", "Tỉ số"): only the names inside it change, and
        # it has no notation, since that notation cannot be written without naming an unnamed vertex.
        for o in canh["objects"]:
            nguon = [o.get("label"), o.get("notation"), (o.get("formula") or {}).get("text")]
            if o.get("type") != "quantity" or not any(isinstance(s, str) and thay(s) != s for s in nguon):
                continue
            nhan = thay(str(o.get("label") or ""))
            o.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], notation=None)
            if isinstance((o.get("formula") or {}).get("text"), str):
                o["formula"]["text"] = thay(o["formula"]["text"])
            if isinstance(o.get("role"), str):
                o["role"] = thay(o["role"])
        for e in canh["events"]:
            for k in ("display_label", "learner_text", "explanation"):
                if isinstance(e.get(k), str):
                    e[k] = thay_cu(e[k])
        for s in buoc:
            if isinstance(s.get("learner_text"), str):
                s["learner_text"] = thay_cu(s["learner_text"])
        for e in canh["events"]:                         # the group step building those lateral edges
            if set(e.get("objects") or ()) & canh_ben:
                nhom = f"Các cạnh bên của khối chóp đỉnh {kd['apex']} cắt bởi {ten}"
                cau = f"Dựng {nhom[:1].lower()}{nhom[1:]}."
                e.update(display_label=nhom, learner_text=cau, explanation=cau)
                if isinstance(e.get("details"), dict) and "label" in e["details"]:
                    e["details"]["label"] = nhom
                if 0 <= e["step_index"] < len(buoc):
                    buoc[e["step_index"]]["learner_text"] = cau
        for e in canh["events"]:                         # remaining event text naming a fresh label
            for k in ("display_label", "learner_text", "explanation"):
                if isinstance(e.get(k), str) and an.search(e[k]):
                    e[k] = an.sub(lambda m: "đỉnh thiết diện" if m[0] in hien else "thiết diện", e[k])
            if isinstance(e.get("details"), dict):
                for k, v in list(e["details"].items()):
                    if isinstance(v, list) and any(isinstance(x, str) and x in hien for x in v):
                        e["details"][k] = [hien.get(x, x) if isinstance(x, str) else x for x in v]
                    elif isinstance(v, str) and an.search(v):
                        e["details"][k] = an.sub(lambda m: hien.get(m[0], "thiết diện"), v)
        for s in buoc:
            if isinstance(s.get("learner_text"), str) and an.search(s["learner_text"]):
                s["learner_text"] = an.sub(lambda m: "đỉnh thiết diện" if m[0] in hien else "thiết diện", s["learner_text"])




def _chuan_hoa_be_mat_khoi_cong(canh: dict[str, Any], trace: list[dict[str, Any]]) -> None:
    """Presentation only (Route D curved solids): clean generic curved-solid references («Khối cầu tâm điểm...»,
    «Hình trụ đáy tâm O...», «Mặt cầu O tâm O») and `compose_quantity` labels («Đại lượng đo», «Thể tích khối cong»
    trừ «Thể tích khối cong») into student-facing Vietnamese names with prime `′`. Zero geometry/coordinate changes."""
    curved_solids = [o for o in canh.get("objects") or () if o.get("type") == "curved_solid"]
    if not curved_solids:
        return
    objs = {o["id"]: o for o in canh["objects"]}
    buoc = canh.get("formation", {}).get("steps", [])
    thay_map: list[tuple[str, str]] = []

    for cs in curved_solids:
        old_lbl = str(cs.get("label") or "")
        old_ref = str(cs.get("reference") or "")
        lbl = old_lbl.replace(" ()", "").replace("'", "′").strip()
        lbl = re.sub(r"^(Mặt cầu|Hình cầu|Khối cầu)\s+(\S+)\s+tâm\s+\2\b", r"\1 tâm \2", lbl)
        ref = lbl[:1].lower() + lbl[1:] if lbl else old_ref
        cs["label"] = lbl
        cs["display_label"] = lbl
        cs["reference"] = ref
        if isinstance(cs.get("notation"), str):
            cs["notation"] = cs["notation"].replace("'", "′")
        if isinstance(cs.get("role"), str):
            role = cs["role"].replace("'", "′")
            if "tâm điểm" in role or "«" in role:
                role = lbl
            cs["role"] = role
        for pat in (f"«{old_ref}»", old_ref, f"«{old_lbl}»"):
            if pat and pat not in ("«»", "") and pat != ref:
                thay_map.append((pat, ref))
        if old_lbl and old_lbl != lbl:
            thay_map.append((old_lbl, lbl))
            old_low = old_lbl[:1].lower() + old_lbl[1:]
            if old_low != ref:
                thay_map.append((old_low, ref))

    thay_map.sort(key=lambda kv: len(kv[0]), reverse=True)
    single_ball = len(curved_solids) == 1 and curved_solids[0].get("curved_kind") == "ball"
    single_ref = curved_solids[0]["reference"] if len(curved_solids) == 1 else None

    def _clean_curved_str(s: str, *, owner_ref: str | None = None) -> str:
        out = s
        for src, dst in thay_map:
            if dst.startswith(src) and len(dst) > len(src):
                suffix = dst[len(src):]
                out = re.sub(re.escape(src) + r"(?!" + re.escape(suffix) + r")", lambda _: dst, out)
            else:
                out = out.replace(src, dst)
        if single_ball:
            out = out.replace("Diện tích mặt cong của ", "Diện tích của ").replace("diện tích mặt cong của ", "diện tích của ")
        ref_use = owner_ref or single_ref
        if ref_use:
            vol_ref = f"khối cầu{ref_use[7:]}" if ref_use.lower().startswith("mặt cầu") else ref_use
            out = (
                out.replace("của khối cong", f"của {ref_use}")
                .replace("Thể tích khối cong", f"Thể tích {vol_ref}")
                .replace("thể tích khối cong", f"thể tích {vol_ref}")
                .replace("Thể tích mặt cầu", "Thể tích khối cầu")
                .replace("thể tích mặt cầu", "thể tích khối cầu")
            )
        return out

    for o in canh["objects"]:
        cs_deps = [objs[d] for d in o.get("depends") or () if (objs.get(d) or {}).get("type") == "curved_solid"]
        owner_ref = cs_deps[0]["reference"] if len(cs_deps) == 1 else None
        for k in ("label", "display_label", "reference", "role"):
            if isinstance(o.get(k), str):
                s2 = _clean_curved_str(o[k], owner_ref=owner_ref)
                if k == "reference" and o.get("type") == "quantity" and s2:
                    s2 = s2[:1].lower() + s2[1:]
                o[k] = s2
        if isinstance((o.get("formula") or {}).get("text"), str):
            o["formula"]["text"] = _clean_curved_str(o["formula"]["text"], owner_ref=owner_ref)
    for e in canh["events"]:
        for k in ("display_label", "learner_text", "explanation"):
            if isinstance(e.get(k), str):
                e[k] = _clean_curved_str(e[k])
        if isinstance(e.get("details"), dict) and isinstance(e["details"].get("label"), str):
            e["details"]["label"] = _clean_curved_str(e["details"]["label"])
    for st in buoc:
        if isinstance(st.get("learner_text"), str):
            st["learner_text"] = _clean_curved_str(st["learner_text"])

    def _owner_curved(part_id: str) -> dict[str, Any] | None:
        po = objs.get(f"kq_{part_id}") or objs.get(part_id)
        for dep in (po or {}).get("depends") or ():
            if (objs.get(dep) or {}).get("type") == "curved_solid":
                return objs[dep]
        return curved_solids[0] if len(curved_solids) == 1 else None

    for item in trace:
        if item.get("step") != "compose_quantity":
            continue
        qo = objs.get(f"kq_{item.get('object')}")
        if qo is None or qo.get("type") != "quantity":
            continue
        rule = str(item.get("rule") or "")
        parts = list(item.get("parts") or ())
        val = qo.get("value")
        if rule == "total_area = lateral + bases":
            cs = _owner_curved(parts[0]) if parts else (curved_solids[0] if curved_solids else None)
            ten = cs["reference"] if cs else "khối tròn xoay"
            nhan = f"Diện tích toàn phần của {ten}"
            role = "Diện tích toàn phần"
            cau_thuong = f"{nhan} bằng {val}."
            cau_ket = f"Kết luận: {nhan[:1].lower() + nhan[1:]} bằng {val}."
        elif rule == "residual = V − V_small":
            cs1 = _owner_curved(parts[0]) if len(parts) >= 1 else None
            cs2 = _owner_curved(parts[1]) if len(parts) >= 2 else None
            t1 = cs1["reference"] if cs1 else "khối nón ban đầu"
            t2 = cs2["reference"] if cs2 else "khối nón nhỏ"
            nhan = "Thể tích khối nón cụt"
            role = "Thể tích phần còn lại"
            cau_thuong = f"Thể tích khối nón cụt bằng hiệu thể tích của {t1} và {t2}, bằng {val}."
            cau_ket = f"Kết luận: thể tích khối nón cụt bằng hiệu thể tích của {t1} và {t2}, bằng {val}."
        elif rule.startswith("volume_ratio"):
            cs1 = _owner_curved(parts[0]) if len(parts) >= 1 else None
            cs2 = _owner_curved(parts[1]) if len(parts) >= 2 else None
            t1 = cs1["reference"] if cs1 else "khối nón thứ nhất"
            t2 = cs2["reference"] if cs2 else "khối nón thứ hai"
            nhan = f"Tỉ số thể tích của {t1} và {t2}"
            role = "Tỉ số thể tích"
            cau_thuong = f"{nhan} bằng {val}."
            cau_ket = f"Kết luận: {nhan[:1].lower() + nhan[1:]} bằng {val}."
        else:
            continue
        qo.update(label=nhan, display_label=nhan, reference=nhan[:1].lower() + nhan[1:], role=role)
        if isinstance(qo.get("formula"), dict):
            qo["formula"]["text"] = f"{nhan} = {val}"
        for e in canh["events"]:
            if e.get("object") == qo["id"]:
                cau = cau_ket if e.get("semantic_kind") == "FINAL_RESULT" else cau_thuong
                e.update(display_label=nhan, learner_text=cau, explanation=cau)
                if isinstance(e.get("details"), dict) and "label" in e["details"]:
                    e["details"]["label"] = nhan
                if 0 <= e["step_index"] < len(buoc):
                    buoc[e["step_index"]]["learner_text"] = cau


def _dong_bo_chung_chi_thiet_dien(canh: dict[str, Any], certificates: list[dict[str, Any]]) -> None:
    """Align Category B section certificate vertex/boundary order with `simulation_state` cycle normalization."""
    if not certificates:
        return
    from fractions import Fraction
    from app.simulation.geometry.exact import Vec3
    from app.simulation.geometry.section import same_section_cycle

    objs = {o["id"]: o for o in canh.get("objects") or ()}
    for cert in certificates:
        if cert.get("certificate_category") != "ENGINE_DERIVED_SECTION":
            continue
        obj = objs.get(cert.get("section_object_id") or "")
        vertices = cert.get("vertices") or []
        poly_raw = (obj or {}).get("polygon") or []
        if not obj or obj.get("type") != "section" or len(poly_raw) != len(vertices) or len(vertices) < 3:
            continue
        if [v.get("xyz") for v in vertices] == poly_raw:
            continue
        cert_pts = [Vec3(*(Fraction(c) for c in v["xyz"])) for v in vertices]
        poly_pts = [Vec3(*(Fraction(c) for c in xyz)) for xyz in poly_raw]
        if not same_section_cycle(poly_pts, cert_pts):
            continue
        by_xyz = {tuple(v["xyz"]): v for v in vertices}
        if len(by_xyz) != len(vertices):
            continue
        reordered = []
        for idx, xyz in enumerate(poly_raw):
            src_v = by_xyz.get(tuple(xyz))
            if src_v is None:
                reordered = []
                break
            reordered.append({**src_v, "ordinal": idx})
        if not reordered:
            continue
        cert["vertices"] = reordered
        boundary_ids = [v["entity_id"] for v in reordered]
        cert["boundary"] = boundary_ids
        if isinstance(cert.get("closure_certificate"), dict):
            cert["closure_certificate"]["boundary"] = list(boundary_ids)
            cert["closure_certificate"]["polygon"] = [list(v["xyz"]) for v in reordered]


def run_function_route(problem_text: str, plan: Any, auxiliary: tuple[dict, ...] = (),
                       read_quotes: tuple[str, ...] = ()) -> KetQuaTuyen:
    """`auxiliary` chỉ do `run_fact_route` truyền (điểm phụ của planner); nhánh A không có đường nào đặt nó.
    `read_quotes` cũng vậy: quote của goal / mệnh đề phủ định mà planner giữ và route kiểm trên hình — đã đọc, không là
    giả thiết (cổng phủ tiền đề tính chúng là đã đọc)."""
    allow_sim_first = os.environ.get("AXO_SIMULATION_FIRST_MODE", "on").strip().lower() != "off"
    r = dung_tu_loi_goi(
        problem_text,
        plan,
        auxiliary,
        read_quotes,
        allow_illustrative_construction=allow_sim_first,
    )
    if r.status != "SERVED":
        return r
    try:
        from app.simulation.geometry_functions.registry import (
            DINH_CAT_CANH, MAT_HAI_DUONG, MAT_RANG_BUOC, MAT_SONG_SONG, MAT_VUONG_DUONG)
        from app.simulation.geometry_functions.engine import ir_name
        two_line = [d for d in auxiliary if d.get('rule') == MAT_HAI_DUONG]
        # A derived section plane's source name (α) is not rebuildable from its construction points either (the
        # planner's parallel-plane translates H, H1 gave "(MHH1)"); keep it as notation/reference, with or without
        # stated cut edges (run `scene3d-plane-section-display-identity`, review F1).
        cut = any(d.get('rule') in (DINH_CAT_CANH, MAT_SONG_SONG, MAT_VUONG_DUONG, MAT_RANG_BUOC) for d in auxiliary)
        # a curved solid's section plane is built through engine-chosen points (A, B, B′): the source's "(P)" is its name
        cut = cut or any(isinstance(c, dict) and c.get('fn') == 'curved_section'
                         for c in ((plan or {}).get('calls') or () if isinstance(plan, dict) else ()))
        with _metric.using(r.chart_metric):
            state = build_simulation_state(r.spec, r.exec_result, r.declared_topology,
                                           prefer_declared_plane_names=bool(two_line) or cut,
                                           common_perpendicular_witness=True)
            # CONTRACT-BE-1: the third argument carries topology, not obligations, so `targets` came out empty and the
            # asked quantity read as `intermediate` while its event was FINAL_RESULT; the engine names what the source asks.
            state["targets"] = list(r.targets)
            _tinh_lai_phu_tro_du_thua(state, r)
            # Presentation of the certified auxiliary binding; no new geometry or semantic authority.
            aux_ids = ({ir_name(p) for d in two_line for p in d['labels']}
                       | {ir_name(d['label']) for d in auxiliary if d.get('effect_binding') and d.get('fresh')}
                       | {ir_name(p) for d in auxiliary if d.get('rule') == 'effect-chain' for p in d['labels']}
                       | {ir_name(p) for d in auxiliary if d.get('point_labels') for p in d['point_labels']}
                       | {o['id'] for o in state['scene']['objects'] if o['id'].startswith(('td_cau_', 'tam_cau_', 'tx_cau_', 'tam_truc_'))})
            vai = {o['id']: o.get('role') for o in state['scene']['objects'] if (o.get('producer') or '').startswith('construct_point.')}
            for obj in state['scene']['objects']:
                if obj['id'] in aux_ids:
                    obj['role'] = 'Điểm dựng phụ'
                    state['provenance'].setdefault(obj['id'], {})['binding'] = 'AUXILIARY'
            canh = build_scene3d(state)
            # Existing assign IR returns a geometric line. Its verified construction is not a scalar measurement.
            bound_lines = {s['object'] for s in r.trace if s.get('step')=='resolve_line' and s.get('relation_verified')}
            for event in canh['events']:
                if event.get('object') in bound_lines:
                    label = event['display_label']
                    text = f'Dựng {label[:1].lower()}{label[1:]}.'
                    event.update(action='CREATE',semantic_kind='GEOMETRY_CONSTRUCTION',learner_text=text,explanation=text)
                    canh['formation']['steps'][event['step_index']].update(
                        semantic_kind='GEOMETRY_CONSTRUCTION',learner_text=text)
            _ke_diem_dung(canh, vai)
            _gan_nhan_chung_hinh_chieu(canh, r.spec, r.exec_result.final_memory)
            _gan_nhan_chung_duong_cao_chinh_xac(canh, r.chart_metric, trace=r.trace)
            _dich_khoang_cach_diem_duong(canh, auxiliary)
            _an_dinh_thiet_dien_phu(canh, auxiliary)
            _vai_mat_cat(canh, auxiliary)
            _chuan_hoa_be_mat_khoi_cong(canh, r.trace)
            _dong_bo_chung_chi_thiet_dien(canh, r.section_certificates)
            cp_objs = {s["object"] for s in r.trace if s.get("step") == "construct_common_perpendicular" and s.get("object")}
            if cp_objs:
                for ev in canh.get("events") or ():
                    if ev.get("object") in cp_objs:
                        ev["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                        if (sidx := ev.get("step_index")) is not None and 0 <= sidx < len((canh.get("formation") or {}).get("steps") or ()):
                            canh["formation"]["steps"][sidx]["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
    except _KhoiKhongKhai as e:
        return KetQuaTuyen("REFUSED", "SCENE_BUILD_FAILED",
                           f"khối {e} dựng trên đỉnh thiết diện không tên mà không có khối dẫn xuất đã khai",
                           trace=_vet_tu_choi(r.trace))
    except Exception as e:  # noqa: BLE001 — cảnh hỏng ⇒ từ chối có mã, không phục vụ nửa vời
        return KetQuaTuyen("REFUSED", "SCENE_BUILD_FAILED", f"{type(e).__name__}: {e}", trace=_vet_tu_choi(r.trace))
    if not canh.get("objects"):
        return KetQuaTuyen("REFUSED", "SCENE_BUILD_FAILED", "cảnh rỗng", trace=_vet_tu_choi(r.trace))
    from app.simulation.geometry_functions import construction_continuity as _cc
    scene_out = {**canh, "chart_metric": r.metric}
    if r.length_unit:
        # Toạ độ khung đo theo đơn vị a (a = 1 là TỈ LỆ hiển thị, không phải dữ kiện đề); đáp số mang a^bậc.
        scene_out["length_unit"] = {"symbol": r.length_unit, "display_scale": f"{r.length_unit} = 1 đơn vị dựng",
                                    "is_given": False}
    _cc.enrich_construction_continuity(scene_out, trace=r.trace)
    scene_cfg = (r.details or {}).get("scene_configuration") or {}
    if scene_cfg.get("kind") == "SIMULATION_FIRST_ILLUSTRATIVE":
        stripped_qids: set[str] = set()
        for obj in scene_out.get("objects") or ():
            if obj.get("type") == "quantity" and obj.get("origin") != "given":
                stripped_qids.add(str(obj.get("id") or ""))
                obj.pop("value", None)
                obj.pop("exact", None)
                obj.pop("display_value", None)
                obj.pop("formula", None)
                obj.pop("formulas", None)
                if isinstance(obj.get("measured_quantity"), dict):
                    obj["measured_quantity"].pop("value", None)
                    obj["measured_quantity"].pop("exact", None)
                obj["illustrative_only"] = True
                obj["numeric_answer_determined"] = False
        if stripped_qids:
            note_txt = "Xác định hình học mục tiêu trên cấu hình minh họa (không tính giá trị số do đề không ấn định kích thước duy nhất)."
            for ev in scene_out.get("events") or ():
                if ev.get("object") in stripped_qids or ev.get("semantic_kind") in ("FINAL_RESULT", "MEASUREMENT"):
                    if ev.get("object") in stripped_qids or ev.get("semantic_kind") == "FINAL_RESULT":
                        ev["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                        ev["learner_text"] = note_txt
                        ev["explanation"] = note_txt
            for fst in (scene_out.get("formation") or {}).get("steps") or ():
                if isinstance(fst.get("readout_ids"), list):
                    fst["readout_ids"] = [rid for rid in fst["readout_ids"] if rid not in stripped_qids]
                created = set(fst.get("created_ids") or ())
                if (created & stripped_qids) or fst.get("semantic_kind") in ("FINAL_RESULT", "MEASUREMENT"):
                    if (created & stripped_qids) or fst.get("semantic_kind") == "FINAL_RESULT":
                        fst["semantic_kind"] = "GEOMETRY_CONSTRUCTION"
                        fst["learner_text"] = note_txt
                        if isinstance(fst.get("step_summary"), dict):
                            fst["step_summary"].pop("result", None)
                            fst["step_summary"]["next_use"] = ["Giữ trong mô hình 3D để quan sát và đối chiếu trực quan."]
    continuity_issues = _cc.validate_construction_continuity(scene_out, trace=r.trace)
    if continuity_issues:
        head = continuity_issues[0]
        return KetQuaTuyen("REFUSED", "SCENE_BUILD_FAILED",
                           f"{head['code']}: {head['detail']}", trace=_vet_tu_choi(r.trace))
    r.scene3d = scene_out
    return r


def _chung_can_thiet(planner: dict) -> None:
    """C17: a constrained plane's search-generated witness counts as COMPOSITION only when the engine built the plane
    through it (`span`, its exact independent triple); a witness that only re-checks a stated relation (the stated points
    already span the plane) is `verification_witness_steps`. Recomputed here because only the engine knows the span —
    telemetry never claims a step the built figure did not need."""
    from app.simulation.geometry_functions.registry import MAT_RANG_BUOC

    tel = planner.get("search_telemetry") or {}
    thua = set()
    for d in planner.get("auxiliary") or ():
        if d.get("rule") != MAT_RANG_BUOC or "span" not in d:
            continue
        for w in d.get("witnesses") or ():
            if w["label"] not in d["span"]:
                thua |= {w["translate"]} | ({w["call"]} if w.get("call") else set())
    thua &= set(tel.get("search_generated_steps") or ()) | set(tel.get("registered_decomposition_steps") or ())
    if not thua:
        return
    for key in ("search_generated_steps", "registered_decomposition_steps"):
        tel[key] = [i for i in tel.get(key) or () if i not in thua]
    tel["verification_witness_steps"] = sorted(thua)
    if tel.get("classification") == "DISCOVERED_FUNCTION_COMPOSITION" and not tel["search_generated_steps"]:
        tel["classification"] = "REGISTERED_DECOMPOSITION"


def run_fact_route(problem_text: str, facts: Any) -> KetQuaTuyen:
    """NHÁNH B (thực nghiệm, run `hybrid-compiler-selection`): dữ kiện có kiểu → planner → `run_function_route` (ĐÚNG đường
    của nhánh A từ lược đồ trở đi). Checker chỉ quan sát một cấu hình dựng từ giả thiết, không là bộ chứng minh tổng quát:
    mọi goal/negated được ghi tách biệt với proof status. Hình không duy nhất ⇒ từ chối, KHÔNG lấy một hình mẫu."""
    from app.simulation.geometry_functions import TuChoi
    from app.simulation.geometry_functions.planner import PLANNER_VERSION, lap_ke_hoach

    try:
        k = lap_ke_hoach(facts, problem_text)
    except TuChoi as e:
        return KetQuaTuyen("REFUSED", e.code, e.reason, e.calls, details=e.data, planner={"version": PLANNER_VERSION})
    doc = tuple(q for g in (*k.goals, *k.negated) if g.get("call") for q in g["call"]["source"]["quotes"])
    r = run_function_route(problem_text, {"calls": k.calls, "named_planes": k.named_planes}, tuple(k.auxiliary), doc)
    r.planner = {"version": PLANNER_VERSION, "calls": k.calls, "trace": k.trace, "auxiliary": k.auxiliary,
                 "composition_classification": k.composition_classification,
                 "search_telemetry": k.search_telemetry, "goal_checks": {}, "negated_checks": {}}
    if r.status == "SERVED":
        _chung_can_thiet(r.planner)
    if r.status != "SERVED":
        if r.code == "UNDERDETERMINED_POINT" and (khong := _hinh_khong_duy_nhat(k, r.details.get("points") or [])):
            return KetQuaTuyen("REFUSED", "FIGURE_NOT_UNIQUE", khong, r.failed_calls, trace=r.trace,
                               details={**r.details, "quantity_invariant": "volume = ⅓·S_đáy·h"}, planner=r.planner)
        return r
    for g in k.goals:
        r.planner["goal_checks"][g["fact"]] = _quan_sat_cau_hinh(r.checker(g["call"]))
    for n in k.negated:
        r.planner["negated_checks"][n["fact"]] = _quan_sat_cau_hinh(r.checker(n["call"]))
    # Không có certificate chứng minh cho phủ định, bất kể phép kiểm trên một cấu hình cho kết quả gì.
    if dung := list(r.planner["negated_checks"]):
        return KetQuaTuyen("REFUSED", "NEGATED_CLAUSE",
                           f"mệnh đề phủ định {dung} chưa có chứng chỉ chứng minh độc lập; không phân loại giả thiết này",
                           tuple(dung), trace=_vet_tu_choi(r.trace), planner=r.planner)
    # Không có câu hỏi số học để phục vụ: các goal trên một cấu hình không đủ làm proof certificate.
    if k.goals and not r.answers:
        return KetQuaTuyen("REFUSED", "PROOF_UNVERIFIABLE",
                           "checker chỉ quan sát trên một cấu hình; chưa có chứng chỉ suy diễn từ giả thiết",
                           tuple(r.planner["goal_checks"]), trace=_vet_tu_choi(r.trace), planner=r.planner)
    return r


def _vet_tu_choi(trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from copy import deepcopy
    from app.simulation.geometry_functions.engine import _gan_dieu_kien_vet

    return _gan_dieu_kien_vet(deepcopy(trace), kernel_checked=False)


def run_typed_fact_next_planner_route(raw: Any) -> KetQuaTuyen:
    """TypedFactNext → pure bridge → the ONE planner / Source Gate / engine of route B (`run_fact_route`). Research
    only (run `typedfactnext-planner-bridge`): not wired to `/api/analyze`; Adapter /4 (`run_typed_fact_next_v2_route`) is
    the active `/2` product route. A construct `TypedFact` cannot express is refused (`BRIDGE_UNSUPPORTED_*`), never re-routed."""
    from app.simulation.geometry_functions import TuChoi
    from app.simulation.geometry_functions.typed_fact_next_bridge import BRIDGE_VERSION, bridge

    try:
        b = bridge(raw)
    except TuChoi as e:
        return KetQuaTuyen("REFUSED", e.code, e.reason, e.calls, details=e.data,
                           planner={"bridge": {"version": BRIDGE_VERSION}})
    except (KeyError, TypeError):
        # PremiseSpec.args is an open dictionary; malformed operands must not escape this input boundary.
        return KetQuaTuyen("REFUSED", "INVALID_TYPED_FACT_NEXT", "đối số giả thiết bị thiếu hoặc sai kiểu",
                           planner={"bridge": {"version": BRIDGE_VERSION}})
    return chay_sau_cau_noi(b)


def chay_sau_cau_noi(b: dict[str, Any]) -> KetQuaTuyen:
    """The ONE route after a TypedFactNext bridge (`/1` and `/2`, run `hybrid-contract-v2`): planner → Source Gate →
    engine → Scene3D (`run_fact_route`), then the declared length unit and plane names checked against the gated output."""
    from app.simulation.geometry_functions.output_policy import apply_output_policies_to_result
    from app.simulation.geometry_functions.registry import _CHINH_SACH_XUAT

    out_pols = b["bridge"].get("output_policies")
    tok = _CHINH_SACH_XUAT.set(out_pols)
    try:
        r = run_fact_route(b["bridge"]["problem_text"], {"facts": b["facts"]})
    finally:
        _CHINH_SACH_XUAT.reset(tok)
    r.planner = {**(r.planner or {}), "bridge": {k: v for k, v in b["bridge"].items() if k != "problem_text"}}
    unit = b["bridge"]["declared_length_unit"]
    if r.status == "SERVED" and unit is not None and unit != (r.length_unit or "1"):
        code = "NON_HOMOGENEOUS_LENGTHS" if unit == "1" else "BRIDGE_UNSUPPORTED_LENGTH_UNIT"
        return KetQuaTuyen("REFUSED", code, "đơn vị đã khai không được biểu diễn bởi dữ kiện trên planner",
                           planner=r.planner)
    if r.status == "SERVED":
        from app.simulation.geometry_functions.engine import ir_name

        objects = {o["id"]: o for o in r.scene3d["objects"]}
        for section_id, name in b["bridge"]["declared_plane_names"].items():
            plane = objects.get(f"mp_td_{ir_name(section_id)}", {})
            if plane.get("display_label") != f"({name})":
                return KetQuaTuyen("REFUSED", "SOURCE_OBJECT_MISMATCH", "tên mặt đã khai không khớp mặt được Source Gate xác minh",
                                   planner=r.planner)
        r = apply_output_policies_to_result(r, out_pols)
    return r


def _quan_sat_cau_hinh(value: bool | None) -> dict[str, Any]:
    """Ghi nhận checker như một quan sát thực nghiệm, tuyệt đối không nâng thành chứng minh định lý."""
    return {
        "evidence_state": {True: "TRUE_ON_CONFIGURATION", False: "FALSE_ON_CONFIGURATION", None: "UNVERIFIABLE"}[value],
        "proof_status": "UNVERIFIABLE",
        "can_present_as_proven": False,
    }


def _hinh_khong_duy_nhat(k: Any, thieu: list[str]) -> str | None:
    """Chẩn đoán — KHÔNG phục vụ: điểm duy nhất chưa xác định là đỉnh của một khối chóp có dữ kiện chiều cao, và mọi câu hỏi là
    thể tích khối ấy ⇒ đại lượng bất biến (V = ⅓·S·h) nhưng hình không duy nhất. Trường hợp khác: giữ UNDERDETERMINED_POINT."""
    hoi = [c for c in k.calls if c["fn"].startswith("ask_")]
    for kh in k.solids.values():
        if (kh.loai == "pyramid" and thieu == [kh.dinh] and kh.ten in k.heights and hoi
                and all(c["fn"] == "ask_volume" and c["args"]["solid"] == kh.ten for c in hoi)):
            return (f"vị trí đỉnh {kh.dinh} không xác định (chân đường cao chưa biết) — thể tích là bất biến ⅓·S_đáy·h nên "
                    "duy nhất, nhưng không có MỘT hình để hiển thị mà không thêm giả thiết; không lấy hình mẫu")
    return None
