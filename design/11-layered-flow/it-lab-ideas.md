# IT Lab — design notes (2026-12-09)

Status: the virtualization lab is prototyped (`mockups/p0-layered/project/Lab.dc.html`).
The other labs are designs only. Spec 09 S47–S48.

## Purpose

Students implement Laudon ch. 5 technologies inside Quellis, not just tick a
box. The lab is the infrastructure layer made hands-on. The aim is the real
feel: spinning up a server, watching it boot, typing a command and seeing the
CPU and memory you gave it.

## Lifecycle (user, 2026-12-09)

Bought on IT infrastructure → **Pending** (no effect, not tracked) → **In lab**
(being set up) → **Tested** (a replay run since the last change) →
**Deployed** (has an effect from when the round closes).

- The cost is paid when the item is bought. A pending item costs money and
  does nothing: an undeployed investment, which is itself a lesson.
- The engine uses the student's **configuration**, not only the purchase. Two
  teams that buy the same thing can get different results.
- The test run **replays real events from last quarter** on the student's
  setup. It never forecasts the next round, which keeps the no-predictions
  rule (S41).
- Any change after a test clears "Tested".

## How the real feel is achieved (all in the browser, no real servers)

- **Simulated consoles.** Boot logs and a command line that answers from the
  student's own settings (`nproc` shows the vCPUs they chose; `free -h` shows
  their memory; `systemctl status mssql-server` shows the service they
  installed). Cheap, safe, and identical for every student.
- **Live traces.** Sensor and CPU charts drawn from scripted event data.
- **Real computation where it is small.** A real state-vector simulation of a
  few qubits (Grover search runs in milliseconds in JavaScript). A real small
  model can run in the browser (TensorFlow.js or ONNX) for defect detection
  on synthetic cell images.
- **Option for later:** v86, an x86 emulator in JavaScript, can boot a real
  tiny Linux in the browser. It's worth a spike, but simulated consoles are
  enough for undergraduates.
- **Not recommended:** real VMs or containers per student on a server (cost,
  security, support).

## LB-01 Server virtualization (prototyped)

- **Hosts:** two Dell PowerEdge R760 hosts (32 cores, 256 GB, 4 TB each)
  running Microsoft Hyper-V, with capacity meters.
- **Create a VM:**
  - name;
  - image: Windows Server 2022 Datacenter (licence per host), Ubuntu Server
    24.04 LTS (free), or Red Hat Enterprise Linux 9 (subscription);
  - the workload it will run;
  - vCPU, memory and disk sliders, showing the room left on the host;
  - host and network (Office LAN or Plant network).
  - Rules: Exchange needs Windows. A VM can't exceed the room left on its host.
- **Four workloads to move off the old servers:**
  - Accounting database (SQL Server);
  - Email (Exchange);
  - File server;
  - Intranet.
  - Each card shows today's server (cores, GB, disk used), so sizing is a
    judgment, not a guess.
- **Power on:** the boot log streams in a console window. The command line
  answers from the VM's settings: Linux commands (`uname`, `nproc`, `free`,
  `df`, `ip a`, `uptime`, `top`, `systemctl status`) and Windows commands
  (`systeminfo`, `ipconfig`, `Get-Service`, `Get-Volume`).
- **Desktop view (S49):** each VM's connection window has Desktop and
  Terminal tabs.
  - **Windows Server:** a lock screen (click to sign in), then a desktop with
    a taskbar, a Start menu and desktop icons. The windows are Server Manager
    (name, domain, IP, OS, processors, memory, disk, host, role running), File
    Explorer (C: drive used and free), Task Manager (a live CPU graph, one bar
    for each vCPU, memory in use) and PowerShell (opens the terminal).
  - **Ubuntu Desktop 24.04** (a new image, for staff PCs and testing): a top
    bar and a dock. The windows are Files, System Monitor (live CPU history,
    one bar for each vCPU, memory) and Settings › About; Terminal opens the
    terminal.
  - **Ubuntu Server and RHEL:** "This server has no desktop". Most servers run
    without one, and administrators manage them from the command line.
  - **macOS:** shown but blocked, because Apple's licence allows macOS virtual
    machines only on Apple hardware.
  - A desktop needs at least 4 GB of memory and about 14 GB more disk.
  - Every value comes from the VM's own settings.
  - The look is our own (no vendor logos or wallpapers).
- **High availability switch:** a failover cluster.
- **Test (a replay of last quarter):**
  - **Month-end close:** peak CPU, memory and disk for each VM. A VM that's
    too small queues or runs short of memory; a disk without headroom fills up.
  - **Host power-supply failure:** with HA on and room on the other host, the
    VMs restart in about 5 minutes. Otherwise they stay down for about 6.5
    hours.
- **Deploy checklist:** every workload has a VM, every one is running, and a
  test has been run since the last change.
- **Licences per round:** shown live. Windows is charged per host, RHEL per
  VM, Ubuntu is free. This is the Linux and open-source TCO lesson.
