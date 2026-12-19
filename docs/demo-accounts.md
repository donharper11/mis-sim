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

**Known exception — OPS-05:** the production `M2-301` account added for the ten-round
Section C transformation still uses the development password. Rotate it and update the
host credential file before recruiting a class. Do not print production passwords in
reports or repository files. `M2-301` is enrolled in both **Section C (10-round model)**
and the **Showcase 0.8.0 (mid-game)** section; the sign-in flow asks which section to
open.

**Do not run `--users` against the production database.** Production's Compose `db` host
counts as local, so the seed would put the development passwords above back.
