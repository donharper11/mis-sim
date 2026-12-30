# W14K · Operational and strategic weights

Keep W14J for now. The larger gaps mainly come from weakening mismatched investments. Increasing the strategic share did not raise the customer package's own cumulative index.

| Operational / strategic | Cost, manufacturing | Cost, service | Plant lead | Intimacy, manufacturing | Intimacy, service | Service lead |
|---|---:|---:|---:|---:|---:|---:|
| 50 / 50 | 53.070 | 51.517 | 1.553 | 52.693 | 52.754 | 0.061 |
| 40 / 60 | 53.066 | 51.370 | 1.696 | 52.529 | 52.642 | 0.112 |
| 30 / 70 | 53.076 | 51.093 | 1.983 | 52.353 | 52.530 | 0.177 |

Manufacturing wins all six cost comparisons under every split. Service wins three, four and four intimacy comparisons respectively. Removing the R8 connector delay for the service firm raises those counts to four, five and six. Even with that connection working, service falls from 53.176 to 53.105. The shares address a different question from the size of the available commercial benefit.

## Experimental assumption

Each specialist capability uses twice its adopted contribution multiplied by the operational share plus the strategic share times the W14J match rate. The maximum remains twice adopted use, capped at full capability. At 50/50 this reproduces W14J. A perfect match stays constant. A rate below one loses effective use as the strategic share grows. Products without objective weights retain their ordinary use. The split applies across firms and affects strategic account coverage, with existing pricing limits. Other upstream fit, adoption and market rules remain active.

Production execution reaches full fit. Salesforce reaches 0.30 / 0.35 because the combined intimacy strategy assigns greater weight to supply than to customers. Its effective multiplier drops from 1.857 to 1.800. During a connection delay the rate falls to zero and the multiplier drops from 1.0 to 0.6. This is why a higher strategic share can hurt a customer-focused team even with an appropriate application.

## Scope and checks

Six companies, nine scenarios, ten scored rounds, three splits. Same inherited year, rival decisions and schedule. All 540 control records matched the W14J export on every existing field. The [summary](w14k-summary.csv) includes individual firm scores, income and operating measures. A single event schedule cannot establish robustness across market conditions.

From backend run `python3 -m scripts.w14k_weights > ~/projects/MIS-Sim-W14K-rounds.csv`. The experimental overrides are confined to replay workers. No production rule or grade changes.

Next isolate customer and supplier priorities within the combined strategy. Test customer-focused decisions against supplier-focused decisions and check the resulting margin and retained business. Keep the value of ordinary capabilities fixed when testing the size of additional strategic returns.