- **Effect when deployed (for the engine spec):**
  - the old servers are switched off: fewer machines, lower energy and support
    cost;
  - uptime depends on HA and room left on the hosts;
  - month-end performance depends on sizing;
  - this feeds the Technology development need "Systems stay up and
    supported" and the infrastructure readiness behind the platform boost.

## LB-02 Edge box on Line 2 (prototyped, S50)

- **Live line.** Coating machine C-2 runs on screen: the rolls turn, the belt
  moves, and the three oven zones glow with their live temperature.
- **Three sensors** sit on the machine with live readings:
  - temperature, oven zone 3 (°C);
  - vibration, drive motor (mm/s);
  - motor current (A).
  - Click a sensor to wire it to the edge box (a Siemens SIMATIC IPC127E,
    HW-034).
- **The edge box is alive:**
  - LEDs for PWR, RUN (blinks), NET and ALM (lights when a rule triggers);
  - its ports fill as sensors are wired;
  - CPU load rises when it analyses vibration locally;
  - a scrolling log of readings, flagging any reading over a rule's limit.
- **Where alerts are decided:**
  - on the edge box: a live latency trace of about 6–14 ms;
  - in the cloud: about 180–420 ms, with spikes.
  - Cloud decisions need every raw reading sent.
- **Data sent to the cloud:** everything raw, one-minute summaries, or alerts
  only. Shown live: GB a month, the share of the plant's 10 Mbps link, and the
  cloud charges per round. Raw vibration (a 25.6 kHz waveform) is about 390 GB
  a month and 12% of the link; this is the core argument for edge computing.
- **Alert rules:** one per wired sensor. Each has a threshold slider, a
  "for at least" duration slider, and an action (alert the supervisor, slow
  the line, stop the line). A live 60-second temperature trace shows the rule
  as a dashed line.
- **Test (a replay of last quarter):**
  - **A, Jul 14: heater controller fault.** Temperature climbs for 15 minutes;
    the machine fails at 95 °C.
  - **B, Aug 3: drive bearing wear.** Vibration rises over three days to 8
    mm/s and the motor seizes. Only a vibration sensor sees it.
  - **C, Sep 21: coolant pump failure.** Temperature shoots up in about a
    minute, and the plant internet link was down in a storm, so cloud
    processing misses it.
  - **Normal week:** busy days run hotter (peaks of 80–84 °C for 20 minutes),
    vibration peaks at 3–4.2, and current spikes at start-up (30–34 A for 20
    s). These are false alarms if the rules are too tight.
  - Reaction times: stop 0 s, slow 60 s (for a bearing, it needs an hour's
    notice to plan a stop), supervisor 4 minutes.
  - Each event can be replayed as an animated chart, with markers for "Rule
    fired", "Line stopped safely" or "Machine failed".
  - The results table shows the outcome and the downtime. Failed downtimes:
    6 h 10 min, 9 h 30 min, 7 h 45 min. Caught downtimes: 35 min, 1 h 20 min,
    40 min. False stops cost 40 minutes each, a slowdown 15 minutes.
- **Trade-offs students discover (checked by script):**
  - **The default rule** (90 °C for 1 minute, alert the supervisor) is too
    late for A, misses C, and sees nothing of B.
  - **84 °C, immediately, stop the line, plus vibration at 5 to slow:**
    catches all three with no false alarms.
  - **80 °C plus a current rule at 25 A:** catches the failures but makes 13
    false alarms and loses 240 minutes.
  - **Cloud processing:** misses C because the link was down.
- **Deploy:** needs at least one sensor wired and a test since the last
  change. Line 2 runs with these rules from the next round, and real events
  then play out against them. This is what unlocks LB-03.

## LB-03 Defect detection at the edge (prototyped, S51)

- **Camera stream.** Camera 1 at the end of Line 2 shows last week's images
  in slow motion. Each cell is drawn with its defect, if it has one:
  scratch, dent, coating void, contamination speck, or a misaligned tab.
  - Under each cell: the model's verdict and defect score with a bar, plus
    the inspector's true label.
  - A box marks what the model thinks it saw: red when the reject is right,
    amber when a good cell is rejected.
  - "Pass · missed" shows a defect the model let through.
  - "Not checked" marks cells the model was too slow to look at.
- **Model:** Small (4 MB), Medium (40 MB) or Large (300 MB).
- **Runs on:**
  - the edge PC's CPU: no extra cost, 15 W;
  - an NPU card (Hailo-8): +$0.006M, about 8 W;
  - a GPU card (NVIDIA RTX A2000): +$0.02M, 70 W.
- **Speed against the line (12 cells a second):**

  | Model | CPU | NPU card | GPU card |
  |---|---|---|---|
  | Small | 14 | 120 | 200 |
  | Medium | 4 | 40 | 90 |
  | Large | 0.8 | 11 | 30 |

  Too slow means some cells pass unchecked. Shown live: speed, load and
  power.
- **Training data:**
  - The model was trained on 2,000 vendor images from other factories.
  - Inspectors can label Line 2 images, 500 at a time, up to 2,000 a round.
    A log shows each image being labelled.
  - "Retrain the model" runs 10 epochs on the edge box, with the loss and
    validation accuracy scrolling.
  - Line 2 data mainly fixes contamination specks, the defect the vendor
    model handles worst.
