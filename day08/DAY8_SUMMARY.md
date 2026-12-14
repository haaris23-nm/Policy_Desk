# Day 8 Summary — Identity: Passwords, Sessions & Roles (`Lab 8`)

## 1. Rebuilt `app/security.py` (`scripts.lab start 8`)
- Implemented `hash_password` and `verify_password` using `hashlib.scrypt` (`SCRYPT_N=2**14`, `SCRYPT_R=8`, `SCRYPT_P=1`), a `16`-byte random salt, and constant-time `hmac.compare_digest`.
- Implemented `authenticate(db, email, password, now)`:
  - Evaluates `_DUMMY_HASH` when an email is unknown so timing stays similar.
  - Returns the same `AuthError(LOGIN_FAILED)` for unknown email, wrong password, and locked accounts.
  - Locks an account for `15` minutes (`900` seconds) after `5` failed attempts (`account_locked` audit entry) and raises `AuthError` **after** the write transaction commits so the lockout state is saved.
- Implemented `issue_token` (HS256 JWT with `sub`, `iat`, `exp`), `user_from_token` (decodes token and reloads current `User` from SQLite via `repo.get_user`), and `require_role`.

## 2. Verification Results
- `python -m scripts.lab check 8` (`tests/test_security.py`) → **`5 passed in 3.61s`**
- `python -m pytest` (full suite with rebuilt `app/security.py`) → **`136 passed in 43.88s`**
- `ruff check .` → **`All checks passed!`**
- `ruff format --check .` → **`105 files already formatted`**
- `mypy` → **`Success: no issues found in 59 source files`**
- **Production-style sign-in check (`APP_ENV=prod`)**:
  - Valid user credentials → **`200`**, `Set-Cookie: session=<token>; HttpOnly; Max-Age=1800; Path=/; SameSite=strict; Secure`
  - Development password (`Demo-pass-123`) against production user → **`HTTP 401`**

## 3. Break It on Purpose (`tests/test_security.py`)
Changed `if correct and not locked:` to `if correct:` in `app/security.py` and ran `python -m pytest tests/test_security.py`:
- Exit code `1`: **`1 failed, 4 passed`** (`FAILED tests/test_security.py::test_account_locks_after_five_failures_then_opens`).
- Restored `day1/app/security.py` cleanly afterwards via `python -m scripts.lab restore 8`.

## 4. Drill Answers
1. **Bank support agent actions that need a second sign-in / step-up MFA step**:
   - Wire transfers / raising transfer or withdrawal limits
   - Changing a customer's phone number, email, MFA device, or mailing address
   - Freezing/unfreezing cards or accounts, resetting credentials, or viewing unmasked full card/government ID numbers
   - Exporting bulk customer records or changing agent/admin roles
2. **What happens to a signed token if the user is removed? (Trace in `user_from_token`)**:
   - Even if the JWT signature is valid and `exp` has not passed, `user_from_token(db, token, secret)` decodes `claims["sub"]`, opens `db.session()`, and calls `user = repo.get_user(conn, claims["sub"])`.
   - Because the user row was deleted, `repo.get_user` returns `None`, so `if user is None:` immediately raises `AuthError("Please sign in again.")` (`HTTP 401`). Access ends on the very next request rather than waiting up to `30` minutes for JWT expiry.
