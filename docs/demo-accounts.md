# Development demo accounts

These credentials are deterministic development seed values only. Run
`python -m app.seed.demo --cohort --users` against SQLite, localhost, loopback, or
the Compose `db` host. The seed refuses non-local database URLs. The disposable
transformation setup script (`frontend/scripts/setup_s5_section.py`) adds the Section C
ten-round cohort and the local `M2-301` account with the development student password.

| Role | Login | Password |
|---|---|---|
| Student | `M2-101` through `M2-108` | `StudentPass!2026` |
| Student | `M2-201` through `M2-208` | `StudentPass!2026` |
| Student (disposable Section C only) | `M2-301` | `StudentPass!2026` |
| Instructor | `m2.instructor.a@example.edu` | `InstructorPass!2026` |
| Instructor | `m2.instructor.b@example.edu` | `InstructorPass!2026` |
| Admin | `m2.admin@example.edu` | `AdminPass!2026` |

The values are never logged or returned by the API. Change or remove them before
using a shared environment.

## Production (https://mis-sim.camdani.com)

The passwords above **do not work for the original 19 production accounts**. Those 19
accounts were given random 14-character passwords on 2026-12-10. They are kept on the API
host only, in `~/.config/mis-sim/demo-passwords.tsv` (mode 600; columns: role, login,
password), and are not in git.

**OPS-05 — rotated 2026-12-20:** the production `M2-301` account no longer uses the
development password. Its new password is stored in the host credential file
(`~/.config/mis-sim/demo-passwords.tsv`, mode 600) and must not be placed in reports or the
repository. `M2-301` is enrolled in **Section C (10-round model)**, now the active
six-company pilot; the archived Showcase section is excluded from login choices. Instructor
Setup includes **Reset password**, which sets a student's password to their student ID for
this phase.

**Do not run `--users` against the production database.** Production's Compose `db` host
counts as local, so the seed would put the development passwords above back.
