# Admin `/api/image/extract` 500 — reproducer and correction proposal (for the accounts/admin owner)

**Status:** pre-existing, present on `main` `d482ae988` (`backend/app/main.py:1363`) and on WT3 (`main.py:1398`). Not fixed
in WT3: `main` carries another session's uncommitted accounts/admin work, and the right fix is an authorization decision.

**Reproducer:** `backend/tests/test_image_extract_role_gate.py` (offline, `ALLOW_LIVE_AI=0`):

| role | result |
|---|---|
| guest (no session) | 401 `session_required` |
| student | 503 `LIVE_AI_DISABLED` (emergency stop, as designed) |
| teacher | 503 `LIVE_AI_DISABLED` |
| admin | **500** — `ValueError: 'admin' is not a valid Role` (strict `xfail`; turns XPASS when fixed) |

**Root cause:** `_cong_luot_thu` does `role = AccountRole(user.role) if user else None`. `app.accounts.policy.Role` is the
closed *signup* enum (`student`, `teacher`); `admin` is server-owned (`manage_admin.py`, `router.py` compares
`user.role == "admin"` as a string in eight places). `entitlement_for(role)` itself only distinguishes "no role" (guest)
from "signed in".

**Proposal (smallest change that keeps today's semantics):** in `_cong_luot_thu`, treat any signed-in account as signed in
and let the existing quota/maintenance gate (`check_analyze_quota_and_maintenance`, which already exempts admins) decide:

```python
role = None
if auth is not None and auth.user_id is not None:
    user = session.get(AccountUser, auth.user_id)
    if user is not None:
        # admin is server-owned and outside the signup enum; entitlement only asks "signed in or guest"
        role = AccountRole(user.role) if user.role in AccountRole._value2member_map_ else AccountRole.STUDENT
```

Do **not** add `admin` to `Role` without auditing `resolve_signup_role`: that enum is also the allow-list for self-signup.
After the fix, remove the `xfail` marker (strict XPASS will point at it).
