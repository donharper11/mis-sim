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

## LB-02 Edge box on Line 2 (design)

- **Bought on IT infrastructure:** machine-data capture (OP2) plus an
  industrial edge PC on the coating line. Story: Priya's Line 2 message.
- **Set up:**
  - wire the sensors (temperature, vibration, current) to the box;
  - choose where the processing runs, on the box or in the cloud;
  - write alert rules (if temperature is above X for Y seconds, then alert,
    slow the line or stop it);
  - set the data kept: all of it, one-minute summaries, or alerts only.
- **Real feel:** live sensor traces scrolling; a latency readout (edge about
  10 ms, cloud about 300 ms with a jitter trace); the bandwidth and cloud
  bill for sending everything against summaries only.
- **Test:** replay last quarter's three overheats and a normal week. The run
  shows when each alert fired against when the machine failed, and how many
  false stops the rules caused on normal days.
- **Deploy effect:** Operations downtime and the "Keep equipment running"
  need. This lab unlocks LB-03.

## LB-03 Defect detection at the edge (design: AI hardware and software)

- **Set up:**
  - choose the model size (small on the edge PC's CPU, large on an added GPU
    or NPU card): accuracy against speed;
  - check that it keeps up with the line (cells per second);
  - set the confidence threshold.
- **Real feel:** a stream of cell images, each with the model's verdict and a
  confidence score; the threshold slider moves the confusion matrix live
  (good cells rejected against defects missed), each priced.
  - A small real model is possible (TensorFlow.js on synthetic images), or
    scripted results.
- **Optional:** "retrain with 500 labelled images". Accuracy improves, which
  shows that data quality drives AI.
- **Deploy effect:** scrap cost and the quality score.

## LB-04 Quantum chemistry pilot (design: the "quantum leap")

- **Story:** Technology development wants a new cathode chemistry. There are
  about a million candidate mixtures to screen.
- **Set up:**
  - pick a cloud quantum service;
  - choose the qubits and shots;
  - run the same search two ways.
- **The leap, shown live:**
  - the classical search ticks through candidates one by one (on average
    N/2 = 500,000 checks);
  - Grover's search finds the marked candidate in about √N ≈ 1,000 steps;
  - a real small simulation (10–12 qubits) animates the probability bars
    rising on the answer;
  - then the honest catch: noise. With too many steps or too few shots the
    answer smears. This shows why quantum is a pilot, not production.
- **Deploy effect:** small and long-term. A chance of a breakthrough event in
  later rounds (better cell cost or energy density), never guaranteed. A
  talking point about hype against value.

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
