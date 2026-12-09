# Hands-on pages: what a project team would touch (S54)

Rule: every decision page keeps its forms and one-line tables, and adds the
thing a real project team works with. It uses Quellis data and last quarter's
events, never a forecast. Reference pages that already do this: IT Lab
(LB-01 to LB-04), the application marketplace cards, the Quarter report replay.

Status on 2026-12-09: the AIDE frame is applied to all pages. Built: Applications
(vendor demos and fit-gap, S58) and IT infrastructure (live map and month-end
replay, S59) Rollout (go-live room, S60) Training
(calendar and sample lesson, S61) IT Powerhouse (programs as events,
S62) and Research (procure-to-pay process walk, S63; the other three processes
to follow).

| Page | Today (passive) | What a project team touches | Built from | Laudon |
|---|---|---|---|---|
| IT infrastructure | Module cards, item tables, 8-step wizard | **Live infrastructure map**: Quellis sites, server room, racks, network links, cloud services and the units they serve, drawn from the active setup. Swapping an item redraws the map at once; "Replay month-end" runs last quarter's load across it so the hot spots (server room, Line 2 link) show red. Purchase orders with delivery lead times; edge, virtualization and quantum items land in IT Lab as Pending | Active infrastructure, last quarter's month-end and outage events | ch. 5 |
| Applications | Unit tabs, product tables, marketplace cards | **Vendor demo and fit-gap**: open a product and click through a short demo of its main screen for that unit (Oracle Fusion invoice approval for FI, CRM quote for SM), filled with Quellis records. The demo replays the inbox problem it is meant to fix (Leila's double quote to Voltway). A fit-gap checklist ticks the unit's needs from Research against the product | Research needs, inbox M1–M6, product catalogue | ch. 2, 9 |
| Training | Programs table, 5-step wizard | **Training calendar and sample lesson**: the round's sessions on a calendar, with seats, each unit's people taken off the line, and their hours away. "Try a lesson" runs two minutes of the program the way a trainee gets it (a short how-to on the new system plus three questions); the score is the student's, not the unit's | Programs, rollout links, unit headcounts | ch. 1 (Table 1.3) |
| Rollout | Plans table, depth sliders | **Go-live runbook and hypercare queue**: the cutover as a step list on a clock (freeze Friday 18:00, migrate, smoke test, open Monday) that the team orders and assigns. After the round, the hypercare ticket queue replays the real tickets from last go-live (who called, what broke, how long it stayed open). The team also writes the go-live email to the units in the page | Rollout plan, training, last round's adoption events | ch. 1 (Table 1.3) |
| IT Powerhouse | Booster shop, purchases table | **Events on the firm calendar**: a bought booster becomes a dated event (town hall, champions network, data clean-up day) with invitations and replies by unit, then attendance and the follow-up note after the round | Boosters PB-01 to PB-08, units | ch. 1 (Table 1.3) |
| Research | Inbox, profiles, interviews (already partly active) | **Walk the floor**: a short shadowing visit per unit (Line 2 shift log, Finance month-end close checklist) where students spot the problem themselves before reading the interview | Unit profiles, events | ch. 2 |

Suggested order (most passive first, biggest teaching payoff): Applications,
IT infrastructure, Rollout, Training, IT Powerhouse, Research.


## Research: process walks (S63)

A problem seen on its own teaches little. Research now runs know the units →
the end-to-end process → walk the floor → interview. Four processes cover the
nine units: procure-to-pay (PR, IL, FI, OP; built), plan-to-produce (OP, TC),
order-to-cash (SM, OP, OL, FI; built, S64) and issue-to-resolve (SV, OP). Each process is one
JSON file in `processes/` (units, zones, steps with artefacts and spots, the
chain of consequences, and a `stage` script for the truck, forklifts and goods),
used by the 2D page now and by a 3D rendition later. `processes/scene.py`
draws each process's floor plan (`<id>-scene.svg`) and the moving parts
(`movers.json`). The page has a process picker; flags and checks are kept per
process.
