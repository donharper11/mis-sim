# Laudon & Laudon MIS: textbook inventory for the battery-maker transformation sim

Source: `mis_textbook.json` (1,049 chunks, 14 chapters). Every item cites chapter and chunk_id(s). Content is paraphrased; any direct quotation is under 25 words.

**Syllabus tags.** CORE = ch 1, 2, 4, 5, 6, 9, 11, 12 (the usual eight). SYLLABUS = ch 3, 7, 8, 10. BEYOND = ch 13, 14. A row is tagged CORE if any CORE chapter supports it, and the CORE chapter and chunk_ids are listed first. Table rows carry a Tag column. Bullets end in **[TAG]**. Section 6 lists the concepts that live only outside the core eight.

Sections: 1 value-chain units · 2 platform/infrastructure · 3 sourcing · 4 challenges/traps · 5 company cases · 6 concepts outside the core eight.

## 1. Value-chain units: processes, information needs, and application capabilities

**Framing from the book**
- Value chain (Porter): primary = inbound logistics, operations, outbound logistics, sales & marketing, service; support = organisational infrastructure (administration and management), HR, technology (improving products and the production process), procurement. Figure 3.9 names one system for each: automated warehousing (inbound), computer-controlled machining (operations), automated shipment scheduling (outbound), computerised ordering (sales), equipment maintenance (service), digital scheduling/messaging (admin), workforce planning (HR), CAD (technology), computerised ordering (procurement). Ch 3, `ch03_s007_c000`, `ch03_s007_c002`. **[SYLLABUS]**
- Table 3.6 gives one AI application per value-chain unit (cited per unit below). Ch 3, `ch03_s009_c000`, `ch03_s009_c001`. **[SYLLABUS]**
- Table 9.1 lists the processes an ERP supports (finance, HR, manufacturing/production, sales & marketing). Ch 9, `ch09_s001_c005`. Table 2.1 has functional process examples. Ch 2, `ch02_s002_c001`. **[CORE]**
- Cross-unit process: order fulfilment links sales, accounting, production and the logistics firm; it is both cross-functional and inter-organisational. Ch 2, `ch02_s002_c001`, `ch02_s002_c002`. In ERP one order checks credit, schedules shipment, reserves stock, triggers production and updates the general ledger. Ch 9, `ch09_s001_c001`, `ch09_s001_c002`; Ch 2, `ch02_s004_c001`. **[CORE]**
- Strategy lens (Table 3.4): low-cost leadership, product differentiation, market-niche focus, customer and supplier intimacy. Toyota and Ford give suppliers direct access to production schedules. Ch 3, `ch03_s006_c009`. Mass customisation and customer experience management fall under differentiation. Ch 3, `ch03_s006_c005`, `ch03_s006_c006`. **[SYLLABUS]**
- Enterprise application families: ERP, SCM, CRM, KMS, plus intranets/extranets as a cheaper integration route. Ch 2, `ch02_s004_c001`, `ch02_s004_c004`. **[CORE]**

### 1.1 Inbound logistics (receiving, storing, materials to production)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Receive supplier shipments and know what stock is on hand (the TPS question "how many parts are in inventory?") | ERP inventory management; TPS; warehouse management system (WMS) | 2, 9 | CORE | `ch02_s003_c001`, `ch09_s001_c005`, `ch09_s001_c015` |
| 2 | Item-, pallet- or lot-level tracking at the dock and in storage | RFID readers/tags (about 7 cents a tag); middleware to filter RFID data; RFID-ready SCM modules | 7 | SYLLABUS | `ch07_s010_c006`, `ch07_s010_c007` |
| 3 | Put-away: assign incoming goods to the best storage location; catch defects on receipt | AI in automated warehousing (Table 3.6) | 3 | SYLLABUS | `ch03_s009_c000` |
| 4 | Real-time inventory counts and storage-capacity monitoring | Computer vision on cameras, vehicles and drones (Table 9.3) | 9 | CORE | `ch09_s003_c000` |
| 5 | Know when the next supplier shipment will arrive, so safety stock can be cut (uncertainty drives buffer stock) | SCM visibility shared with suppliers; control tower | 9 | CORE | `ch09_s001_c011`, `ch09_s001_c012`, `ch09_s002_c003` |
| 6 | Just-in-time / continuous replenishment from suppliers | EDI or web EDI; suppliers see the production schedule and ship automatically | 10, 3 | SYLLABUS | `ch10_s011_c001`, `ch03_s006_c009` |
| 7 | Material requirements planning tied to the production plan | ERP MRP, procurement and inventory modules (Table 9.1) | 9 | CORE | `ch09_s001_c005` |
| 8 | Third-party logistics: see inbound and outbound inventory on the provider's portal | 3PL software, secure websites and apps | 9 | CORE | `ch09_s002_c001` |

### 1.2 Operations (turning cells and packs into finished goods)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Production planning and scheduling to fill orders (Table 12.2: 150 decisions/yr × $10k = $1.5M) | ERP production planning and scheduling; SCM planning; DSS what-if | 9, 12, 2 | CORE | `ch09_s001_c005`, `ch12_s005_c001`, `ch02_s003_c006` |
| 2 | Quality control and defect detection on the line | Computer vision for manufacturing fault detection (Siemens; Audi detects sheet-metal cracks "in seconds"); AI defect detection (Table 3.6); Six Sigma means 3.4 defects per million | 11, 3, 13 | CORE | `ch11_s005_c002`, `ch11_s002_c004`, `ch03_s009_c001`, `ch13_s004_c001` |
| 3 | Equipment health: predict failures and schedule preventive maintenance (KPI: equipment downtime) | Predictive analytics in ERP (Table 9.2); IoT and PaaS predictive maintenance (Shell, C3 IoT on Azure); anomaly detection | 9, 12, 11 | CORE | `ch09_s001_c008`, `ch12_s008_c002`, `ch11_s002_c008`, `ch12_s011_c008` |
| 4 | Real-time view of plant activity from sensor streams, with alerts | Operational intelligence: IoT streams to trigger alerts and live dashboards | 12 | CORE | `ch12_s010_c001`, `ch12_s010_c002` |
| 5 | Bills of materials, product-cost and cost-centre accounting | ERP manufacturing and controlling modules | 2, 9 | CORE | `ch02_s002_c001`, `ch09_s001_c005` |
| 6 | Automation and robotics: industrial robots, cobots working safely beside people | Robotics with computer vision and ML; BionicWorkplace human–robot station | 11, 2 | CORE | `ch11_s005_c003`, `ch11_s005_c005`, `ch11_s002_c004`, `ch02_s005_c013` |
| 7 | Optimise schedules, logistics routes and inventory together (Toyota) | Genetic algorithms and optimisation | 11 | CORE | `ch11_s005_c009` |
| 8 | Build to order versus build to stock ("make what we sell") | Pull-based, demand-driven SCM; Walmart continuous replenishment | 9 | CORE | `ch09_s001_c016`, `ch09_s001_c017` |
| 9 | Digital twin and scenario testing; 3D-printed spare parts (ConocoPhillips: burner plugs in 2–3 weeks instead of 30) | Digital twin; additive manufacturing; RPA | 1 | CORE | `ch01_s000_c001`, `ch01_s000_c002` |
| 10 | Allocate labour to jobs (Table 12.2: 100 decisions × $4k = $400k) | Structured TPS/MIS decisions; DSS | 12 | CORE | `ch12_s005_c001`, `ch12_s002_c003` |

### 1.3 Outbound logistics (storing and distributing finished goods)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Run the finished-goods warehouse: what to pick, where, and with which staff | Supply chain execution / WMS (Haworth) | 9 | CORE | `ch09_s001_c015`, `ch09_s001_c016` |
| 2 | Decide where to hold finished goods and which transport mode to use | Supply chain planning system | 9 | CORE | `ch09_s001_c014` |
| 3 | Shipment scheduling, route optimisation, accurate arrival times (ETAs) | AI route optimisation (Tables 3.6, 9.3); genetic algorithms (Ford) | 9, 11, 3 | CORE | `ch09_s003_c000`, `ch11_s005_c009`, `ch03_s009_c001` |
| 4 | Tell the customer where the order is at any minute | ERP order tracking; CRM; extranet or portal | 9, 2 | CORE | `ch09_s001_c002`, `ch02_s004_c001` |
| 5 | Fleet and container telemetry (location, fuel, loaded or empty) | IoT operational intelligence (Schneider National) | 12 | CORE | `ch12_s010_c002` |
| 6 | Outsourced logistics and global shipping (customs, regulation, time zones) | 3PL portals; global SCM | 9 | CORE | `ch09_s002_c000`, `ch09_s002_c001` |
| 7 | Returns and reverse flows | SCM; ERP return requests | 9 | CORE | `ch09_s001_c009`, `ch09_s001_c002` |
| 8 | Proof of sustainable or traceable supply (chain-of-custody evidence) | Blockchain traceability (Green Token); auditable digital supply-chain records under Germany's due-diligence act | 6 | CORE | `ch06_s009_c008`, `ch06_s009_c009` |

### 1.4 Sales & marketing (our three customer groups)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Order entry, quotes, contracts, product configuration, pricing, credit check, billing | ERP sales and distribution (Table 9.1); SFA quoting and configuration | 9 | CORE | `ch09_s001_c005`, `ch09_s003_c005` |
| 2 | Single view of each customer across touch points | CRM customer database; analytical CRM data warehouse | 9 | CORE | `ch09_s003_c003`, `ch09_s003_c004`, `ch09_s003_c009` |
| 3 | Lead management, sales forecasting, territories, team selling | SFA module; AI lead scoring and win probability (Table 9.4) | 9 | CORE | `ch09_s003_c005`, `ch09_s003_c006`, `ch09_s003_c012` |
| 4 | Customer value: lifetime value, profitability, churn, segments | Analytical CRM (CLTV, churn rate); AI segmentation | 9, 11 | CORE | `ch09_s003_c010`, `ch09_s003_c011`, `ch11_s002_c008` |
| 5 | Campaigns by channel, cross-selling | CRM marketing module (Figure 9.7) | 9 | CORE | `ch09_s003_c006`, `ch09_s003_c007` |
| 6 | Pricing and discount optimisation | AI pricing optimisation in CRM (Table 9.4) | 9 | CORE | `ch09_s003_c012` |
| 7 | Demand forecasting fed back into production (sales forecasts as an ERP input) | ERP and SCM demand planning; AI demand planning; predictive analytics (FedEx 65–90% accuracy) | 9, 12 | CORE | `ch09_s001_c002`, `ch09_s003_c001`, `ch12_s008_c003` |
| 8 | B2B selling channel and customer self-ordering | B2B storefront; private B2B network; B2B marketplace (US B2B e-commerce about $8.1T in 2024) | 10 | SYLLABUS | `ch10_s011_c000`, `ch10_s011_c002`, `ch10_s011_c003` |