- **Confidence threshold slider:** the histogram of defect scores for 10,000
  labelled cells (good against defective, each scaled to its own peak) with
  the threshold line. A live confusion matrix shows passed, good cells
  scrapped, defects missed and caught. Cost: $14 for each good cell scrapped
  and about $900 for each missed defect.
- **Score model (first guesses):**
  - quality q = 0.55, 0.75 or 0.85 by model size, plus 0.08 ×
    (1 − e^(−Line 2 images / 1000));
  - good cells score about N(0.5 − 0.4q, 0.22 − 0.12q);
  - defects score about N(0.5 + 0.4q + offset), with offsets: speck −0.2
    (shrinks with Line 2 data), dent and void +0.05, tab +0.1;
  - 3% of cells are defective.
- **Results checked by script (threshold 0.5):**

  | Setup | Defects caught | Good cells scrapped | Missed |
  |---|---|---|---|
  | Small on CPU | 273 of 303 | 736 | 30 |
  | Large on CPU | — | — | 93% of cells unchecked |
  | Large on GPU | 297 of 303 | 7 | 6 |
  | Medium on NPU | 292 of 303 | 81 | 11, mostly specks |
  | Medium on NPU, retrained with 2,000 Line 2 images | 302 of 303 | 22 | 1 |

  The threshold is the trade-off: 0.3 gives 1,106 scrapped and 0 missed;
  0.7 gives 0 scrapped and 42 missed.
- **Test:** last quarter's hand audit of 10,000 cells. A table shows each
  defect type: in the audit, caught (%), missed. A gallery shows the model's
  mistakes (missed defects and good cells scrapped).
- **Deploy:** needs LB-02 deployed, because the model runs on the edge box.
  It also needs a test since the last change and no labelling or training
  running.

## LB-04 Quantum chemistry pilot (prototyped, S52)

- **Story:** Technology development is screening candidate cathode mixtures,
  and one of them is the answer. The lab runs a **real state-vector
  simulation** of Grover's search in the browser: 4–10 qubits, 16–1,024
  candidates, amplitudes, oracle and diffusion steps.
- **Set up:**
  - qubits slider: each qubit doubles the candidates;
  - Grover steps slider: the best is about π/4 × √N, and more is *worse*;
  - machine: a perfect simulator, today's hardware (error of 0.006 × qubits
    per step, 2% readout error), or older hardware (0.02 × qubits per step,
    5% readout error).
- **Circuit diagram:** one wire per qubit, H gates, oracle and diffusion
  blocks (the first three drawn, then "… k steps in all"), and measurement.
- **The race:**
  - a normal computer checks one candidate per step, shown as a grid that
    greys out as it is checked;
  - a quantum grid brightens on the answer step by step;
  - a chart of the answer's chance after each step shows the peak and the
    overshoot. Ten qubits: 99.9% at 25 steps, 2% at 52.
- **Measure:** 10–1,000 shots sampled from the state, with the top five
  results. Measuring collapses the state.
- **The quantum leap table** (average steps, normal against Grover):
  - 1,024 candidates: 512 against 25;
  - 1 million: 500,000 against 785 (637× fewer);
  - 1 billion: 20,132× fewer;
  - 1 trillion: 636,620× fewer.
- **The honest note:** searching a list is a teaching example. The expected
  value in battery research is simulating molecules, and that is years away.
- **Test: submit the circuit to a cloud service.** All three have
  illustrative prices and noise:
  - IBM Quantum: about $1.60 a second, medium noise;
  - Amazon Braket: $0.30 a job plus $0.03 a shot, lower noise;
  - Azure Quantum: about $1.20 a shot, lowest noise.
  - A job log shows submission, transpiling with circuit depth, the queue
    position counting down, running, and the result.
  - A jobs table: ID, service, qubits, steps, shots, most frequent result,
    answer in shots, found it?, cost.
  - Checked: 10 qubits, 25 steps, 100 shots finds the answer on IBM (18 of
    100 shots, $7) and on Azure (50 of 100, $120).
- **Deploy:** needs at least one cloud job. Technology development runs the
  pilot for two rounds, with an uncertain, long-term payoff (an occasional
  breakthrough event, never guaranteed). This is the talking point about hype
  against value.

## Further labs (later)

- **Cloud or own:** move a VM to the cloud, set autoscaling, and replay
  month-end: owned capacity queues, the cloud scales and the bill spikes.
  (IaaS, PaaS, SaaS; on-demand computing.)
- **Green server room:** power draw, PUE, kWh and CO2. Levers: consolidate
  (from LB-01), energy-efficient hosts, cooling set point, a cloud region on
  renewables. Feeds ESG on the scorecard.
- **AI sales copilot (generative AI):** reps draft quotes with it. It's
  faster, but wrong prices appear when the customer data is poor (Leila's
  two-quotes problem).

## Open questions

- Does every team get every lab, or only those who buy the item? (Current
  design: only if bought.)
- Does an instructor switch turn the IT Lab off for short courses?
- How far does a deployed lab's configuration change the engine? Rule IDs go
  in design/12.
