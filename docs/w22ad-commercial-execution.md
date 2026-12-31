# W22A–D commercial execution and calibration

**Keep this version in the research pilot.** Only two of four strategies clear the original test. The decisions now leave better evidence of what changed in the business. The evidence also shows why greater profit can come with a lower performance index.

## Design and scope

The new setting `commercial_execution_v1` requires joint planning and its predecessors. It is pinned at handover and excluded from inherited quarters and normal instructor starts. Existing sessions retain their rules. The choice of niche and the staged rollout remain pilot engine commands. Score Evidence shows the segment results in the planning section for the pilot. The FCLI formula, perspective weights, KPI weights and scoring thresholds are unchanged.

### A. Service evidence and CRM audit

The prior satisfaction estimate used a global delivery rate and applied service recovery to the entire shortfall, including missing goods. The renewal process already excluded missing goods from remedies. Both now use the same cohort of assessed new orders, including previously pending shipments once their result is known. Standard handling addresses late or damaged volume first. Representatives can resolve the remainder subject to training, redesigned work, capacity and authority. Unshipped units stay unresolved. With no assessments, modeled experience defaults to 80%.

NPS models advocacy from satisfied volume. Churn still models switching using segment exposure, with a floor and cap. Both reflect the same underlying service outcome. The repeat market separately uses buyer decisions and a finite repeat pool. Subsequent service pricing uses the two closed experience records, so it can lag an operational change. Negotiated pricing and paid priority service remain distinct, subject to price ceilings and service costs. There is no independent customer survey. The overlap in NPS and churn is explicit and remains a scoring design question.

Adding Salesforce to ERP, BI and integration produced the changes below over ten rounds, averaged across six firms. NPS and churn columns are weighted contributions to the overall index. Other measures explain the balance.

| Strategy | W22 index gain | New gain | NPS | Churn | Net income change |
|---|---:|---:|---:|---:|---:|
| Cost Leadership | +0.395 | +0.298 | +0.180 | +0.097 | −$0.459M |
| Differentiation | +2.227 | +1.904 | +0.649 | +0.479 | +$1.108M |
| Customer Intimacy | +4.612 | +4.032 | +1.457 | +1.052 | +$3.707M |
| Focus | +2.163 | +1.576 | +0.564 | +0.401 | +$0.697M |

The CRM gain narrows in every strategy. Absolute scores can still rise because the measured order cohort and the response of competitors also change. Under Customer Intimacy, NPS and churn together explain 2.509 of the 4.032 points.

### B. Product development and commercial launch

Under Differentiation with Innovation, a connected knowledge service and plant plan can review a fraction of each segment's previous kept shipments. Design progress accumulates up to 100% of the portfolio. A release uses prior progress, present operating coverage and verified quality. Staging limits initial release to the trial segment. This models a single design cycle per segment using existing staff and application costs. There is no separate R&D budget or catalogue of new products.

A release closes part of the buyer's innovation gap and can use the unearned innovation allowance after quality pricing, subject to the quote ceiling. Sales, costs and collections follow ordinary orders. In 120 segment-quarter offers with releases, 72 had room for an innovation premium. Removing only the release effect showed that enabling it generated $3.444M more revenue and $0.564M more net income per firm, but lowered ten-round fill by 1.36 percentage points and on-time performance by 1.68 points. The cumulative index fell 0.503. This is evidence of supply and delivery pressure.

### C. Focus and renewal capacity

A small pilot adjustment to cancellation probabilities left every renewal decision unchanged and was discarded. The implemented rule allocates a portion of the existing repeat-market volume to positive-contribution customers in the declared segment. The portion depends on trained SCM usage, process authority, connectivity and demonstrated delivery. The renewal desk selects whole orders by prior customer contribution per ordered unit using the assessed order's close. The remainder follows tenure. Buyers can still leave. No additional demand is created.

Segment market share uses new orders divided by potential demand. Renewal rate uses renewed units divided by offered units, with no rate shown if no units were offered. Segment contribution subtracts materials, flex, account service and allocated production run costs from invoiced sales net of credits. Run cost is allocated by shipped volume. Unallocated costs in a zero-shipment quarter stay at company level. Contribution excludes shared costs and is not segment net income.

