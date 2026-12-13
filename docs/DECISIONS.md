# Architectural Decisions

Log any deviation from the Free-Tier Build Spec (v2) here.

## Phase 1
- **Python version**: Local environment has Python 3.14, CI/Docker target Python 3.12+. Code uses standard Python 3.12+ compatible typing and libraries.
- **Password hashing**: Using `pwdlib[argon2]` (Argon2id) for password hashing.
