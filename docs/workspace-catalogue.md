# Quellis 0.9 Workspace catalogue

Generated with `cd backend && PYTHONPATH=. python3 scripts/audit_workspace.py`.
Screen names describe the design target. See [delivery status](../design/23-workspace-implementation.md).

## Operating company (v9)

An alternative prerequisite needs only one live product. Record types describe process scope. Only the ERP selected by the supplier invoice register can take ownership.

Product | Role | Main screen | Evidence | Requires (any) | Add-ons | Record types
---|---|---|---|---|---|---
Lenovo ThinkSystem | Host | ERP service status | Bound custom ERP host and interruptions | — | Monitoring and redundancy | —
Amazon EC2 | Host | ERP service status | Bound custom ERP host and interruptions | — | Monitoring and redundancy | —
Kingdee Cloud Galaxy | Register | Supplier invoices | Open items, allocations and transfer controls | — | Invoice matching | supplier, item, order_line, receipt, invoice, payment
Custom ERP | Register | Supplier invoices | Open items, allocations and transfer controls | Lenovo ThinkSystem or Amazon EC2 | Invoice matching | supplier, item, order_line, receipt, invoice, payment
MuleSoft Anypoint Platform | Connection | Receipt delivery | Route, failed copies and retries | Kingdee Cloud Galaxy or Custom ERP | Data exchange | supplier, item, order_line, receipt, invoice
Basware AP Automation | Review | Invoice decisions | Actual agent decisions and exceptions | Kingdee Cloud Galaxy or Custom ERP | — | supplier, order_line, receipt, invoice, decision
Confluence | Reference | Receiving and price guides | Guide access and task minutes | — | — | order_line, receipt, invoice
Microsoft 365 | Coordination | Purchasing referrals | Exception tasks and time saved | — | — | receipt, invoice

## Inherited at handover

Asset | Role | Screen | Evidence
---|---|---|---
Sage 300 | Register | Supplier invoices | Open items, allocations and transfer controls
Dell PowerEdge servers | Host | Sage service status | Receipt interruptions
SQL Server 2016 | Source | Inventory | Stock and receipt evidence
Microsoft Excel and Access | Tool | Worksheets | Company tables and manual checks
Microsoft Exchange email | Tool | Mail | Company notices
Windows Server 2019 | Dependency | Server details | Asset only
HP EliteDesk desktop PCs | Device | Device details | Asset only
Xiaomi Redmi phones | Device | Device details | Asset only
Assembly line with two ESTUN robot cells | Equipment | Plant log | No machine-level feed
Huawei HiSecEngine firewall | Dependency | Network details | Asset only

## Outside v9

These products remain in the broader case. Each needs a data source, permissions, operational rules and evidence before it can appear in the operating company.

Product | ID | Class | Candidate screen
---|---|---|---
Customer churn model | ai_churn | application | Customer retention
IBM Maximo Visual Inspection | ai_vision | application | Inspection decisions
FineBI | bi_olap | application | Management reports and analysis
Qualtrics XM Discover | customer_value_platform | application | Customer feedback
Amazon Redshift | data_mart | application | Reporting data and refresh status
IBM SPSS Modeler | data_mining_workbench | application | Customer and order patterns
SAP Analytics Cloud | decision_modeler | application | Planning scenarios
Siemens Industrial Edge | edge_kit | infrastructure | Production telemetry
OpenText Trading Grid | edi | application | Trading partner messages
Alibaba Cloud Quick BI | executive_cockpit | application | Management reports and analysis
Supplier portal | extranet | application | Supplier confirmations
Apache Hadoop | hadoop_platform | infrastructure | Storage and processing status
HubSpot CRM | hubspot | application | Customer accounts and opportunities
Oracle Fusion Cloud ERP | hybrid_erp | application | ERP module selection and register transfer
Customized MES | hybrid_mes | application | Production orders and batches
Lenovo ThinkSystem + Amazon EC2 | hybrid_plat | infrastructure | Hybrid hosting
Tecnomatix Plant Simulation | innovation_lab | application | Plant scenarios
Amazon S3 | lake | infrastructure | Reporting data and refresh status
Informatica MDM | mdm | infrastructure | Master record conflicts
Alibaba Cloud PAI | ml_forecast | application | Forecasts and actual demand
Oracle NetSuite | netsuite | application | ERP module selection and register transfer
MongoDB | nosql_store | infrastructure | Storage and processing status
Microsoft Power BI | power_bi | application | Management reports and analysis
Microsoft Power Automate | process_automation_kit | application | Approvals and exceptions
ETQ Reliance | quality_control_tower | application | Quality investigations
Salesforce Sales Cloud | salesforce | application | Customer accounts and opportunities
SAP S/4HANA Cloud | sap | application | ERP module selection and register transfer
Oracle Fusion Cloud SCM | scm_suite | application | Materials and supply plans
Dynamics 365 Field Service | servitization_platform | application | Service requests
Siemens Opcenter | siemens_mes | application | Production orders and batches
SAP Business Network | supplier_exchange | infrastructure | Supplier confirmations
Tableau | tableau | application | Management reports and analysis
Alibaba Cloud MaxCompute | warehouse | infrastructure | Reporting data and refresh status
Workday HCM | workday | application | Employee records and staffing
