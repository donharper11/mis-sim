# W14A · Training and application use

New enterprise sections started through the instructor flow use the trained_use_v1 setting. Existing sections retain their original rules. Checkpoints reject a change of scoring model during play. The instructor comparison group identifies the new measure.

## What students see

Workspace shows basic training reach, the trained share of inactive application licences, active products, licence training, departmental adoption and the scored estimate. Basic reach assumes overlapping audiences within each department. Inactive licences include purchased applications waiting for installation, a tested migration or activation, and applications no longer in use. An absent denominator displays as N/A. The training measure in Dashboard → View score evidence → Employee training explains each department's contribution.

## Scoring

K19 retains 20% of Learning and Growth, or five of the 100 points each round. For every department served by a deployed application or activated service, multiply the trained share of its licences by the smaller of the licensed share and modeled department adoption. Use the higher of rollout and later product training, allowing for training effectiveness. An announcement alone contributes zero. Average the application results within each department, then weight departments by their system user counts. Departments without active applications contribute zero. This keeps overlapping audiences from counting twice. Hosts and basic tools earn no direct training credit.

For example, a department with 40 users, one live application, 75% licence coverage, 80% of licences trained and 50% adoption contributes 16 user equivalents. A second app with zero training halves this contribution if adoption stays constant. The estimate uses the department's adoption for each application and assumes the trained fraction applies equally to active users. Individual proficiency, staff turnover within a training cohort and application-specific usage logs are not measured. Training can also affect adoption and business outcomes through the existing simulation.

## Matched experiments

Compare [original](w14-summary.csv) and [revised](w14a-summary.csv) results using the [W14 experiment design](w14-diagnostics.md). The data cover 48 cases, six companies and ten scored quarters. Only the Learning and Growth training contribution changed in these replays. All recorded financial and operating outputs were unchanged between scoring models for the same decisions.

| Mean ten-round index | Original | Revised |
|---|---:|---:|
| No new purchases | 43.64 | 43.64 |
| Email training alone | 48.64 | 43.64 |
| ERP and integration without CRM | 45.64 | 44.31 |
| CRM tested but never deployed | 46.12 | 44.15 |
| CRM deployed after mapping correction | 48.64 | 46.80 |
| Reference ERP, CRM and integration deployment | 49.27 | 47.47 |
| Reference plus email training | 51.49 | 47.47 |

The inactive CRM earns no K19 credit. Kestrel's overall score still rises by about 0.03 when purchasing and testing versus omitting CRM, through other perspectives. The five other firms score lower. The student Training picker already excludes new inherited-system training selections. The email experiment checks an engine command and compatibility with saved decisions.

Reproduce from backend using the following commands. Omitting W14_TRAINED_USE reproduces the original W14 rules.

```sh
W14_TRAINED_USE=1 python -m scripts.w14_diagnostics > rounds.csv
python -m scripts.w14_summary < rounds.csv > summary.csv
```
