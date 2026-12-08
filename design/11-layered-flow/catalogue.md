# Product catalogue and naming protocol (prototype, 2026-12-09)

One catalogue holds every product a team can install. The infrastructure and applications tables show **installed items**; each points to a catalogue product by ID. One product, many installs: Microsoft Excel (SW-040) is a single product used in five units and in data storage.

## Naming rules

1. **Item / Application = the product name as the vendor sells it**: brand + product (e.g. Dell PowerEdge, HP EliteDesk, Microsoft SQL Server 2016). Add a version only when it matters to the game (end of support, upgrade).
2. **No descriptions, adjectives, counts or parentheses in names.** Condition goes in **Rating** (Weak / Fair / Good / Strong); purpose and quantity go in **Used for** (e.g. "Moving and stacking cells (2 robot cells)").
3. **Type** comes from a fixed list (Server, Desktop, Relational database, Integration, …). Application rows also carry a **Module** from a fixed list per unit (Inventory, Manufacturing, Shipping and transport, Sales, Customer service, Finance, Human resources, IT service management, Procurement, Product design).
4. **Vendor** is the company behind the product; it is derived from the product, never typed separately.
5. **Services** are named by the provider (In-house IT team, Accenture, IBM Consulting, Deloitte); the Type says what the service is.
6. **Nothing installed**: the item is `None` (e.g. Integration: None; Used for says how staff cope today).
7. **Custom builds** are named `Quellis <Module>` (e.g. Quellis Procurement) and get an ID `SW-9nn` (nn = unit number); the vendor is whoever built it.
8. **The wizard's choices use the same product names**; the concept ("Rent cloud servers (IaaS)", "Middleware hub") goes in the description under the name.

## IDs

- Product IDs: `HW-nnn` hardware, `CL-nnn` cloud services, `SW-nnn` software, `SV-nnn` professional services. Numbered in blocks by type so related products sit together.
- Later (engine build): an **installed item** table (instance ID, team, product ID, module, tier, add-ons, implemented round, rating, cost). Model or serial numbers can hang off the instance (design/11 §3D).
- Sample brand names are text only (no logos). The firm, people and IDs are fictional.

## Catalogue

