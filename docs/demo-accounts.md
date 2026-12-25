# Development demo accounts

These credentials are deterministic development seed values only. Run
`python -m app.seed.demo --cohort --users` against SQLite, localhost, loopback, or
the Compose `db` host. The seed refuses non-local database URLs. The disposable
transformation setup script (`frontend/scripts/setup_s5_section.py`) adds the Section C
ten-round cohort and the local `M2-301` account with the development student password.
For 0.9.0 seeded demo runs, `backend/scripts/seed_demo_section_090.py` creates a fresh
section with one seeded demo student per opening-company team on a disposable database.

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
repository. `M2-301` is enrolled in **Section E (0.9.0 Latest)**, the active 0.9.0
demo/observation section at round 1 of 10; archived Sections C, S and D are excluded from
student login choices. Each section lists one active enrollment per student, so login goes
directly to Section E. Instructor Setup includes **Reset password**, which sets a student's
password to their student ID; student self-service password change is not offered by
design (decision 2026-12-25).

**Do not run `--users` against the production database.** Production's Compose `db` host
counts as local, so the seed would put the development passwords above back.
