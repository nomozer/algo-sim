# SCIENTIFIC REPRODUCIBILITY HANDOFF (`Dynamic Construction /2`, `Model 1 AxoV9`, `Model 2 V1–V4`)

- **Run:** `local-first-cutover-completion`
- **Git Worktree / Branch / Base Commit:** WT3 (`feat/axo-coordinated-hybrid-integration`), base `HEAD = 0ce3514a38f1c36048e791fca03ba141345f115d`
- **Python Interpreter:** `backend/.venv/Scripts/python.exe` (Windows) · `wt3-p13-backend:model1` (Linux Docker `4 vCPU / 4 GiB / --network none`)

---

## 1. Hằng Số & Artifact Ghim Cứng (SHA-256)

| Thành phần | Định danh / File | SHA-256 |
|---|---|---|
| **Model 1 Active Default** | `qwen3-0.6b-axo-v9-q4_k_m` (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`) | `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` |
| **Model 1 Rollback Target** | `qwen3-0.6b-axo-v7-q4_k_m` (`Qwen3-0.6B-AxoV7-Q4_K_M.gguf`) | `36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148` |
| **Linux Runtime Archive** | `llama-b12470-bin-ubuntu-x64.tar.gz` | `84a3de67737ca598ebda239d475d21518e794db9dcf327f418b18487bd8b0261` |
| **Windows Runtime Archive** | `llama-b12470-bin-win-cpu-x64.zip` | `fc83371644b501647c253ca1e42277795eca7ed15851a218b20294275b45d67f` |
| **Model 2 Opt-In Shipped** | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` | `e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa` |
| **Model 2 Action Contract** | `operator_contract_hash()` | `dd2bb4efebf760a4` |

Danh mục đầy đủ **23** artifact Model 2 (`V1`–`V4`), toàn bộ bản kiểm kê Model 1 (GGUF, LoRA, datasets) và trạng thái sao lưu xem tại [`MODEL_ARTIFACT_INVENTORY.json`](MODEL_ARTIFACT_INVENTORY.json) và [`UNIFIED_MODEL_ARTIFACT_MANIFEST.json`](UNIFIED_MODEL_ARTIFACT_MANIFEST.json).

---

## 2. Lệnh Tái Lập Độc Lập (Offline `ALLOW_LIVE_AI=0`)

Tất cả các lệnh chạy từ `D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery\backend`:

1. **Kiểm chứng Baseline Candidate 162 & Cache Identity:**
   ```powershell
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe scripts/lock_cache_identity.py --verify
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe scripts/freeze_evaluation_candidate.py --verify-historical
   ```
2. **Tái tạo bằng chứng thực thi Dynamic Construction + Model 2 (`7` lớp + `6` cặp):**
   ```powershell
   $env:ALLOW_LIVE_AI="0"
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe scripts/extract_construction_scientific_traces.py --out ../docs/evaluation/geometry/runs/local-first-cutover-completion/CONSTRUCTION_EXECUTION_TRACES.json
   ```
3. **Kiểm chứng Backup / Restore / Rollback không phá hủy (Model 1 + Model 2):**
   ```powershell
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe scripts/manage_model_artifacts.py --out-dir ../docs/evaluation/geometry/runs/local-first-cutover-completion --verify-backup-restore
   ```
4. **Kiểm chứng Linux Container Provisioning sạch (`4 vCPU / 4 GiB / --network none`, chỉ chạy khi Docker daemon bật):**
   ```powershell
   $env:ALLOW_LIVE_AI="0"
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe scripts/verify_linux_model_provisioning.py --out ../docs/evaluation/geometry/runs/local-first-cutover-completion/LINUX_MODEL_PROVISIONING_REPORT.json
   ```
5. **Bộ test hồi quy & hợp đồng Session 1 (`0` gọi Gemini):**
   ```powershell
   $env:ALLOW_LIVE_AI="0"
   D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe -m pytest -q tests/geometry/test_local_first_cutover_completion.py tests/geometry/test_model_artifact_management.py tests/geometry/test_cache_identity.py tests/geometry/test_prompt_size_guard.py
   ```
