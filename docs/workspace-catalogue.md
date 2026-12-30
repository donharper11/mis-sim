# Quellis 0.9 Workspace catalogue

Generated with `cd backend && PYTHONPATH=. python3 scripts/audit_workspace.py`.
See [delivery status](../design/23-workspace-implementation.md) for what students can inspect.

## Operating company with enterprise catalogue

These are simulated products. Capabilities are inputs to the operating model. Tables are company reports. New enterprise sections support transfers of supplier invoices, orders, customer invoices, inventory and employees. Each group in parentheses requires one live system. Additional objectives and data quality thresholds apply where listed.

Product | Class | Workspace | Capabilities | Company tables | Requirements
---|---|---|---|---|---
Kingdee Cloud Galaxy | application | Accounting | gl_consolidation, ap_three_way_match, mrp_planning, inventory_tracking, budgeting_planning | invoices, payments, round_results | —
Custom ERP | application | Accounting | gl_consolidation, ap_three_way_match, mrp_planning, inventory_tracking, budgeting_planning | invoices, payments, round_results | (Lenovo ThinkSystem or Amazon EC2 or Lenovo ThinkSystem + Amazon EC2)
SAP S/4HANA Cloud | application | Accounting | gl_consolidation, ap_three_way_match, mrp_planning, inventory_tracking, budgeting_planning | invoices, payments, round_results | —
Oracle NetSuite | application | Accounting | gl_consolidation, ap_three_way_match, mrp_planning, inventory_tracking, budgeting_planning | invoices, payments, round_results | —
Lenovo ThinkSystem | infrastructure | Hosting | it_monitoring, platform_redundancy | round_results, receipt_history, facilities | —
Amazon EC2 | infrastructure | Hosting | it_monitoring, platform_redundancy | round_results, receipt_history, facilities | —
Lenovo ThinkSystem + Amazon EC2 | infrastructure | Hosting | it_monitoring, platform_redundancy | round_results, receipt_history, facilities | —
Microsoft SQL Server | infrastructure | Relational database | data_store | customer_orders, sales_invoices, collections, invoices, payments | (Lenovo ThinkSystem or Amazon EC2 or Lenovo ThinkSystem + Amazon EC2)
Oracle Database | infrastructure | Relational database | data_store | customer_orders, sales_invoices, collections, invoices, payments | (Lenovo ThinkSystem or Amazon EC2 or Lenovo ThinkSystem + Amazon EC2)
MySQL | infrastructure | Relational database | data_store | customer_orders, sales_invoices, collections, invoices, payments | (Lenovo ThinkSystem or Amazon EC2 or Lenovo ThinkSystem + Amazon EC2)
Salesforce Sales Cloud | application | Customer accounts | customer_360, sales_pipeline, service_case_mgmt, customer_portal | customer_orders, sales_invoices, collections, sales_results | —
HubSpot CRM | application | Customer accounts | customer_360, sales_pipeline, service_case_mgmt, customer_portal | customer_orders, sales_invoices, collections, sales_results | —
Oracle Fusion Cloud SCM | application | Supply chain | supplier_collaboration, transport_management, demand_forecasting | stock, invoices, receipt_history, customer_orders | —
Siemens Opcenter | application | Production | production_execution, quality_spc | stock, facilities, overhead | —
Workday HCM | application | Human resources | hr_core, recruiting, learning_mgmt | staffing, employees, staff_events, payroll | —
Microsoft Power BI | application | Business intelligence | visual_analytics, reporting_olap | sales_results, income_statement, stock, work_summary, ap_controls | —
Tableau | application | Business intelligence | visual_analytics, reporting_olap | sales_results, income_statement, stock, work_summary, ap_controls | —
FineBI | application | Business intelligence | reporting_olap | sales_results, income_statement, stock, work_summary, ap_controls | (Alibaba Cloud MaxCompute) and (MuleSoft Anypoint Platform)
Alibaba Cloud PAI | application | Demand planning | demand_forecasting | customer_orders, sales_results, stock | (Alibaba Cloud MaxCompute or Amazon S3) and (MuleSoft Anypoint Platform) and item error ≤ 5% and customer error ≤ 5%
SAP Analytics Cloud | application | Planning | dss_decision_support, demand_forecasting | sales_results, customer_orders, stock, cash_flow, income_statement | improved_decision_making
IBM Maximo Visual Inspection | application | Quality | ai_vision_quality | stock, customer_orders, sales_results | (Siemens Opcenter) and production error ≤ 5%
Basware AP Automation | application | Invoice automation | ai_invoice_matching | invoices, ap_controls, work_tasks | (Kingdee Cloud Galaxy or Custom ERP or SAP S/4HANA Cloud or Oracle NetSuite)
Microsoft Power Automate | application | Workflow | process_automation, quality_spc | work_tasks, productivity, work_summary | operational_excellence
SAP Business Network | infrastructure | Suppliers | supplier_collaboration, supplier_visibility | invoices, receipt_history, payments | customer_supplier_intimacy
MuleSoft Anypoint Platform | infrastructure | Data exchange | data_integration | receipt_history, round_results, sales_results | (Kingdee Cloud Galaxy or Custom ERP or SAP S/4HANA Cloud or Oracle NetSuite)
Alibaba Cloud MaxCompute | infrastructure | Data warehouse | data_store | sales_results, stock, round_results, work_summary | —
Amazon S3 | infrastructure | Data lake | data_store | events, receipt_history, work_tasks | —
MongoDB | infrastructure | Document database | nosql_store | events, invoices, receipt_history | —
Informatica MDM | infrastructure | Master data | master_data_mgmt | invoices, customer_orders, payments | —
Confluence | infrastructure | Knowledge management | knowledge_mgmt | work_tasks, work_summary, productivity | —
Microsoft 365 | infrastructure | Collaboration | enterprise_collaboration | work_tasks, productivity, work_summary | —
Siemens Industrial Edge | infrastructure | Plant monitoring | it_monitoring, quality_spc | facilities, stock, overhead | —

## Focused invoice controls exercise (v9)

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

## Classic catalogue only

These products remain in the broader case. Each needs a data source, permissions, operational rules and evidence before it can appear in the operating company.

Product | ID | Class | Candidate screen
---|---|---|---
Customer churn model | ai_churn | application | Customer retention
Qualtrics XM Discover | customer_value_platform | application | Customer feedback
Amazon Redshift | data_mart | application | Reporting data and refresh status
IBM SPSS Modeler | data_mining_workbench | application | Customer and order patterns
OpenText Trading Grid | edi | application | Trading partner messages
Alibaba Cloud Quick BI | executive_cockpit | application | Management reports and analysis
Supplier portal | extranet | application | Supplier confirmations
Apache Hadoop | hadoop_platform | infrastructure | Storage and processing status
Oracle Fusion Cloud ERP | hybrid_erp | application | ERP module selection and register transfer
Customized MES | hybrid_mes | application | Production orders and batches
Tecnomatix Plant Simulation | innovation_lab | application | Plant scenarios
ETQ Reliance | quality_control_tower | application | Quality investigations
Dynamics 365 Field Service | servitization_platform | application | Service requests