### 1.5 Service (after-sales, warranty, maintenance)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Take and route service requests; one record any agent can use | CRM customer service module; call routing | 9 | CORE | `ch09_s003_c006` |
| 2 | Customer self-service and chat | Web self-service; AI chatbots and digital assistants (Tables 3.6, 9.2, 9.4) | 9, 3 | CORE | `ch09_s003_c006`, `ch09_s001_c008`, `ch03_s009_c001` |
| 3 | Field service scheduling and routing | AI field-service routing optimisation (Table 9.4) | 9 | CORE | `ch09_s003_c012` |
| 4 | Warranty claims and returns after shipment | Order-fulfilment process; ERP return requests | 2, 9 | CORE | `ch02_s002_c001`, `ch09_s001_c002` |
| 5 | Loyalty management: score customers by value and loyalty for priority service | CRM loyalty process map (Figure 9.9) | 9 | CORE | `ch09_s003_c008`, `ch09_s003_c009` |
| 6 | Monitor products in use and maintain them predictively (Rolls-Royce engines) | IoT and big-data analytics; predictive maintenance | 12 | CORE | `ch12_s010_c000`, `ch12_s010_c001` |
| 7 | Equipment maintenance systems (Figure 3.9 example for service) | Maintenance management / ERP plant maintenance | 9, 3 | CORE | `ch09_s001_c005`, `ch03_s007_c002` |
| 8 | Lower churn and higher satisfaction (balanced-scorecard customer KPIs: delivery, quality, satisfaction, retention) | Analytical CRM; BSC dashboards | 9, 12 | CORE | `ch09_s003_c011`, `ch12_s011_c008` |

### 1.6 Firm infrastructure: administration, management, finance and accounting
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | General ledger, AP/AR, fixed assets, cash management and forecasting, tax, financial reporting | ERP financials (Table 9.1); cloud financials (TrueBlue saved a week of back-office work) | 9 | CORE | `ch09_s001_c005`, `ch09_s000_c001` |
| 2 | Audit and fraud: spot unusual transactions | AI anomaly detection in ERP (Table 9.2); AI that cuts exception handling | 9 | CORE | `ch09_s001_c008`, `ch09_s000_c001` |
| 3 | Financial scenarios and forecasts | AI financial forecasting (Table 9.2); DSS what-if ("delay a factory six months?") | 9, 2 | CORE | `ch09_s001_c008`, `ch02_s003_c006` |
| 4 | Firm-wide performance: which products and units are profitable, with standard data definitions | ERP analytics; dashboards (AbbVie moved 50+ legacy systems onto one SAP ERP) | 9 | CORE | `ch09_s001_c006`, `ch09_s001_c007` |
| 5 | Strategy into KPIs: balanced scorecard (financial, process, customer, learning and growth); business performance management | ESS; BSC; BPM fed by ERP, SCM and CRM data | 12 | CORE | `ch12_s011_c007`, `ch12_s011_c008`, `ch12_s011_c009` |
| 6 | Senior-management decisions (e.g. "should we enter a new market?") using external data | ESS; portal; BI dashboard | 2, 12 | CORE | `ch02_s003_c007`, `ch12_s002_c001` |
| 7 | Plan resources and anticipate demand swings | Predictive analytics (Table 3.6, admin and management row) | 3 | SYLLABUS | `ch03_s009_c001` |
| 8 | Collaboration, document and knowledge sharing across three plants | Teams/SharePoint-type tools; ECM; enterprise search; intranet | 2 | CORE | `ch02_s005_c009`, `ch02_s005_c012`, `ch02_s008_c005` |
| 9 | ESG and carbon reporting, including suppliers' emissions (Crowley on Salesforce Net Zero Cloud) | Sustainability and carbon-accounting apps | 1 | CORE | `ch01_s005_c006`, `ch01_s005_c007` |

### 1.7 Human resources
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Personnel administration, time accounting, payroll, benefits | ERP HR / HCM (Table 9.1); payroll TPS (Figure 2.2) | 9, 2 | CORE | `ch09_s001_c005`, `ch02_s003_c001` |
| 2 | Recruiting: choose sourcing channels, track applicants | AI recruiting-channel prediction (Table 3.6); applicant tracking | 9, 3 | CORE | `ch09_s001_c005`, `ch03_s009_c001` |
| 3 | Workforce planning: what talent the firm has and needs | Workforce planning systems (Figure 3.9); HCM workforce analytics (TrueBlue) | 9, 3 | CORE | `ch09_s000_c001`, `ch03_s007_c002` |
| 4 | Performance management, compensation, appraisals | ERP/HCM (Tables 2.1, 9.1) | 2, 9 | CORE | `ch02_s002_c001`, `ch09_s001_c005` |
| 5 | Training and reskilling for new systems and equipment | LMS; VR training for complex factory equipment | 2, 12 | CORE | `ch02_s008_c006`, `ch02_s008_c007`, `ch12_s007_c007` |
| 6 | One employee record shared by finance and HR | Shared ERP + HCM data model (TrueBlue) | 9 | CORE | `ch09_s000_c001` |
| 7 | Find experts and capture their tacit knowledge | Expertise directories; ECM; wikis | 2 | CORE | `ch02_s008_c000`, `ch02_s008_c006` |
| 8 | Learning-and-growth KPIs: turnover, internal promotions, illness rate | BSC / HR analytics | 12 | CORE | `ch12_s011_c008` |

### 1.8 Technology (R&D, product and process engineering)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Design products and parts | CAD (Figure 3.9); knowledge work systems with GPU workstations | 2, 3 | CORE | `ch02_s008_c008`, `ch03_s007_c002` |
| 2 | Optimise designs (shapes, configurations) | Genetic algorithms (Boeing wing design; Autodesk) | 11 | CORE | `ch11_s002_c004`, `ch11_s005_c009` |
| 3 | Virtual prototyping with fewer physical prototypes (Volkswagen) | VR/AR; digital twin | 12, 1 | CORE | `ch12_s007_c007`, `ch01_s000_c002` |
| 4 | New product ideas and feature/assortment optimisation | AI for product development in ERP (Table 9.2); AI new products (Table 3.6) | 9, 3 | CORE | `ch09_s001_c008`, `ch03_s009_c001` |
| 5 | Assess the impact of redesigning products on the supply chain | AI supply-chain simulation (Table 9.3) | 9 | CORE | `ch09_s003_c001` |
| 6 | Manage knowledge: build core competencies, R&D document sharing (P&G) | KMS; ECM; collaboration | 2, 3 | CORE | `ch02_s008_c002`, `ch03_s008_c001` |
| 7 | Process improvement and quality engineering (TQM, Six Sigma, BPM) | BPM tools; analytics | 13 | BEYOND | `ch13_s004_c001`, `ch13_s004_c002` |
| 8 | Capture external research and technical knowledge | KWS links to external knowledge bases; enterprise search | 2 | CORE | `ch02_s008_c008`, `ch02_s005_c012` |

### 1.9 Procurement (sourcing and purchasing inputs)
| # | Process / information need | Capability that serves it | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| 1 | Purchase orders and approvals (manual POs cost at least $100 each in overhead) | ERP purchasing; e-procurement | 9, 10 | CORE | `ch09_s001_c005`, `ch10_s011_c000` |
| 2 | Find suppliers, search catalogues, negotiate, pay, arrange transport | Internet procurement; B2B marketplaces (auctions, RFQs, fixed prices) | 10 | SYLLABUS | `ch10_s011_c002`, `ch10_s011_c003` |
| 3 | Supplier collaboration on forecasts, schedules and design | Private B2B network / extranet (VW Group Supply handles 90% of VW purchasing); online SCM collaboration | 9, 10 | CORE | `ch09_s002_c000`, `ch10_s011_c002`, `ch10_s011_c003` |
| 4 | Supplier selection and performance | AI supplier selection from history, performance and market trends (Table 3.6) | 3 | SYLLABUS | `ch03_s009_c001` |
| 5 | Use pooled buying power through standard processes (Coca-Cola across 200 countries) | ERP standard processes | 9 | CORE | `ch09_s001_c005`, `ch09_s001_c006` |
| 6 | Tiered supply visibility (Tier 1, 2, 3) and disruption risk | SCM control tower; what-if analysis | 9 | CORE | `ch09_s001_c010`, `ch09_s002_c003`, `ch09_s002_c004` |
| 7 | Direct versus indirect goods | B2B marketplaces split by direct and indirect goods | 10 | SYLLABUS | `ch10_s011_c003` |
| 8 | Supplier bargaining power: AI can find alternative suppliers, but suppliers also gain from AI | AI-driven SCM (Table 3.7) | 3 | SYLLABUS | `ch03_s009_c002` |
| 9 | Ethical and sustainable sourcing evidence for raw materials | Blockchain chain-of-custody traceability | 6 | CORE | `ch06_s009_c008`, `ch06_s009_c009` |

### 1.10 Cross-unit capability catalogue (for add-ons)
| Capability | What the book says it does | Ch | Tag | chunk_ids |
|---|---|---|---|---|
| AI in ERP (Table 9.2) | Digital assistant, predictive maintenance, anomaly detection, product development, financial forecasting, workflow optimisation | 9 | CORE | `ch09_s001_c008` |
| AI in SCM (Table 9.3) | Vision-based inventory, delivery-route ML, sustainability, demand planning, supply-chain simulation | 9 | CORE | `ch09_s003_c000`, `ch09_s003_c001` |
| AI in CRM (Table 9.4) | Digital assistant, field-service routing, lead conversion and win probability, pricing optimisation, predictive scoring | 9 | CORE | `ch09_s003_c012` |
| Vendor AI suites (Table 9.5) | Salesforce Einstein GPT, Microsoft Dynamics Insights and similar | 9 | CORE | `ch09_s005_c000`, `ch09_s006_c001` |
| SCM control tower and IBP (BYK) | S&OP, demand-driven replenishment, what-if, real-time IoT feeds | 9 | CORE | `ch09_s002_c002`, `ch09_s002_c003` |
| BI / analytics | Predictive and prescriptive analytics, operational intelligence, location analytics, dashboards | 12 | CORE | `ch12_s008_c002`, `ch12_s008_c003`, `ch12_s010_c002` |
| KMS | ECM, LMS, expertise location, KWS | 2 | CORE | `ch02_s008_c002`, `ch02_s008_c006` |
| Branches of AI (Table 11.1) | ML, neural nets, genetic algorithms, NLP, vision, robotics, agents, expert systems, fuzzy logic | 11 | CORE | `ch11_s002_c003` |


