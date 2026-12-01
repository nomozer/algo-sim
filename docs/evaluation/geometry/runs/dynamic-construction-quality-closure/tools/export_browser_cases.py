# -*- coding: utf-8 -*-
"""Export 15 verified dynamic Route-D payloads offline (`ALLOW_LIVE_AI=0`) for isolated Playwright acceptance."""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

from app.ai.adaptive_input_router import route_text_input  # noqa: E402

CASES = [
    ("cs_rect", "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
    ("sec_mnp", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Gọi M, N, P lần lượt là trung điểm của SA, SB, SD. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (MNP)."),
    ("sec_par2", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."),
    ("dpl_3p", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a, SA vuông góc với đáy, SA = 2a. Tính khoảng cách từ A đến đường thẳng SB."),
    ("dihedral_perp", "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD)."),
    ("skew_cube", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD."),
    ("inter_trap", "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD)."),
    ("par_planes", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C)."),
    ("ang_sc", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."),
    ("vol_prism", "Cho hình lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, AA' = 3a. Tính thể tích khối lăng trụ ABCD.A'B'C'D'."),
    ("vol_sabc", "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với đáy và SA = 2a. Tính thể tích khối chóp S.ABC."),
    ("dpp_prism", "Cho hình lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = a. Tính khoảng cách từ điểm A đến mặt phẳng (A'BD)."),
    ("dpp_pyr", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SBD)."),
    ("ang_lp", "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh a, AA' = a. Tính góc giữa đường thẳng A'B và mặt phẳng (ABC)."),
    ("cs_sq_mid", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
]


def main() -> None:
    out_path = Path(r"D:\tmp\axo-session2-browser-cases.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    exported = []
    for cid, text in CASES:
        res = route_text_input(text, allow_live_ai=False)
        resp = res.response
        env = resp.get("envelope") or {}
        plans = env.get("alternative_plans") or []
        exported.append({
            "id": cid,
            "problem_text": text,
            "route_status": (resp.get("route_d") or {}).get("status"),
            "plans_count": len(plans),
            "response": resp,
        })
        print(f"{cid}: status={exported[-1]['route_status']} plans={len(plans)}")
    out_path.write_text(json.dumps(exported, ensure_ascii=False), encoding="utf-8")
    print(f"WROTE {len(exported)} cases to {out_path}")


if __name__ == "__main__":
    main()