In rounds 5–10, prepared SCM earned $8.532M of Premium ESS contribution per firm, 12.15% mean penetration and 82.41% volume-weighted renewals. With redesign and authority removed these were $7.465M, 10.80% and 77.40%. MES still produced higher target contribution ($10.502M). The original supplier and production constraints apply across segments.

### D. Forecast choice

The eligible BI and plant team compares the ordinary forecast with a seasonal change model over up to four completed quarters. The candidate applies last year's quarter-to-quarter change to current orders with a floor of zero. The blend weight is team coverage times the fraction by which the candidate reduced total absolute error. Ties, poorer performance or zero base error keep the base forecast. The prior seasonal approach remains the fallback before a comparison is possible. Incomplete feeds defer adjustment. A close commits the next plan before new demand is known. Replays reconstruct the choices. Improved Decision Making, staff, deployed source, host, data link and plant authority still constrain the workflow.

The new forecast rule in isolation improved ten-round forecast accuracy by 0.07 to 0.59 percentage points and the index by 0.04 to 0.14 points. The BI and specialist interaction above the sum of their standalone gains was −0.012 for Cost Leadership, +0.102 for Differentiation, +0.420 for Customer Intimacy and −0.242 for Focus. An extra application does not guarantee a return.

## Decision review

Same portfolios, six positions, ten scored rounds and competitor schedules as the [W22 review](w22-calibration-review.md). That includes 342 focal histories and 72 histories against prepared rivals. Another 60 controls isolate changes. The CRM service comparison enables A alone against W22. B, C and D each remove one mechanism from the full pilot. These are deterministic scenarios. The goal remains a mean lead of at least three cumulative points and wins in five of six positions for each predefined pair, with the four intended scores within one point.

| Strategy and comparison | Intended | Alternative | Gap | Wins | Gap with prepared rivals | Redesign and authority | 80% vs 10% training |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cost Leadership, MES vs CRM | 54.426 | 50.965 | +3.461 | 6/6 | +3.288 | +2.844 | +3.824 |
| Differentiation, Knowledge vs SCM | 52.141 | 52.043 | +0.098 | 3/6 | −0.996 | −0.711 | +0.648 |
| Customer Intimacy, CRM vs MES | 55.368 | 52.093 | +3.275 | 6/6 | +2.873 | +2.520 | +3.162 |
| Focus, SCM vs Knowledge | 52.825 | 52.679 | +0.146 | 3/6 | +0.229 | +0.253 | +1.292 |

Only the two strongest intended strategies are within one point of one another (0.942). All four span 3.227. The paired leads are smaller than in W22. CRM remains the leading single specialist for Differentiation and Focus. Compare all four choices in [the matrix](w22ad-strategy-matrix.csv).

**Next experiment.** Test demand commitments against available capacity before changing score weights. Under Differentiation the margin and revenue growth gains over SCM add 1.172 index points, while supplier fill, forecast accuracy and on-time delivery consume 1.056 points before customer measures. Test a launch limited by confirmed supply and available dispatch slots. For Focus test which segments the six firms can profitably serve given their inherited reach. The priority rule alone lifted pooled target renewals from 81.12% to 82.41% and target contribution by $7,540 per firm, yet company net income fell $7,070 and the index slipped 0.021 points. Selecting Premium ESS for every firm may be a poor strategy. Compare it against other segments before prescribing a winning application.

## Reproduction

Run from the backend directory with the existing W22 raw files present.

```sh
python3 -m scripts.w22_commercial
python3 -m scripts.w22_isolate
python3 -m scripts.w22_workbook ../docs/MIS-Sim-W22AD.xlsx --commercial
```

The [workbook](MIS-Sim-W22AD.xlsx) includes strategy, firm, KPI, CRM, segment, operating and control tables. The w22ad CSV files preserve the underlying results. In the raw files volume is in thousandths of a unit, financial values in millions of dollars and rates in fractions. The controls file reports enabled minus disabled, with totals for money and volume and means for quarterly measures. Ten-round scores reconcile to quarterly FCLI means and the focal KPI contributions are checked against the 21 measures. The historical W22 files remain unchanged.
