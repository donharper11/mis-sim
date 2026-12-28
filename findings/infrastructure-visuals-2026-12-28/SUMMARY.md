# IT Infrastructure — procedural 3D platform visuals upgrade (2026-12-28)

Review finding: platform visuals were under-using Three.js and read as grey/black boxes;
the three base hosting platforms looked alike, and data warehouse/data lake looked the
same. This release replaces generic chassis with custom procedural Three.js models and
themes for every live platform. No logos/trademarks and no data/rule changes.

## What changed (`frontend/src/studio/PlatformWorkbench3D.jsx`)

- **Base hosting servers now look and behave differently:**
  - **Public cloud** — open silver rack with stacked 1U cloud blades, blue LED strips,
    handles, stylised cloud puffs; tier adds lit blades.
  - **On-premises refresh** — classic graphite tower with steel bezel, drive caddies,
    cutaway CPU/RAM window, PSUs, vent grille and status LEDs; tier changes drives, CPUs,
    RAM and PSUs.
  - **Hybrid platform** — twin-stack rack: on-prem drives on the left, cloud blades on
    the right, glowing link bus between halves and dual status LEDs.
- **Shared platforms are now individually recognisable:**
  - Cloud warehouse → cobalt pallet-rack warehouse with shelves, neat structured blue
    data blocks, loading dock and pitched canopy.
  - Data lake → teal stone basin with three translucent water layers, concentric ripples,
    floating data droplets/buoys and three inflow channels from sensor towers (clearly
    different from the warehouse).
  - NoSQL store → scale-out arc of document/sensor nodes joined by an orange ring and
    node-link cables.
  - Big-data Hadoop platform → abstract distributed compute cluster of nodes linked by
    mesh paths with a cloud of golden/green data blocks (own visual; no Hadoop logo).
  - Integration platform → wide multi-port hub with multicoloured port matrix, data ring
    and arcing cross-connection cables.
  - Master data management → dark registry pedestal with floating golden master-record
    crystal, orbiting record rings and satellite record cubes.
  - Collaboration & email → blue appliance with message screen, floating chat bubbles,
    envelopes and comms mast.
  - Knowledge & content → violet library rack with multicoloured book spines, index
    crystal and search lens.
  - Edge box & sensor kit → rugged orange-bumpered edge unit with heat fins, dual
    antennas and cabled sensor pucks.
  - Supplier collaboration exchange → twin amber/teal gateway pylons, exchange arch,
    conveyor rollers and parcels crossing the bridge.
- **Visual language:** metallic/roughness materials, outlined edges, emissive LEDs,
  coloured rim/accent lights, soft gradient studio backdrop, floor plinth and lifecycle
  scan ring. Camera radius slightly widened (8.25) and switch/app rack moved inward so
  the spread-out models fit inside the canvas.
- **Add-on modules refined:** NIC with metal bracket and RJ45 ports, GPU with fan/blades,
  PLC relay controller with terminal screws, shield security module, dual-antenna
  wireless module; recessed bay sockets with indicator LEDs and metal bench mounts.

All visuals remain procedural geometry/materials created in code — no external images,
no brand logos, no changes to options, lead times, save contract or scoring.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_infrastructure_studio.py`: **8/8 passed** on the upgraded visuals, including
  3D canvas click-to-install, module levels, tier, provisioning lifecycle, persisted
  model_buy with add-ons/tier, reload/remove, responsive sweep at 1440/1280/1024/720 and
  WebGL fallback.
- `prove_cockpit_090.py`: 17 functional + 34 responsive/tab checks passed.
- Captured platform screenshots: hybrid (online), cloud, on-prem, data lake, warehouse,
  Hadoop cluster, MDM, collaboration.

## Evidence

- `studio-proof.log`, `studio-responsive.json`, `cockpit-regression-proof.log`
- `hybrid-online.png`, `cloud.png`, `onprem.png`, `lake.png`, `warehouse.png`,
  `hadoop_platform.png`, `mdm.png`, `collab.png`
- Blueprint: `design/19-it-infrastructure-studio.md` §8.