| ID | Type | Product | Vendor |
|---|---|---|---|
| CL-001 | Cloud server | Amazon EC2 | Amazon Web Services |
| CL-002 | Cloud server | Microsoft Azure Virtual Machines | Microsoft |
| CL-003 | Cloud server | Alibaba Cloud ECS | Alibaba Cloud |
| CL-010 | Data lake | Amazon S3 | Amazon Web Services |
| CL-011 | Data lake | Microsoft Azure Data Lake Storage | Microsoft |
| CL-012 | Data lake | Alibaba Cloud OSS | Alibaba Cloud |
| CL-020 | Data warehouse | Amazon Redshift | Amazon Web Services |
| CL-021 | Data warehouse | Snowflake | Snowflake |
| CL-022 | Data warehouse | Oracle Autonomous Data Warehouse | Oracle |
| CL-030 | Data mart | Microsoft Azure SQL Database | Microsoft |
| HW-001 | Server | Dell PowerEdge | Dell |
| HW-002 | Server | HPE ProLiant | HPE |
| HW-003 | Virtualisation | VMware vSphere | Broadcom |
| HW-010 | Desktop | HP EliteDesk | HP |
| HW-011 | Desktop | Dell OptiPlex | Dell |
| HW-012 | Laptop | Lenovo ThinkPad | Lenovo |
| HW-013 | Laptop | Dell Latitude | Dell |
| HW-014 | Laptop | Apple MacBook Air | Apple |
| HW-020 | Mobile phone | Samsung Galaxy | Samsung |
| HW-021 | Mobile phone | Apple iPhone | Apple |
| HW-022 | Tablet | Samsung Galaxy Tab Active | Samsung |
| HW-023 | Tablet | Zebra ET40 | Zebra |
| HW-030 | Assembly line automation | Siemens SIMATIC | Siemens |
| HW-031 | Assembly line automation | Rockwell ControlLogix | Rockwell Automation |
| HW-032 | Industrial robot | ABB IRB | ABB |
| HW-033 | Industrial robot | KUKA KR | KUKA |
| HW-034 | Plant sensor | Siemens SITRANS | Siemens |
| HW-035 | Edge computer | Siemens Industrial Edge | Siemens |
| HW-040 | Office network | Cisco Catalyst | Cisco |
| HW-041 | Office network | Huawei CloudEngine | Huawei |
| HW-042 | Plant wireless | Cisco Meraki | Cisco |
| HW-043 | Plant wireless | Nokia Private Wireless | Nokia |
| SV-001 | IT services | In-house IT team | Quellis (in-house) |
| SV-002 | IT services | Accenture | Accenture |
| SV-003 | IT services | IBM Consulting | IBM |
| SV-004 | Data quality audit | Deloitte | Deloitte |
| SW-001 | Server operating system | Windows Server 2019 | Microsoft |
| SW-002 | Server operating system | Windows Server 2025 | Microsoft |
| SW-003 | Server operating system | Red Hat Enterprise Linux | Red Hat |
| SW-004 | Server operating system | Ubuntu Server | Canonical |
| SW-010 | Desktop operating system | Windows 10 | Microsoft |
| SW-011 | Desktop operating system | Windows 11 | Microsoft |
| SW-012 | Mobile operating system | Android | Google |
| SW-013 | Mobile operating system | iOS | Apple |
| SW-020 | Integration | None | — |
| SW-021 | Integration | Microsoft Power Apps | Microsoft |
| SW-022 | Integration | IBM App Connect | IBM |
| SW-023 | Integration | MuleSoft Anypoint | Salesforce |
| SW-024 | EDI | IBM Sterling B2B | IBM |
| SW-025 | EDI | OpenText Trading Grid | OpenText |
| SW-030 | Email and collaboration | Microsoft Exchange Server | Microsoft |
| SW-031 | Email and collaboration | Microsoft 365 | Microsoft |
| SW-032 | Email and collaboration | Google Workspace | Google |
| SW-033 | Knowledge management | OpenText Content Management | OpenText |
| SW-034 | Knowledge management | Atlassian Confluence | Atlassian |
| SW-035 | Email client | Microsoft Outlook | Microsoft |
| SW-040 | Spreadsheet | Microsoft Excel | Microsoft |
| SW-041 | Desktop database | Microsoft Access | Microsoft |
| SW-042 | Relational database | Microsoft SQL Server 2016 | Microsoft |
| SW-043 | Relational database | Microsoft SQL Server 2022 | Microsoft |
| SW-044 | Relational database | Oracle Database | Oracle |
| SW-045 | Relational database | MySQL | Oracle |
| SW-046 | NoSQL database | MongoDB | MongoDB |
| SW-050 | Big data | Apache Hadoop | Apache (open source) |
| SW-051 | In-memory computing | SAP HANA | SAP |
| SW-052 | OLAP | Microsoft Analysis Services | Microsoft |
| SW-053 | Data mining | IBM SPSS Modeler | IBM |
| SW-054 | Data governance | Microsoft Purview | Microsoft |
| SW-055 | Data cleansing | Informatica Data Quality | Informatica |
| SW-060 | Remote access | Cisco Secure Client | Cisco |
| SW-061 | Remote access | Fortinet FortiClient | Fortinet |
| SW-070 | Website | Wix | Wix |
| SW-071 | Website | Shopify | Shopify |
| SW-072 | Intranet | Microsoft SharePoint | Microsoft |
| SW-073 | Extranet | Salesforce Experience Cloud | Salesforce |
| SW-100 | Accounting system | Sage 300 | Sage |
| SW-101 | Design (CAD) | Autodesk AutoCAD | Autodesk |
| SW-110 | ERP suite | SAP S/4HANA | SAP |
| SW-111 | ERP suite | Oracle Fusion Cloud ERP | Oracle |
| SW-112 | ERP suite | Microsoft Dynamics 365 | Microsoft |
| SW-113 | ERP suite | Kingdee Cloud | Kingdee |
| SW-120 | Warehouse management | Manhattan WMS | Manhattan Associates |
| SW-121 | Warehouse management | Blue Yonder WMS | Blue Yonder |
| SW-122 | Manufacturing execution (MES) | Siemens Opcenter | Siemens |
| SW-123 | Manufacturing execution (MES) | Rockwell Plex | Rockwell Automation |
| SW-124 | Transport management | Oracle Transportation Management | Oracle |
| SW-125 | Transport management | Blue Yonder TMS | Blue Yonder |
| SW-126 | CRM | Salesforce Sales Cloud | Salesforce |
| SW-127 | CRM | HubSpot Sales Hub | HubSpot |
| SW-128 | CRM | Salesforce Service Cloud | Salesforce |
| SW-129 | CRM | ServiceNow Customer Service | ServiceNow |
| SW-130 | Financials | Oracle NetSuite | Oracle |
| SW-131 | Financials | Workday Financials | Workday |
| SW-132 | Human capital management | Workday HCM | Workday |
| SW-133 | Human capital management | SAP SuccessFactors | SAP |
| SW-134 | IT service management | ServiceNow ITSM | ServiceNow |
| SW-135 | IT service management | Jira Service Management | Atlassian |
| SW-136 | Procurement | SAP Ariba | SAP |
| SW-137 | Procurement | Coupa | Coupa |
