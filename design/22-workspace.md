# Corporate Workspace

Open Workspace from the student sidebar. MIS-Sim returns to the dashboard. Operations retains the policy and migration decisions. The desktop is a read-only view of the selected company's committed records, with a separate clock for the current decision round and the last reporting period.

In new enterprise sections, open **Registers** to inspect orders, receivables, inventory and employees. Use **Operations → System implementation** to map fields, test, deploy and manage standby copies. See [the walkthrough and rollout limits](23-workspace-implementation.md#w2w7-implementation-v1).

## Walkthrough

1. Select the Finance team message to list overdue invoices. The widget takes receivables and payables from the last close. Choose an invoice to see the credit, collections and outstanding amount. Due dates reflect the engine's quarterly terms.
2. In the inherited environment, use Open Shared files to look up the sales order in the dispatch log. Close that window to return to the selected invoice.
3. Mail summarizes operational notices from the last close. It can direct students to actual AI decisions, delivery interruptions, incomplete verification, overdue accounts, open orders or vacancies. The simulation's existing Inbox remains separate.
4. Open HR, Purchasing, Inventory or Plant log for their company tables. Excel provides read-only worksheets with search, sorting, range summaries and CSV export. Shared files retains the complete set of records, historical snapshot selector, productivity investigation and downloads. Reports in the dock opens the period selector and detailed operational reports.
5. Drag a window by its title bar, minimize into the dock, maximize, restore or close. Escape minimizes the active app. On phones, windows fill the screen. Swipe the module tabs horizontally and minimize to switch apps.
6. During a parallel run the secondary register exposes the comparison. A completed switch changes the active accounting application. The Sage archive reads the close immediately before the switch. Only the supplier register undergoes the existing AP migration. The ERP also presents company reports. An order-to-cash chain requires connected dispatch at the latest close and for the invoice's shipment period. A missing payment stays unlinked. Migration shows the recorded comparison, time, fees and transferred balance.

The simulation reuses one factory wallpaper with the current company name on its facade. Application views are educational representations. No external software is launched. Data access remains subject to the existing team-scoped APIs. Window state lasts for the current visit.

## Verification

Run frontend/tests/workspace-proof.mjs with Node from frontend after building. Arguments are a fixture containing view, its opening company snapshot, the build directory, and optionally a fixture path prefix. For the migration checks, append 3.json and 6.json to that prefix to supply the respective closes, each containing view and opening (the snapshot through that close). Use a disposable v9 run with a Kingdee purchase in Round 1, a parallel comparison and integration purchase in Round 3, and a register switch in Round 4. WORKSPACE_SHOTS can point to an existing directory for screen captures.
