# IT Lab — brainstorm (parked, 2026-12-09)

Status: ideas only (spec 09 S47). Nothing is designed or agreed yet.

## The user's question

Laudon ch. 5 covers quantum computing, virtualization, edge computing, green
computing, Linux and open source, and AI in hardware, software and at the edge.
Could students set up simulated versions of these inside Quellis and *see them
work*, instead of only making decisions on a form?

## Principle

Each lab is a small sandbox, 10–15 minutes, undergraduate level:

1. **Build**: set something up with direct manipulation (drag VMs onto
   servers, place a box on a line, set a threshold).
2. **Run**: a short scripted scenario plays out in front of the student (a
   busy month-end, a machine overheating, a server failing).
3. **See**: measured results, such as utilisation, response time, kWh,
   downtime and cost. The same numbers then feed the sim (operating cost,
   uptime, the ESG score on the scorecard).

A lab's result is never told in advance (no outcome predictions). The student
sees it happen in the run.

## Candidate labs

| Lab | Laudon ch. 5 | What students build | What they see run | Feeds the sim |
|---|---|---|---|---|
| Server room | Virtualization; TCO | Drag workloads (ERP, CRM, file server, email) onto Dell PowerEdge hosts as virtual machines. Choose how many hosts and whether to cluster them | Utilisation rises from about 15% to about 70%, fewer boxes. Then a host fails: in a cluster the VMs move, otherwise they go down | Infrastructure cost, uptime, Systems-stay-up need (TC) |
| Cloud or own | Cloud (IaaS, PaaS, SaaS); on-demand computing | Move a VM to the cloud or keep it. Set autoscaling | Month-end close spike: an owned server slows down, the cloud scales up and the bill rises for a week | Cost per round, Finance close speed |
| Edge box on Line 2 | Edge computing; IoT | Put an edge box on the coating line (Priya's Line 2 message). Choose: send all data to the cloud, or process on the box. Set an alert rule (temperature above X) | Live sensor trace. Cloud round trip about 300 ms against edge about 10 ms. The overheat event is caught in time or missed | Downtime in Operations, Keep-equipment-running need |
| AI at the edge | AI hardware (GPUs, NPUs); AI and edge | Load a camera defect model onto the edge box. Set the confidence threshold with a slider | A batch of 1,000 cells: the false rejects against the missed defects move with the slider. A cost appears for each | Scrap cost, quality score |
| Green server room | Green computing | Replace old servers with energy-efficient ones, consolidate (from the server-room lab), raise the cooling set point, or choose a cloud region on renewables | Power draw, PUE, kWh and CO2 each round | Energy cost, ESG on the scorecard |
| Open source or licensed | Linux, open-source software | Choose the OS for new VMs: Windows Server (licence) or Linux (free, needs skills) | Five-year TCO, licence against support and skills. Linux without trained staff means slower fixes | Cost, skills (ties to Training) |
| Quantum pilot | Quantum computing | Too far from day-to-day for a lab. Better as a booster or news item: rent time on a cloud quantum service for battery-chemistry research | An uncertain, long-horizon payoff, a talking point about hype | Technology development only |
| AI assistant | AI software (generative AI) | Give reps a sales copilot. Choose what data it can see | Draft quotes are faster, but a wrong price appears if the data is poor (links to Leila's two-quotes problem) | Sales productivity, data quality |

## How it could sit in the platform

- A separate menu item, **IT Lab**. It's clearer than "IT Powerhouse+":
  Powerhouse is buying a one-off boost, the Lab is building and testing.
- Labs unlock when the matching item exists. For example, Edge needs
  machine-data capture (OP2), and the AI defect lab needs the edge box.
- An instructor switch: off for a short course, on for an advanced section.
- Start small: the **Server room** (virtualization plus green computing) and
  **Edge box on Line 2** (edge plus AI). Both have a story already in the
  Inbox (Dana's servers, Priya's Line 2).

## Open questions (later)

- Is a lab a decision for each round (it costs money and changes the sim), or
  a practice space with no cost?
- Are lab results individual or team-wide?
- How much of each run is scripted and how much is calculated?