## 2. Platform / infrastructure components (mapped to P1–P6 + Hosting)

Laudon's frame: infrastructure = 7 components that must be coordinated (hardware, OS, enterprise apps, data management/storage, networking/telecom, Internet platforms, consulting/system integration) — ch5, ch05_s003_c000, ch05_s003_c001. Infrastructure is "an amalgam" of owned, rented, on-site and cloud parts (ch05_s003_c006).

### 2a. Component map

| Component | Textbook point (paraphrase) | Fits / challenges | Ch | Tag | chunk_ids |
|---|---|---|---|---|---|
| Middleware / enterprise integration | Vendors (IBM, Oracle) sell middleware to link existing applications firm-wide; middleware also passes data from internal DB to web server | P1 fit | 5, 6 | CORE | ch05_s003_c004, ch06_s006_c017 |
| Web services + XML | Loosely coupled components exchanging data via universal web standards; link systems inside the firm or across firms without custom code per partner. Dollar Car Rental built one standard layer instead of a link per partner | P1 fit (the book's "API" concept; "API" as such is barely mentioned) | 5 | CORE | ch05_s007_c002, ch05_s007_c004, ch05_s007_c005, ch05_s007_c006 |
| Legacy integration | Legacy = kept to avoid replacement cost; replacing is "cost-prohibitive and generally not necessary" if integrated. Putting a web front end on a legacy DB costs much less than rebuilding | P1 fit; also a trap (legacy hardest to move to cloud) | 5, 6 | CORE | ch05_s003_c005, ch05_s003_c006, ch06_s006_c018, ch05_s006_c008 |
| EDI / private B2B network / extranet | EDI swaps standard documents (PO, invoice, shipping) computer-to-computer; used for continuous replenishment; increasingly web-enabled. Private B2B network shares design, scheduling, inventory with suppliers. Extranet = site for authorised vendors/suppliers | P1 (B2B) + P6 (supplier portal) | 2, 10 | CORE | ch02_s004_c005, ch10_s011_c001, ch10_s011_c002 |
| Composable ERP | Best-of-breed modules from several vendors made to work "as a platform"; installed one by one | P1 is a prerequisite for this sourcing path | 9 | CORE | ch09_s004_c004 |
| Relational DBMS / database server | Removes redundancy, program–data dependence; leading DBMS IBM Db2, Oracle, SQL Server, SAP HANA | P2 fit | 5, 6 | CORE | ch05_s003_c004, ch06_s003_c000, ch06_s002_c002 |
| Data redundancy & inconsistency problem | File-per-department environment leads to duplicate, conflicting data, inflexibility, poor security | P2 rationale (our Excel/Access estate) | 6 | CORE | ch06_s002_c002 |
| Data governance / information policy | Rules for sharing, standardising, classifying, who updates and who may see data (e.g. only payroll/HR see salaries) | P2 fit (+P3 access rules) | 6 | CORE | ch06_s007_c000 |
| Data quality audit + cleansing | Audit = survey of accuracy/completeness; cleansing fixes and enforces consistency across systems. Most errors come from data input. Monte Carlo survey: >50% of firms say ≥25% of revenue hit by data quality issues; time to resolve up 166% | P2 fit; data-quality trap | 6 | CORE | ch06_s007_c001, ch06_s007_c002, ch06_s007_c003 |
| Master data management | Keurig Green Mountain (80 brands, ~600 varieties) set up an MDM program + governance SaaS + SAP Information Steward | P2 fit (only case-level coverage; no definition section) | 6 | CORE | ch06_s009_c002, ch06_s009_c003 |
| Data warehouse / data mart | Warehouse holds current + historical data extracted (ETL) from operational systems, cleaned, read-only for analysis; marts = subsets per user group | P2/P5 boundary | 6 | CORE | ch06_s006_c003, ch06_s006_c004 |
| Data lake / Hadoop / NoSQL | Lake stores raw data in native format; Hadoop for huge mixed data; NoSQL scales for unstructured data (Yile: 3 s → <0.5 s) | P2/P5; needed for sensor/vision data | 6 | CORE | ch06_s006_c004, ch06_s006_c005, ch06_s005_c000 |
| In-memory computing / analytics platforms | Spark, SAP HANA: hours-to-seconds queries; Power BI, Looker as cloud analytics platforms | P5 fit | 6 | CORE | ch06_s006_c007 |
| BI infrastructure + toolset | Six elements: data, BI infrastructure, BA toolset, managerial users/methods, delivery platform, user interface (dashboards, scorecards). Microsoft Fabric as SaaS all-in-one on a data lake | P5 fit | 12 | CORE | ch12_s007_c002, ch12_s007_c003 |
| Operational intelligence | Real-time BI on IoT/sensor streams with trigger alerts and live dashboards (Schneider truck sensors) | P4 + P5 joint | 12 | CORE | ch12_s010_c002 |
| Cloud AI services | AWS SageMaker, Azure AI (pre-trained models, cognitive services), GCP AutoML/TensorFlow, Salesforce CRM AI (lead scoring, sentiment) | P5 fit (buy vs build AI) | 5 | CORE | ch05_s006_c009, ch05_s006_c010, ch05_s006_c011 |
| AI hardware/software stack | Needs CPU, GPU/TPU, large RAM, data lakes; Linux, open-source frameworks (TensorFlow, PyTorch), GitHub; cloud often easier than in-house. Nvidia ~80% of AI chips | P5 cost driver; challenges on-prem hosting | 5 | CORE | ch05_s009_c000, ch05_s009_c001 |
| Computer vision | ML/deep learning on camera input; manufacturing fault detection (Siemens line inspection, Audi sheet-metal cracks) | P5 (+P4 cameras) — fits our "no computer vision" start | 11 | CORE | ch11_s005_c000, ch11_s005_c002, ch11_s002_c005 |
| RFID / NFC | Tracks pallet, lot or unit; tags from ~7 cents; may need hardware/software upgrades for TB-scale data; vendors sell RFID-ready SCM | P4 fit (inbound/outbound logistics) | 7 | SYLLABUS | ch07_s010_c006, ch07_s010_c007 |
| Wireless sensor networks / IoT | Hundreds–thousands of nodes; uses incl. machinery operation and supply chain monitoring; feeds IoT | P4 fit | 7 | SYLLABUS | ch07_s010_c008, ch07_s010_c009, ch07_s008_c012 |
| Wi-Fi vs private 5G | Private 5G: lower latency, thousands of devices, wider coverage, SIM auth, carrier-managed scaling; Wi-Fi struggles with many devices/large areas (Cleveland Clinic) | P4 design choice | 7 | SYLLABUS | ch07_s009_c003, ch07_s009_c004 |
| Edge computing / Edge AI | Process data near source; send summaries; avoids latency where milliseconds matter, "such as ... manufacturing"; Edge AI runs models on devices | P4/P5/Hosting — missing as explicit option | 5 | CORE | ch05_s006_c010, ch05_s006_c011, ch05_s010_c000, ch05_s010_c001 |
| Corporate network (LAN/WAN, SDN, VPN, UC) | Large firms link many LANs, intranet/extranet servers; SDN central traffic control; VPN = encrypted link over Internet at lower cost; unified comms merges voice/data/IM/video | Underlies P4/P6; not in our list | 7 | SYLLABUS | ch07_s003_c004, ch07_s007_c006, ch07_s007_c004 |
| Identity & access management | IAM gives each user one digital identity and privileges; zero trust + least privilege; access profiles by role (HR clerk vs manager) | P3 fit | 8 | SYLLABUS | ch08_s011_c000, ch08_s010_c005, ch08_s010_c006 |
| Authentication | Passwords weak; tokens, smart cards, biometrics; MFA/2FA, AI-adaptive MFA. Deepfakes may defeat face/voice ID | P3 fit | 8 | SYLLABUS | ch08_s011_c001, ch08_s011_c002, ch08_s011_c003, ch08_s008_c000 |
| Firewall, IDS/IPS, anti-malware, UTM | Firewall filters traffic; IDS alarms; IPS blocks; UTM bundles firewall, VPN, IDS, filtering | P3 fit | 8 | SYLLABUS | ch08_s011_c003, ch08_s011_c006, ch08_s011_c009 |
| Encryption / PKI / TLS | Encrypt stored and transmitted data; public-key, certificates; quantum threat to current encryption | P3 fit | 5, 8 | CORE | ch05_s005_c004, ch08_s011_c009, ch08_s011_c013 |
| IoT security | Huge device counts, long-lived, often unpatchable, low visibility; breach may persist unnoticed | Challenges P4 (needs P3) | 8 | SYLLABUS | ch08_s012_c001 |
| Cloud shared responsibility | In IaaS the provider secures hardware; customer secures OS, apps, data. Hybrid cloud adds complexity; set data jurisdiction, DR, audits in the SLA | Challenges P3 + Hosting | 8 | SYLLABUS | ch08_s012_c001, ch08_s012_c002, ch08_s012_c003, ch08_s012_c004 |
| SOC / MSSP | 24/7 monitoring team; small firms can outsource to a managed security provider | P3 sourcing option | 8 | SYLLABUS | ch08_s011_c016 |
| Mobile platform, BYOD, MDM, DLP | BYOD trades flexibility for risk and IT workload; MDM inventories, updates, wipes devices; DLP tracks where data goes | P6 fit; needs P3 | 5, 8 | CORE | ch05_s004_c002, ch05_s004_c003, ch05_s004_c004, ch05_s011_c000, ch08_s012_c004 |
| Portal / intranet / self-service | Portal = web interface for integrated personalised content; intranet = private site (Marigold: 900 staff, 4 continents); CRM web self-service | P6 fit | 2, 9 | CORE | ch02_s003_c008, ch02_s004_c005, ch09_s003_c006 |
| Blockchain | Tamper-proof distributed ledger; supply-chain traceability (IBM Food Trust); still needs normal security | Optional P2/Procurement add-on | 6, 8 | CORE | ch06_s005_c002, ch06_s005_c003, ch08_s011_c014 |
| Digital twin | Only in passing: ConocoPhillips virtual replicas for scenario tests; RFDS opening case lists it | Possible P5 add-on; thin coverage | 1, 6 | CORE | ch01_s000_c002, ch06_s000_c002 |

### 2b. Missing from our platform (book covers it; no P-feature owns it)

- **Backup, disaster recovery and business continuity**: DR plan (backups, backup sites, cloud DR services; MasterCard duplicate data center); BCP plus business impact analysis decides what to restore first. Fault-tolerant systems for 100% availability. — ch8, ch08_s010_c007, ch08_s010_c008, ch08_s011_c015 **[SYLLABUS]**
- **Resilience and operations**: Uptime Institute data: serious outages +12% (2023 vs 2022); third-party outage causes are software/config 63%, network 35%, cyberattack 20%; ~80% preventable with better management. McDonald's 2024 outage came from a third-party config change. — ch08_s011_c017, ch08_s011_c019 **[SYLLABUS]**
- **Network / connectivity layer** (LAN/WAN, plant Wi-Fi vs private 5G, VPN, SDN, unified comms): P4 assumes it exists. — ch07_s003_c004, ch07_s007_c004, ch07_s007_c006, ch07_s009_c003 **[SYLLABUS]**
- **Edge computing / Edge AI** for plant-floor latency and data volume. — ch05_s006_c011, ch05_s010_c000 **[CORE]**
- **Data warehouse / data lake** as an explicit layer between P2 (master data) and P5 (analytics). — ch06_s006_c003–c005 **[CORE]**
- **IT governance and standardisation**: decision rights, central vs divisional control, cost allocation. Standardising hardware/software lowers TCO. — ch02_s009_c004, ch05_s011_c001, ch05_s011_c006 **[CORE]**
- **Security risk assessment and policy** (expected annual loss = probability × average loss; AUP; IS audit). Example: power failure 30% × $102,500 = $30,750/yr; user error 98% × $20,100 = $19,698/yr. — ch08_s010_c003, ch08_s010_c004, ch08_s010_c008 **[SYLLABUS]**
- **SOC / managed security** as a buy option inside P3. — ch08_s011_c016 **[SYLLABUS]**
- **Green computing** (virtualisation, efficient data centres, e-waste, ESG/carbon reporting software). This is relevant to a battery maker. — ch05_s005_c004, ch05_s005_c005 **[CORE]**
- **Not covered by the book**: OT/industrial control system (SCADA, PLC) security, MES as a named system, and API management or microservices as such. Designers must supply these from outside Laudon.

### 2c. Hosting options and trade-offs

| Option | Textbook point | Trade-offs / numbers | Tag | chunk_ids |
|---|---|---|---|---|
| On-premises (own server room) | Fixed-capacity, owned infrastructure | Can be outgrown, or left idle when the firm shrinks; scalability planning needed. TCO: hardware and software purchase is only ~20% of TCO; a desktop's TCO can reach 3× its price | CORE | ch05_s011_c000, ch05_s011_c003, ch05_s011_c004 |
| Virtualisation (step before cloud) | Many virtual servers on one machine | Servers typically run at 15–20% utilisation; virtualisation lifts this to ≥70%, so fewer machines, less space and energy | CORE | ch05_s006_c000 |
| IaaS | Rent compute and storage, pay per use (AWS S3/EC2) | Customer still secures the OS, apps and data | CORE | ch05_s006_c002, ch08_s012_c002 |
| PaaS | Tools to build and run apps without building infrastructure | (e.g. Shell on Azure + C3 IoT PaaS) | CORE | ch05_s006_c003, ch12_s008_c002 |
| SaaS | Vendor-hosted apps by subscription, run in a browser | Data held on the vendor's servers; needs contracts for availability and security standards | CORE | ch05_s006_c003, ch05_s011_c000, ch05_s011_c001 |
| Public cloud | Provider-owned, multi-tenant | Pros: no capital outlay, elasticity, provider maintains it; >90% of firms use some cloud. Cons: provider controls the data, security worries, outages; for 10,000+ employees it may cost more than in-house; "runaway costs" from pay-per-use; apps may need upgrade or replacement to migrate | CORE | ch05_s006_c005, ch05_s006_c006, ch05_s006_c008 |
| Private cloud | Single-organisation cloud, internal or hosted | Control of data and sovereignty; suits strict privacy/security needs | CORE | ch05_s006_c007, ch05_s006_c010 |
| Hybrid cloud | Core on own infrastructure, public cloud for less critical work or peak load | Most mid/large firms end up here because legacy systems are hardest to move; added security complexity | CORE | ch05_s006_c008, ch05_s006_c009, ch08_s012_c001 |
| Industry (vertical) cloud | Sector-specific cloud services (e.g. Salesforce industry clouds, incl. manufacturing) | Tailored, but narrower | CORE | ch05_s006_c007 |
| Edge | Local processing near sensors, with summaries sent to the cloud | Cuts latency and network load; suits manufacturing | CORE | ch05_s006_c010, ch05_s006_c011 |
| Multicloud | Not discussed as such | Gap | — | — |


## 3. Sourcing options and trade-offs

### 3.1 Options table

| Option | Pros (as textbook states) | Cons / hidden costs | Numbers given | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| **Enterprise-wide ERP suite (single vendor, e.g. SAP, Oracle)** | Thousands of predefined best-practice processes; one shared database with common data definitions; enforces standard practice across sites; vendor maintains and upgrades | Expensive to buy and implement; firm must change its processes to fit the software; heavy customisation degrades performance and undermines integration; high **switching costs** and dependence on the vendor for upgrades; needs data cleansing and organisation-wide data definitions | 2024 Panorama survey (131 users): 27.5% of completed ERP projects over budget, 5.3% significantly over, almost one-third late; most common overrun cause = organisational issues. Gartner: 55–75% of ERP projects miss objectives | 9, 14 | ch09_s001_c003, ch09_s004_c000, ch09_s004_c002, ch14_s007_c003 | CORE |
| **Composable ERP / best-of-breed** | Modules from different vendors chosen per function and installed one at a time; avoids "do-it-all" constraint; can pick a better specialist product (e.g. S/4HANA core + SuccessFactors HR + Ariba + Salesforce CRM) | Textbook calls it "relatively new"; integration across vendors is implied work (see 5.6 web services, ch 8 hybrid-cloud complexity). No cost figures given | none | 9 | ch09_s004_c003, ch09_s004_c004 | CORE |
| **Cloud SaaS (enterprise app as a service)** | Lower installation cost, scalability, flexibility, easier integration; vendor does maintenance and enhancements; pay per subscription or transaction | Data storage and control sit with provider; security worries; outages; renting can cost more than owning over time; "runaway" pay-per-use bills; large firms (10,000+ staff) may pay more than in-house; legacy apps may need major upgrade or retirement before migration; SaaS sprawl | 21.4% of ERP, 87% of CRM systems cloud-based (2024); Carhartt pays >120 SaaS vendors, up from ~60 five years earlier and 20 ten years earlier | 5, 9, 13 | ch05_s006_c006, ch05_s006_c008, ch05_s011_c002, ch09_s004_c003, ch13_s007_c005 | CORE |
| **Package + customisation** | Customisation tailors a package "without destroying the integrity" of it; vendor supplies maintenance; RFP-based evaluation | Loss of control over design: requirements are moulded to the package; if heavily customised, extra programming "may become so expensive" it negates package advantages | Kennametal: $10M over 13 years maintaining ERP with >6,400 customisations, then replaced with plain-vanilla SAP. Tasty Baking planned <5% customisation. Office Depot avoided customisation in Oracle ERP Cloud | 9, 13 | ch09_s001_c003, ch09_s001_c004, ch09_s004_c002, ch13_s007_c005, ch13_s007_c006 | CORE |
| **Custom build in-house (SDLC / waterfall)** | Formal specs and tight control; suits large complex systems | Costly, time-consuming, inflexible; specs frozen early; maintenance consumes a large share of IT budgets | Private-sector projects underestimated by half in budget/time; large software projects run on average 66% over budget, 33% over schedule (McKinsey/Oxford) | 13, 14 | ch13_s007_c000, ch13_s007_c001, ch13_s006_c010, ch14_s007_c000, ch14_s007_c001 | BEYOND |
| **Custom build: prototyping / agile / DevOps** | Rapid, iterative, user feedback; agile sprints of 1–4 weeks deliver a working barebones version early | Hasty prototypes may not scale to large data volumes or many users; continuous testing is time-consuming | sprint length 1–4 weeks | 13 | ch13_s007_c004, ch13_s008_c004 | BEYOND |
| **End-user / citizen development, low-code / no-code** | Cost savings, faster development, lighter backlog, flexibility, innovation; business users know the processes | No-code tools often have limited functionality; risk of "shadow IT" without IT oversight unless governed (Chevron: approved platform, controls, monitoring, 4 months coaching) | Chevron coaching = four months | 13 | ch13_s009_c004, ch13_s009_c006, ch13_s009_c007, ch13_s010_c000 | BEYOND |
| **Open-source software as building blocks** | Free or low cost; flexible; easier customisation; community review | Setup difficulty, poor documentation; compatibility (drivers for proprietary hardware); no warranty or indemnity; unexpected training, data import and hardware costs; security bugs and supply-chain risk | none | 5, 8, 13 | ch05_s006_c011, ch08_s007_c003, ch13_s009_c003, ch13_s009_c004 | CORE |
| **Pre-trained AI models / AI as a Service (AIaaS)** | Scalable, pay-as-you-go, pre-built models and tools, AI-optimised hardware | (vendor data-handling and privacy concerns, see 4.5) | NVIDIA: pretrained models can cut AI development time by up to a year and save hundreds of thousands of dollars | 5, 13 | ch05_s006_c009, ch05_s006_c010, ch13_s011_c002, ch13_s012_c001 | CORE |
| **Outsourcing, domestic** | Access to skills the firm lacks; e.g. a big SCM install may need 30–50 specialists for ~12 months; cheaper to outsource than hire then release | Needs SLA; data outside firm's control adds security vulnerability; caution for competitive-advantage systems | 30–50 people, 12-month example | 5, 8, 13 | ch05_s008_c001, ch08_s003_c001, ch13_s007_c007 | CORE |
| **Outsourcing, offshore** | Cost-driven; world-class skills; programming, testing, maintenance and operations usually offshored (analysis/design kept in-house) | Hidden costs: vendor selection, transition, layoffs/retention, lost productivity and cultural issues, process improvement, contract management; 3–12 months to transfer work; wage inflation eroding savings, some reshoring | India engineer ~$9,000/yr vs US ~$90,000. On a $10M contract hidden costs add 15.2% (best) to 57% (worst): $11.52M–$15.7M. Worst-case lost productivity alone 27% | 5, 13 | ch05_s008_c002, ch13_s007_c007, ch13_s007_c008, ch13_s007_c009, ch13_s007_c010 | CORE |
| **Hosting: public / private / hybrid cloud vs own server room** | Public: no big hardware investment, pay for use; hybrid: own infrastructure for core, public cloud for less critical or peak loads; most midsize/large firms gravitate to hybrid | Legacy systems hardest to move; even AWS/Google/Microsoft/IBM keep critical work private; hybrid adds security complexity; misconception that cloud security is the provider's job | none | 5, 8 | ch05_s006_c006, ch05_s006_c008, ch05_s006_c009, ch08_s012_c001 | CORE |

### 3.2 Customisation cost
- ERP: firms map processes to predefined processes and use vendor **configuration tables** (e.g. track revenue by product line, region or channel); rewriting code is possible but extensive customisation degrades performance and integration. Max benefit requires changing the way the firm works. (ch 9; ch09_s001_c003) **[CORE]**
- Customisation can become so costly it "negate[s] many of the advantages" of packages; if the package can't be customised the firm must change its procedures. (ch 13; ch13_s007_c005, ch13_s007_c006) **[BEYOND]**
- Scope changes and extra customisation are named drivers of ERP delays and overruns. (ch 9; ch09_s004_c000) **[CORE]**
- Benchmarks: Kennametal $10M/13 yrs on >6,400 customisations; Tasty Baking <5% customised; Office Depot none. (ch09_s004_c002, ch09_s001_c004, ch09_s001_c003) **[CORE]**

### 3.3 Switching costs
- Definition: cost in lost time and resources of changing from one supplier or system to a competing one. Strong customer and supplier links raise switching costs and loyalty (customer and supplier intimacy strategy). (ch 3; ch03_s006_c009, ch03_s006_c010) **[SYLLABUS]**
- Smart products raise switching costs: customers are "trapped in the dominant firm's software environment". (ch 3; ch03_s006_c012) **[SYLLABUS]**
- Single-vendor enterprise apps: very costly to switch vendors, and the firm depends on the vendor for upgrades and maintenance. (ch 9; ch09_s004_c002) **[CORE]**
- Legacy systems are kept because replacing them is very costly; they are also the hardest to move to cloud. (ch 5; ch05_s008_c000, ch05_s006_c008, ch05_s003_c005) **[CORE]**
- GDPR data portability is meant to stop consumers being "locked into" a service. (ch 4; ch04_s004_c007) **[CORE]**

### 3.4 TCO components and evaluation
- TCO (Table 5.9): hardware acquisition, software acquisition, installation, training, support, maintenance, infrastructure (networks, backup), **downtime**, space and energy. (ch 5; ch05_s011_c004) **[CORE]**
- Hardware + software purchase is only about **20% of TCO**; a desktop's TCO can reach **3x** its purchase price. Mobile adds airtime, training, help desk and integration costs. (ch 5; ch05_s011_c002, ch05_s011_c003, ch05_s011_c004) **[CORE]**
- TCO falls with centralisation and standardisation (fewer models and packages), and with cloud; departments buying their own kit leads to redundant, incompatible estates. (ch 5; ch05_s011_c006) **[CORE]**
- Rent-vs-buy: cloud often cheaper and scalable, but renting can exceed owning and firms can overspend. Over- vs under-investment both hurt: idle infrastructure is a drag; underinvestment lets competitors win. (ch 5; ch05_s011_c001, ch05_s011_c002) **[CORE]**
- Six-factor competitive-forces model for infrastructure spend: market demand, business strategy, IT strategy and cost (do a TCO), technology assessment, competitor services, competitor IT spend. (ch 5; ch05_s011_c006, ch05_s011_c007, ch05_s011_c008) **[CORE]**
- TCO is incomplete: it ignores benefits, complexity costs and soft or strategic factors. Use portfolio analysis, scoring models and capital budgeting (payback, ROI, NPV, IRR). (ch 14; ch14_s004_c000, ch14_s004_c002, ch14_s005_c001, ch14_s005_c003) **[BEYOND]**
- Costs (Table 14.3): hardware, networking, software, services, personnel. Tangible benefits: productivity, lower operating, clerical and vendor costs, reduced workforce. Intangible: asset utilisation, resource control, planning, flexibility, timely information, customer experience, learning, legal compliance, goodwill, decision making. (ch 14; ch14_s005_c003) **[BEYOND]**
- Commonly missed costs: end-user training, the learning-curve productivity dip, and manager time spent overseeing change. (ch 14; ch14_s005_c003, ch14_s005_c004) **[BEYOND]**
- Portfolio rule: do high-benefit/low-risk first, examine high-benefit/high-risk, avoid low-benefit/high-risk, re-examine low-benefit/low-risk. (ch 14; ch14_s004_c002) **[BEYOND]**

---

## 4. Challenges and traps

### 4.1 Implementation and project risk

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Runaway project | Projects take more time and money than planned or don't work; missing functionality pushed to later releases | Budgets and time underestimated by half; large software projects +66% cost, +33% time; digital transformation: 45% chance of lower profit than expected, 1 in 19 beat expectations; only 20% of firms (≥$500M spend) say they achieved outcomes; ERP: 27.5% over budget, ~1/3 late (Panorama 2024) | Random overrun draw scaled by size | 9, 14 | ch09_s004_c000, ch14_s007_c000, ch14_s007_c001 | CORE |
| Four failure outcomes | Cost overruns, time slippage, technical shortfall, failure to obtain benefits; failed systems unused or need parallel manual workarounds | — | Score each rollout on four axes | 14 | ch14_s007_c001, ch14_s007_c002 | BEYOND |
| Project size | Risk rises with dollars, staff, time and number of units affected; few reliable estimating techniques | ERP: 55–75% miss objectives (Gartner) | Big-bang suite = higher variance | 9, 14 | ch09_s004_c000, ch14_s007_c003 | CORE |
| Low structure / shifting requirements | Fluid, changing requirements or users who can't agree raise risk | — | Scope-change events add cost | 9, 14 | ch09_s004_c000, ch14_s007_c003, ch14_s007_c004, ch14_s006_c001 | CORE |
| Inexperience with technology | Team unfamiliar with hardware, software or DBMS means technical problems and delay | — | Penalty for new tech without skills or partner | 14 | ch14_s007_c004, ch14_s009_c000 | BEYOND |
| ERP go-live disruption | Firms underestimate change needed | Mission Produce: lost track of avocado stock and ripeness, $22.2M drop in quarterly gross profit; Woolworths AU: no store P&L reports for ~18 months after SAP move | Go-live shock to inventory accuracy | 9 | ch09_s004_c001 | CORE |
| Over-customisation | Degrades integration and performance; maintenance burden | Kennametal $10M/13 yrs, 6,400 customisations | Customisation slider raises run cost | 9 | ch09_s001_c003, ch09_s004_c002 | CORE |
| Risky conversion | Direct cutover risky; parallel safe; pilot; phased by function or unit | — | Cutover choice trades speed vs risk | 13 | ch13_s006_c010, ch13_s006_c009 | BEYOND |
| Poor training and documentation | Contributes to system failure | — | Training budget affects adoption | 1, 13 | ch01_s010_c003, ch13_s006_c009 | CORE |
| Poor UI / unusable outputs | Complex screens discourage use; output wrong, late or indigestible | — | Usability lowers adoption | 14 | ch14_s007_c001, ch14_s007_c002 | BEYOND |
| Technical debt / under-investing in ops systems | Time/cost/quality trade-offs accumulate. Southwest prioritised customer-facing tech; 20-year-old crew system patched piecemeal | Southwest Dec 2022: ~17,000 flights cancelled, ~$825M cost, $140M fine, then $1.3B for IT upgrades | Neglected back-office debt triggers crisis | 14 | ch14_s007_c000, ch14_s010_c003, ch14_s010_c005 | BEYOND |
| Radical change risk | Automation and rationalisation low risk, low return; BPR and paradigm shift high return, high failure chance | — | Ambition level sets risk/return | 13 | ch13_s004_c001 | BEYOND |
| Legacy fragmentation | TrueBlue ran 20 overlapping, conflicting legacy finance/HR systems | 20 systems | Starting-estate penalty (our Excel/Access) | 9 | ch09_s000_c000 | CORE |
| Outsourcing hidden costs | See 3.1 | +15.2% to +57% | Contract cost multiplier | 5, 13 | ch05_s008_c002, ch13_s007_c009, ch13_s007_c010 | CORE |
| Cloud runaway cost / sprawl | Pay-per-use bills, overspend, SaaS vendor sprawl | Carhartt 120+ SaaS vendors | Opex creep per round | 5, 13 | ch05_s006_c008, ch05_s011_c002, ch13_s007_c005 | CORE |

### 4.2 Organisational and change management

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Ignoring change management | Changes in how information is used shift power, breed resistance; "a very large percentage" of projects stumble on this | — | Change-mgmt spend reduces resistance | 1, 9, 14 | ch01_s010_c003, ch01_s010_c004, ch09_s004_c000, ch14_s007_c004, ch14_s007_c005 | CORE |
| User resistance / counterimplementation | Voluntary systems are avoided; mandatory ones meet more errors, disruption, turnover, even sabotage. Remedies: participation, training, edicts, incentives, better UI, fix org problems first | — | Resistance meter by unit | 14 | ch14_s009_c007 | BEYOND |
| User-designer communications gap | Different priorities drive users out of the project; high failure risk | — | Low user involvement = requirement misses | 14 | ch14_s007_c006, ch14_s007_c007 | BEYOND |
| Weak management sponsorship | Engaged executive sponsors are a leading success factor; backing secures funding and enforces new procedures | — | Sponsor choice/attention token | 1, 14 | ch01_s010_c004, ch14_s007_c008 | CORE |
| Enterprise and BPM change | Fear, anxiety, resistance by key managers, changed job roles and career paths were bigger threats than design | — | Middle-manager resistance event | 9, 14 | ch09_s004_c000, ch14_s007_c008, ch14_s007_c009 | CORE |
| Neglected organisational impact | Impact analysis traditionally neglected; sociotechnical design and Table 14.5 factors (participation, job design, standards, ergonomics, grievance, health and safety, compliance) | — | Checklist bonus | 1, 14 | ch01_s010_c004, ch14_s009_c008 | CORE |
| Missing learning-curve costs | Training, learning-curve dip and manager time left out of business cases | — | Temporary productivity dip post go-live | 9, 14 | ch09_s004_c000, ch14_s005_c003 | CORE |
| Supply-chain partners must change too | SCM requires multiple organisations to share information and change processes | — | Supplier adoption lag | 9 | ch09_s004_c000, ch09_s004_c001 | CORE |
| IT governance / decentralised buying | Who decides IT: central vs units; departmental buying gives redundant, incompatible kit | — | Governance setting affects TCO | 5, 2 | ch05_s011_c001, ch05_s011_c006, ch02_s009_c004 | CORE |
| Shadow IT | End users run unapproved apps and data without oversight | — | Unchecked low-code = risk events | 13 | ch13_s009_c006 | BEYOND |

### 4.3 Data quality

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Bad data | Inaccurate, untimely or inconsistent data cause wrong decisions, recalls, losses | Data downtime nearly doubled; resolution time +166%; >half of firms say ≥25% of revenue hit (Monte Carlo 2023) | Data-quality index drives decision noise | 6 | ch06_s007_c001 | CORE |
| Most common cause of system issues | Poor data quality outranks bugs and facility failures | Error rates 0.5–30% reported | Base error rate from starting estate | 4 | ch04_s006_c013 | CORE |
| Inconsistent definitions across systems | "Item Number" vs "Product Number", XL vs extra large; duplicate customer records | — | Without MDM, cross-unit reports degrade | 6 | ch06_s007_c001, ch06_s007_c002 | CORE |
| Input errors from web self-service | Misspellings, transposed digits, missing codes rising as customers and suppliers key data directly | — | Portal raises error inflow unless validated | 6 | ch06_s007_c002 | CORE |
| Fix before migration | Audit and cleanse before a new database; CRM needs cleansing; ERP needs organisation-wide data definitions | — | Cleansing task before ERP go-live | 6, 9 | ch06_s007_c002, ch06_s007_c003, ch09_s004_c002 | CORE |
| Wrong data model | If the data model is wrong, systems can't serve the business; Globe and Mail data trapped in mainframe and Access/Excel | — | Excel/Access estate penalty | 6 | ch06_s004_c003 | CORE |
| File-silo problems | Redundancy, inconsistency, program-data dependence, inflexibility, poor security, no sharing | — | Starting-state flaws | 6 | ch06_s002_c001, ch06_s002_c003 | CORE |
| Bullwhip effect | Distorted demand information amplifies up the chain into excess inventory | — | Supplier ordering volatility w/o shared data | 9 | ch09_s001_c012, ch09_s001_c013 | CORE |
| Missing data not missing tools | Southwest had dashboards; failures stemmed from missing data and poor integration | — | BI without integration gives little value | 14 | ch14_s010_c005 | BEYOND |

### 4.4 Security and resilience

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Breach cost | Average breach cost; brand damage | $4.45M average, +15% over 3 years (IBM 2023) | Breach event cost | 8 | ch08_s005_c005 | SYLLABUS |
| Ransomware | Among the most significant threats | Known attacks +~70% in 2023. MGM: $30M demand refused, ~$100M lost revenue, >100 virtual servers encrypted. Change Healthcare paid $22M | Ransomware event; backups reduce downtime | 8 | ch08_s004_c002, ch08_s013_c005, ch08_s013_c006, ch08_s001_c002 | SYLLABUS |
| Insiders and social engineering | User ignorance is single greatest cause; password sharing; social engineering (MGM) | Non-malicious insiders 75% of insider incidents, malicious 25% but costlier | Security training reduces incident odds | 8 | ch08_s006_c003 | SYLLABUS |
| Downtime unrecoverable | Prolonged outage can be permanent | 40% of businesses may not recover from losses not repaired in 3 days | Plant downtime from IT outage | 8 | ch08_s009_c000 | SYLLABUS |
| Legal liability | Failing to protect data invites litigation | Target >$150M settlements | Fine/lawsuit event | 8 | ch08_s009_c000 | SYLLABUS |
| Risk assessment worked example | Probability × loss | Power failure 30%/yr, $5k–$200k (avg $102.5k); embezzlement 5%, avg $25.5k; user error 98%, avg $20.1k | Use as event table | 8 | ch08_s010_c003, ch08_s010_c004 | SYLLABUS |
| Unpatchable software / zero-days | Zero defects impossible; little time between patch and exploit | — | Patch cadence choice | 4, 8 | ch04_s006_c013, ch08_s007_c000, ch08_s007_c003 | CORE |
| Software supply-chain attack | Malicious code via trusted updates, open-source, stolen signing keys | — | Vendor-compromise event (hits composable more) | 8 | ch08_s007_c003 | SYLLABUS |
| IoT / plant devices | Huge scale, identical devices, long life, hard or impossible to upgrade, little visibility; breaches persist unnoticed | — | P4 IoT widens attack surface | 8 | ch08_s012_c001 | SYLLABUS |
| Mobile devices | Easy to lose; hold sensitive data; gateway to internal systems | >80% of orgs saw mobile-targeted attacks (2023); Kaspersky +50% | P6 mobile risk; MDM mitigates | 5, 8 | ch05_s011_c000, ch08_s004_c004, ch08_s003_c002 | CORE |
| Cloud/hybrid security | Customer must configure, manage identity, protect workloads; hybrid adds complexity; belief that cloud security is provider's job | — | Misconfiguration event | 8 | ch08_s012_c001 | SYLLABUS |
| Outages from human error / config | Serious outages +12% in 2023; provider outages: software/config 63%, network 35%, attacks 20%; ~80% preventable by better management | See left | Ops-maturity reduces outages | 8 | ch08_s011_c019, ch08_s011_c020 | SYLLABUS |
| Cloud provider outage | AWS (June 2023), Microsoft 365 (~6 hr), Oracle OCI multi-day | — | Vendor outage event | 4 | ch04_s006_c012 | CORE |
| Partner data outside control | Outsourcing or partnering puts data on others' networks | — | Outsourcing raises breach odds | 8 | ch08_s003_c001, ch08_s003_c002 | SYLLABUS |

### 4.5 AI risks

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Hallucination | Incorrect output presented as fact; false positives/negatives | GenAI chatbots hallucinated up to 27% of the time; factual errors in 46% of responses (2023 estimates) | AI assistant error rate | 11 | ch11_s007_c000 | CORE |
| Lack of transparency | Black-box models; liability hard to assign; EU AI Act and revised Product Liability Directive make AI provider a manufacturer | — | Explainability add-on | 11, 4 | ch11_s007_c001, ch04_s008_c000, ch04_s008_c001 | CORE |
| Bias | Training-data, algorithmic, cognitive bias; Amazon dropped biased hiring tool | — | HR AI screening bias event | 11 | ch11_s007_c002, ch11_s007_c003 | CORE |
| AI-enabled attacks | GenAI phishing (WormGPT, FraudGPT), deepfakes defeat voice/face ID, prompt injection/jailbreak; ~100 malicious models on HuggingFace | ~100 models | AI raises phishing success | 11, 8 | ch11_s007_c003, ch08_s008_c000, ch08_s008_c001, ch08_s008_c002 | CORE |
| Data leakage via prompts | User inputs may enter training data; vendor retention policies opaque | — | Data leak if no private AI service | 11 | ch11_s007_c009 | CORE |
| Job loss and inequality | Affects manufacturing and white-collar jobs; skills gaps | ~2/3 of US/EU jobs exposed, ~1/4 fully automatable; 97M new jobs projected by 2025 | Workforce morale/retraining cost | 11, 4 | ch11_s007_c004, ch11_s007_c005, ch11_s008_c002, ch04_s008_c008 | CORE |
| Energy and water | AI search 5–10x power; data-centre electricity >2x by 2030; 450M gallons/day water by 2030 | See left | ESG score / energy cost for AI | 11 | ch11_s007_c006 | CORE |
| Unrealistic AI expectations | Firms not shaping IT get poor results, "especially true" for AI | — | Expectation-gap penalty | 3 | ch03_s011_c001 | SYLLABUS |

### 4.6 Ethics, privacy, legal

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| GDPR obligations | Opt-in consent, DPO, privacy by design, data minimisation, right to be forgotten, portability, 72-hour breach report | Fines up to $20M or 4% of global revenue | EU customer group requires compliance | 4 | ch04_s004_c007, ch04_s004_c008 | CORE |
| GDPR applies to AI | Applies wherever AI processes personal data | — | AI + customer data triggers compliance | 4 | ch04_s004_c008 | CORE |
| Employee monitoring | Productivity vs privacy; workforce displacement vs employer duty | — | Monitoring add-on with morale cost | 4 | ch04_s003_c006 | CORE |
| Facial recognition without consent | Clearview AI fined and banned in EU states | 50B+ images | Computer vision on staff needs consent | 11 | ch11_s007_c009 | CORE |
| Software liability | Embedded software (cars, robots) treated as product, strict liability; Boeing 737 Max; EULAs limit vendor liability | — | Robotics/automation defect liability | 4 | ch04_s007_c001 | CORE |
| System quality | How much testing is enough; poor data quality the commonest cause | 0.5–30% error rates | Quality vs speed trade-off | 4 | ch04_s006_c012, ch04_s006_c013 | CORE |
| Health (RSI, CVS) | Ergonomic workstation design needed | RSI up to 1/3 of workforce; CTS 1–3%/yr; CVS ~90% of 3h+/day screen users | Ergonomics in rollout | 4 | ch04_s008_c011 | CORE |
| Work-life boundaries | Mobile computing erodes boundaries | — | Mobile portal morale effect | 4 | ch04_s008_c009 | CORE |
| OSS licensing | No warranty or indemnity; user bears compliance | — | Legal risk on custom builds | 13 | ch13_s009_c004 | BEYOND |

### 4.7 Strategy traps

| Trap | Textbook description | Numbers | Sim modelling idea | Ch | chunk_ids | Tag |
|---|---|---|---|---|---|---|
| Advantage not sustainable | Competitors copy; strategic systems become survival necessities (SABRE, ATMs, FedEx tracking) | — | Advantage decays per round | 3 | ch03_s010_c000, ch03_s011_c000, ch03_s011_c001 | SYLLABUS |
| Misalignment | Aligned firms more profitable; "most businesses get it wrong" | — | Strategy–investment fit score | 3 | ch03_s011_c001 | SYLLABUS |
| Right strategy, poor execution | Spotify podcasting stumble, then cut staff and pivoted | — | Strategy change charge | 3 | ch03_s010_c000, ch03_s011_c000 | SYLLABUS |
| Wrong investment focus | Southwest spent on customer-facing tech, neglected operations | $2B five-year plan; meltdown ~$825M | Balance front vs back office | 14 | ch14_s010_c003, ch14_s010_c005 | BEYOND |
| Over- or under-investing in infrastructure | Idle capacity vs losing to rivals; scalability limits | — | Capacity sizing choice | 5 | ch05_s011_c000, ch05_s011_c001 | CORE |
| Outsourcing core advantage | Be cautious outsourcing apps that give competitive advantage | — | Outsourced differentiator loses edge | 13 | ch13_s007_c009 | BEYOND |


## 5. Real company cases usable as short in-game examples

Grouped by theme. One-liners are paraphrased; numbers are as the book gives them. "OC" = opening case, "CC" = chapter-ending case, "SC" = Spotlight case, "RW" = Real-World Scenario (career section); "text" = in-text example.

### 5a. ERP / enterprise suite: wins, failures, customisation

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| TrueBlue (OC) | 9 | Firm infra / suite ERP | Replaced about 20 incompatible legacy systems with Oracle Cloud ERP + HCM + ERP Analytics. Result: one central data source, AI-assisted decisions, lower operating cost. | ch09_s000_c000, ch09_s000_c001, ch09_s000_c003 | CORE |
| Tasty Baking (text) | 9 | Suite ERP, low customisation | Mapped its processes onto SAP's built-in processes and planned to customise less than 5% of the system. | ch09_s001_c004 | CORE |
| AbbVie (text) | 9 | Suite ERP, standardisation | Moved more than 50 legacy systems at more than 100 sites onto one global SAP ERP. Country dashboards now give root-cause visibility. | ch09_s001_c006 | CORE |
| Kennametal (text) | 9 | Trap: over-customisation | Spent $10M over 13 years maintaining an ERP with more than 6,400 customisations, then switched to plain-vanilla SAP and changed its processes to fit. | ch09_s004_c002 | CORE |
| Mission Produce (text) | 9 | Trap: go-live failure | After its Nov 2021 ERP go-live it lost track of avocado stock and ripeness and had to buy fruit elsewhere. Gross profit fell $22.2M in the quarter. | ch09_s004_c001 | CORE |
| Woolworths Australia (text) | 9 | Trap: undocumented processes / data | After moving from a home-grown ERP to SAP, it could not produce store-level weekly P&L for nearly 18 months. | ch09_s004_c001, ch09_s004_c002 | CORE |
| Happy Feet International (CC) | 14 | Change management, ERP + TMS | NetSuite ERP was hard because long-tenured staff resisted and old processes were undocumented. Kuebix TMS saved more than $1M. Inventory counts fell from monthly to twice a year. | ch14_s007_c009, ch14_s007_c010, ch14_s007_c011 | BEYOND |
| Skullcandy (RW) | 9 | Cloud suite ERP for growth | SAP Business ByDesign (cloud) covers finance, SCM, SRM, HR and CRM. Nearly 80% of transactions are automated from point of sale to delivery. 300 staff. | ch09_s006_c002, ch09_s006_c003 | CORE |
| Carter's (RW) | 13 | Finance / process redesign | Replaced heavily manual finance systems with a centralised ERP so finance could move from processing transactions to analysis. | ch13_s013_c000, ch13_s013_c001 | BEYOND |
| SAP S/4HANA + SuccessFactors + Ariba + Salesforce (text example) | 9 | Composable ERP | The book's illustration of composable ERP: a core ERP combined with best-of-breed HR, procurement and CRM modules, installed one at a time. | ch09_s004_c004 | CORE |

### 5b. Supply chain, logistics, procurement

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| BYK (ALTANA) (SC) | 9 | Inbound/Ops planning (chemicals maker) | Isolated legacy demand-planning systems hurt forecast accuracy. SAP IBP gave one "source of truth" for S&OP, demand, supply and inventory. About 2,500 staff, plants worldwide. | ch09_s002_c002, ch09_s002_c003, ch09_s002_c004 | CORE |
| Walmart (text) | 3, 9 | Outbound/replenishment, pull model | Point-of-sale data triggers orders straight to suppliers (continuous replenishment). The book's classic low-cost and pull-based supply chain example. | ch03_s006_c004, ch03_s006_c005, ch09_s001_c016 | SYLLABUS/CORE |
| UPS ORION (text) | 1 | Outbound logistics AI | An AI route optimiser that saves about 100 million miles and 10 million gallons of fuel a year. | ch01_s007_c009, ch01_s008_c000 | CORE |
| Schneider National (text) | 12, 13 | Outbound logistics / IoT, business model | Truck and trailer sensors feed operational intelligence (for example, where to refuel). Its systems also let it start a logistics-for-others business (paradigm shift). | ch12_s010_c002, ch13_s004_c002 | CORE/BEYOND |
| ConocoPhillips (OC) | 1 | Ops/maintenance spares, IoT, digital twin | Some spare parts had lead times of at least 30 weeks. It 3D-prints parts, and uses IoT sensors, digital twins, AI/ML and RPA. | ch01_s000_c000, ch01_s000_c001, ch01_s000_c002 | CORE |
| Unilever (CC) | 6 | Procurement traceability / supplier data | Uses Green Token blockchain to trace palm oil origin. Hard parts: getting suppliers to share data, and linking different blockchains. | ch06_s009_c005, ch06_s009_c008, ch06_s009_c011, ch06_s009_c012 | CORE |
| Deutsche Telekom Services Europe / Avnet / Kraft Heinz (CC, Celonis) | 13 | Procurement and finance process mining | Process mining found €66M in procure-to-pay leakage at DTSE and freed €6M of working capital at Avnet (early supplier deliveries). Kraft Heinz cut overdue payments by 30%. | ch13_s013_c003, ch13_s013_c004, ch13_s013_c005 | BEYOND |
| Dundee Precious Metals (RW) | 7 | Plant connectivity / RFID | Underground Wi-Fi and RFID track workers, equipment and ore. It expects 10–15% higher profit per miner. | ch07_s011_c000, ch07_s011_c001 | SYLLABUS |

### 5c. Operations: plant IoT, computer vision, predictive maintenance, robotics

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| Audi (text) | 11 | Ops quality / computer vision | Computer vision finds tiny cracks in sheet-metal parts in seconds. | ch11_s002_c004, ch11_s002_c005 | CORE |
| Amazon robotics (text) | 11 | Ops/warehouse robotics | Computer-vision and ML robots work safely alongside humans. Containerised storage brings goods to workers. | ch11_s002_c005 | CORE |
| Siemens (text, table) | 6 | Predictive maintenance | Uses big data and AI to monitor factory equipment, predict downtime and optimise production. | ch06_s006_c002 | CORE |
| Royal Dutch Shell (text) | 12 | Predictive maintenance on PaaS | Uses Azure plus the C3 IoT PaaS to predict when compressors and valves need maintenance. | ch12_s008_c002 | CORE |
| Shell Deer Park refinery (CC) | 13 | Citizen development / maintenance | Engineers built a low-code app to replace paper pump-repair records, aiming to cut repair time 50%. Shell has more than 4,000 citizen developers under federated governance. | ch13_s009_c009, ch13_s009_c010 | BEYOND |
| BionicWorkplace (text, table) | 2 | Human–robot collaboration | A collaborative workstation for short custom runs. Cameras and sensors sequence tasks between worker and robot arm. | ch02_s005_c013, ch02_s005_c014 | CORE |
| Toyota Motor North America (OC) | 2 | Collaboration / IT service desk / KM | Ran virtual plant inspections over Teams with an iPad cart. Its AgentAsk GenAI help desk saved more than 70,000 hours in a year. | ch02_s000_c000, ch02_s000_c001, ch02_s000_c002 | CORE |
| John Deere (text) | 3 | Smart products / service | Tractors carry radar, GPS and hundreds of sensors, turning the product into an information-intensive service. | ch03_s006_c012 | SYLLABUS |

### 5d. Sales, marketing, service (CRM, e-commerce)

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| MillerKnoll (CC) | 9 | Sales & marketing CRM (SaaS) | Salesforce gives one view of each customer across channels. Marketing Cloud and Journey Builder personalise campaigns by brand. | ch09_s006_c005, ch09_s006_c006 | CORE |
| Faciliteq (RW) | 1 | Sales force automation | A distributor with a confused sales team adopted Salesmate CRM so reps can track the whole pipeline. | ch01_s013_c000, ch01_s013_c001 | CORE |
| PepsiCo (OC) | 3 | Product differentiation via AI | Built the AI "Doritos Silent" for gamers. Its managers also use custom iPads for pricing, planograms and deliveries. | ch03_s000_c000, ch03_s001_c001, ch05_s004_c000 | SYLLABUS |
| Signet Jewelers (OC) | 13 | Omnichannel and AI replenishment | E-commerce was about 8% of revenue before it went virtual. Getting 2,000+ store consultants selling virtually was hard. It is piloting AI forecasting and replenishment. | ch13_s002_c000, ch13_s002_c001 | BEYOND |
| Chewy (OC) | 10 | B2C + B2B e-commerce | Combines a consumer store with B2B services for vets in one ecosystem. | ch10_s001_c003 | SYLLABUS |
| H&M / Zara (CC) | 3 | AI across a value chain | AI for trend forecasting, design, RFID tags and sizing. Risk: AI could make products less creative and individual. | ch03_s012_c003, ch03_s012_c005, ch03_s012_c006, ch03_s012_c009 | SYLLABUS |

### 5e. Data, BI, cloud, infrastructure

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| Keurig Green Mountain (RW) | 6 | Master data / data governance | Data on 80 brands and about 600 products was inconsistent, and fixes were not sent back to the source. It added MDM, governance SaaS and SAP Information Steward. | ch06_s009_c001, ch06_s009_c002, ch06_s009_c003 | CORE |
| Royal Flying Doctor Service (OC) | 6 | Cloud DB, offline sync | Oracle Autonomous DB on OCI with GoldenGate for offline use. Peak workloads run 3x faster and data costs fell about 20%. | ch06_s000_c001, ch06_s000_c002 | CORE |
| QRyde (OC) | 5 | Cloud migration | Its outdated hardware and software could not scale, so it moved to Oracle Cloud Infrastructure with AI. | ch05_s000_c000, ch05_s000_c003 | CORE |
| Protocall / AWS migration figures (text) | 5 | Cloud TCO evidence | Protocall cut costs 45% on Azure. AWS says migrated firms report 51% lower operating cost and 94% less unplanned downtime (vendor-reported figures). | ch05_s012_c002 | CORE |
| Southwest Airlines (CC) | 14 | Trap: technical debt | Its old SkySolver crew scheduler failed in Dec 2022. The meltdown cost about $825M plus a $140M fine, and Southwest is now spending $1.7B on technology and cloud. | ch14_s010_c003, ch14_s010_c004, ch14_s010_c005, ch14_s010_c006 | BEYOND |
| Fulton County Schools (OC) | 12 | BI / balanced scorecard | Consolidated scattered data into a warehouse with uniform standards, using Power BI dashboards and a balanced scorecard. | ch12_s000_c000, ch12_s000_c001 | CORE |
| Land O'Lakes (SC) | 12 | Predictive/prescriptive AI | Appointed its first CTO in 2018 and is turning a 400-page agronomy guide into a GenAI advisor. Old equipment and weak rural internet slow adoption. | ch12_s008_c005, ch12_s008_c006, ch12_s009_c000 | CORE |
| People.ai (text) | 5 | Outsourcing | Outsourced development and back office to an Eastern European provider and had a team of more than 25 running in a month. | ch05_s008_c001, ch05_s008_c002 | CORE |

### 5f. Security, outages, ethics, AI risk

| Company | Ch | Theme | One line | chunk_ids | Tag |
|---|---|---|---|---|---|
| Change Healthcare (OC) | 8 | Ransomware via missing MFA | Attackers got in through a remote-access app without multifactor authentication. It reportedly paid a $22M ransom, and the data was still leaked. | ch08_s001_c000, ch08_s001_c001, ch08_s001_c002 | SYLLABUS |
| MGM Resorts (CC) | 8 | Social engineering at the help desk | A phone call to the IT help desk led to a network-wide breach. About $100M in lost revenue plus class actions over stolen customer data. | ch08_s013_c003, ch08_s013_c005, ch08_s013_c006 | SYLLABUS |
| MOVEit (text) | 8 | Vendor software flaw / patching | A zero-day SQL injection in a file-transfer product hit more than 2,560 organisations and about 40M people. | ch08_s007_c002 | SYLLABUS |
| McDonald's (text) | 8 | Third-party configuration outage | In Mar 2024 a supplier's configuration change caused a global outage, and many stores could not take orders. | ch08_s011_c017 | SYLLABUS |
| Uptime Institute (SC) | 8 | Outage causes | 63% of third-party outages come from software or configuration errors. Nearly 80% of operators say better procedures would have prevented their last outage. | ch08_s011_c017, ch08_s011_c019, ch08_s011_c020 | SYLLABUS |
| Target (text) | 8 | Breach liability | Paid more than $150M to settle claims over its payment-system hack. | ch08_s009_c000 | SYLLABUS |
| Volkswagen (text, Table 4.1) | 4 | Ethics failure | Emissions fraud. VW obtained $365M in settlements from executives it sued. | ch04_s002_c002, ch04_s002_c003 | CORE |
| Boeing 737 MAX (text) | 4 | Software liability in machines | Admitted full responsibility for the 2019 crash caused by faulty software. Software built into machines is more likely to be treated as a product. | ch04_s007_c000 | CORE |
| Cementos Argos (RW) | 4 | Privacy governance (manufacturer) | A cement maker in 16 countries set up a dedicated privacy and data-analysis function to support better decisions. | ch04_s009_c000 | CORE |
| Apple Intelligence (SC) | 11 | GenAI hallucination risk | Apple's CEO admitted the AI is "not 100 percent" free of hallucination. Apple's approach is on-device processing for privacy. | ch11_s007_c012, ch11_s007_c013, ch11_s007_c014 | CORE |
| Goldman Sachs / WEF figures (CC "Is AI Coming for Your Job?") | 11 | AI and jobs | Goldman: AI could replace the equivalent of 300M jobs, with admin tasks 46% exposed. WEF: 85M jobs lost vs 97M created. | ch11_s008_c002, ch11_s008_c003 | CORE |

### Gaps

- No lithium-ion battery or cell-maker case. The closest analogues are BYK (multi-plant chemicals maker), Kennametal (industrial tools), ConocoPhillips (spares, IoT, digital twin), Siemens and Audi (plant AI), and Dundee (connectivity in a harsh environment).
- No named case on MES or plant-floor integration, and none on a custom-build failure.


## 6. Design concepts available only outside the core eight chapters

Core chapters = 1, 2, 4, 5, 6, 9, 11, 12. "Touch" means how far a core chapter covers the idea: **none**, **passing** (a mention or case), or **partial** (a real section, though not the full framework).

| Design concept (sim use) | Where the book develops it | Tag | Core chapter touch | Core chunk_id(s) |
|---|---|---|---|---|
| Four competitive strategies, Table 3.4 (strategy pick) | Ch 3, `ch03_s006_c009` | SYLLABUS | **Partial.** Ch 1 lists six strategic business objectives (operational excellence; new products/business models; customer and supplier intimacy; decision making; competitive advantage; survival), with low-cost producer named. These are objectives, not Laudon's four strategies. | `ch01_s005_c000`, `ch01_s005_c002`, `ch01_s005_c003` |
| Value-chain model and the per-unit AI table (Fig 3.9, Table 3.6) | Ch 3, `ch03_s007_c000`, `ch03_s009_c001` | SYLLABUS | **None.** "Value chain" appears in core chapters only as a carbon-target phrase in a ch 6 case. Ch 2 functional processes (Table 2.1) and ch 9 ERP processes (Table 9.1) are the core stand-ins. | `ch06_s009_c006`; stand-ins `ch02_s002_c001`, `ch09_s001_c005` |
| Porter's competitive forces; AI and the forces (Table 3.7) (customer and supplier responses) | Ch 3, `ch03_s009_c002` | SYLLABUS | **Passing.** Ch 5 applies a competitive-forces model to *how much to spend on IT infrastructure*. | `ch05_s011_c006` |
| Switching costs (lock-in) | Ch 3, `ch03_s006_c009` | SYLLABUS | **Partial.** Ch 9 says single-vendor enterprise apps create switching costs. | `ch09_s004_c001`, `ch09_s004_c002` |
| Synergies, core competencies, network strategies, business ecosystems | Ch 3, `ch03_s008_c000`, `ch03_s008_c001` | SYLLABUS | **Passing.** Ch 2 covers knowledge-based core competencies under KM. | `ch02_s008_c000` |
| Organisational resistance and culture (why IT changes fail politically) | Ch 3 (3.1–3.3) | SYLLABUS | **Partial.** Ch 1 complementary assets: organisational and management capital. Ch 12 notes forces inside firms resist major change. Ch 9 says the most common reason for ERP overruns is organisational issues. | `ch01_s010_c001`, `ch12_s006_c001`, `ch09_s004_c000` |
| Security threats, controls, risk assessment, DR/BCP, IAM (P3) | Ch 8 (see section 2) | SYLLABUS | **Partial.** Ch 4 defines computer crime and abuse. Ch 11 covers AI cybersecurity risks (spear phishing, deepfakes). Ch 6 lists poor data security as a file-environment flaw. Ch 2 names the CSO role. Controls, risk assessment and DR are not in core chapters. | `ch04_s008_c000`, `ch04_s008_c001`, `ch11_s007_c003`, `ch11_s007_c004`, `ch06_s002_c002`, `ch02_s009_c002` |
| Networking, wireless, RFID, private 5G (P4 connectivity) | Ch 7, `ch07_s010_c006`, `ch07_s009_c003` | SYLLABUS | **Partial.** Ch 1 and ch 5 cover IoT conceptually, and ch 12 covers operational intelligence on sensor streams. RFID mechanics and network design are ch 7 only. | `ch01_s009_c000`, `ch01_s009_c001`, `ch12_s010_c002` |
| EDI, private B2B networks, B2B marketplaces (supplier integration) | Ch 10, `ch10_s011_c001`, `ch10_s011_c003` | SYLLABUS | **Passing.** Extranets are defined in ch 1 and ch 2. Ch 9 covers web-enabled SCM collaboration with suppliers. EDI itself is not in core chapters. | `ch01_s007_c005`, `ch02_s004_c004`, `ch09_s002_c000` |
| Build vs buy, SDLC, prototyping, end-user / low-code development (sourcing choice) | Ch 13 | BEYOND | **Partial.** Ch 5 (5.8) lists three external sources: packages, SaaS/PaaS and outsourced custom development, with SLA and offshore notes. Ch 9 covers package customisation (Tasty Baking under 5%) and composable ERP. In-house build methods (SDLC, prototyping, low-code) are not covered. | `ch05_s008_c000`, `ch05_s008_c001`, `ch05_s008_c002`, `ch09_s001_c003`, `ch09_s001_c004`, `ch09_s004_c004` |
| Business process redesign / BPM, Six Sigma, TQM | Ch 13, `ch13_s004_c001` | BEYOND | **Passing.** ERP requires conforming processes to the package (ch 9). ConocoPhillips and Capital One redesigned processes (ch 1 cases). Ch 4 covers BPR's job-loss angle. | `ch09_s001_c003`, `ch01_s000_c003`, `ch04_s008_c008` |
| Business case, capital budgeting, ROI of projects | Ch 14 | BEYOND | **Partial.** TCO is a full core topic in ch 5 (Table 5.9). Ch 12 Table 12.2 values improved decisions. Project-level business cases are not covered. | `ch05_s011_c002`, `ch05_s011_c003`, `ch12_s005_c001` |
| Project risk factors, failure rates, project management, change management, user resistance and counterimplementation | Ch 14 | BEYOND | **Partial.** Ch 9 gives ERP overrun data (Panorama 2024: 27.5% over cost, almost one-third late, mostly organisational causes) and notes the organisational learning needed. Risk frameworks are not covered. | `ch09_s004_c000`, `ch09_s004_c001` |
| Outsourcing (domestic and offshore) | Ch 13 and ch 5 | CORE | **Partial.** Ch 5 is core: outsourcing, SLAs, offshore development. Capital One reversed from 70–75% outsourced. Detailed hidden-cost figures sit in ch 13. | `ch05_s008_c000`, `ch05_s008_c001`, `ch01_s013_c004` |
| TCO, cloud/SaaS hosting trade-offs | Ch 5 | CORE | Full core coverage. | `ch05_s011_c002`, `ch05_s006_c005` |
| Balanced scorecard, KPIs (BSC tilt) | Ch 12 | CORE | Full core coverage. | `ch12_s011_c007`, `ch12_s011_c008` |
| Ethics, privacy, GDPR, AI regulation | Ch 4, ch 11 | CORE | Full core coverage. | `ch04_s004_c007`, `ch04_s008_c000` |

**Upshot for course fit:** two simulation pillars rest on non-core text. The strategy pick (Table 3.4) and the security platform feature (P3) are SYLLABUS material, and core chapters only touch them. Sourcing (build vs buy) and rollout risk or change management are BEYOND material, though ch 5.8, ch 9.5 and ch 9's ERP overrun data give a usable core subset. In-game, a short primer card for each of these four would keep a core-eight class from being blind-sided.
