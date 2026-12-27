# AI coach: 0.9 Stakeholder interviews removed (2026-12-27)

## Decision

Per instructor decision, **Stakeholder interviews** is removed from the 0.9 student view.
0.8 sections keep their Inbox-era Stakeholder interviews; the backend persona roster and
endpoint remain available for future firm-specific signals.

## Changes

- `frontend/src/pages/Coach.jsx`
  - Shows the **Textbook coach** only when `transformation.inbox.requests_hidden` is true
    (0.9.0). The tab bar and Stakeholder interviews panel are hidden and the intro copy no
    longer mentions interviews.
  - 0.8 sections (`requests_hidden: false`) keep the two-tab Textbook coach / Stakeholder
    interviews experience unchanged.
- Sidebar labels:
  - 0.9 shows **AI coach** in both `DesignShell` and the injected embedded `.dc.html` nav.
  - 0.8 keeps **AI coach & interviews**.
- Proof: `prove_cockpit_090.py` confirms the embedded nav link is **AI coach**, the Coach
  page has no Stakeholder interviews tab/text, and the Textbook coach form is present.
- Backend unchanged from `956de03`: the 0.9 payload still carries the authored persona
  roster (with no active Inbox requests) for future use.

## Verification

- `npm run lint` and `npm run build` passed.
- `prove_cockpit_090.py`: 16 functional checks + 34 responsive/tab checks passed at
  1440/1280/1024/720.
- Production release `5d67f2f` deployed; `/version.json` = `5d67f2f`, `/api/health` 200,
  `/login` 200.
- `quellis_transformation@0.9.0` unchanged.

Logs: `deploy-5d67f2f.log`, `smoke-5d67f2f.log`, `cockpit-proof.log`, `responsive-results.json`.
