# W14I · How much does a match matter?

Diagnostic only. The [W14H](w14h-operating-returns.md) baseline uses a shared objective multiplier and an application family fit. For a perfectly aligned objective the multiplier is 1.12 × (0.8 + 0.4 × family fit), capped at 1.25. Both MES under cost leadership and Salesforce under intimacy hit that cap. The competitive multiplier in competition.py skips the option-specific objective_fit used in the separate objectives.py path.

Each column below compares two investments under **one strategy**. Positive means the expected package wins. The scores are ten-round averages across six firms. The CRM package includes knowledge management and collaboration.

| Experiment | Cost leadership, plant less CRM | Intimacy, CRM less plant |
|---|---:|---:|
| W14H | +0.793 | −0.327 |
| Double family fit slope around 50% | +0.820 | −0.217 |
| Raise cap to 1.60 | +0.865 | −0.316 |
| Both changes | +1.147 | −0.130 |
| Apply application objective weights | +0.941 | −0.191 |
| Apply twice those weights | +1.085 | −0.039 |

The five tests used six portfolios and strategies in each of six seats for 1,800 focal closes. Rival decisions, opening history, market rules and score weights stayed fixed. Each candidate rule applied to every firm. The [seat results](w14i-seats.csv) include cumulative points, total net income in millions and R6–10 averages for capabilities, service and margin.

The weight test uses 0.6 + 0.8 × fit. Tests 1 and 2 instead multiply the original capped offer by 1 + strength × the highest product of application and strategy fit for the same selected objective. Skip during strategy or objective disruption. The strength is 1 or 2. Siemens MES and Salesforce each have 0.14 for the respective objective. Effective capability remains subject to adoption and the engine's normal limits.

At strength 2, intimacy with service scores 52.634 against 52.674 with plant. Service wins three firms. Its net income averages $9.98M against $11.86M with plant. The match matters more but still produces no clear service advantage. The comparison uses one schedule including the R8 integration delay. No candidate has been enabled.
