<div align="center">
  <img src="docs/assets/omnitrace-preview.svg" alt="OMNITRACE dark intelligence workspace preview" width="100%" />
  <br />
  <h1>OMNITRACE</h1>
  <p><strong>Open-Source Intelligence & Cyber Investigation Workspace</strong></p>
  <p>Follow public signals. Organize leads. Preserve context. Keep conclusions evidence-led.</p>
  <p>
    <a href="https://github.com/raxwqx/OMNITRACE"><img src="https://img.shields.io/badge/version-0.7.1-9cffb5?style=for-the-badge&labelColor=101713" alt="Version 0.7.1" /></a>
    <img src="https://img.shields.io/badge/Python-3.11%2B-9bdcff?style=for-the-badge&logo=python&logoColor=white&labelColor=101713" alt="Python 3.11 or newer" />
    <img src="https://img.shields.io/badge/FastAPI-API-9cffb5?style=for-the-badge&logo=fastapi&logoColor=white&labelColor=101713" alt="FastAPI" />
    <img src="https://img.shields.io/badge/UI-Turkish%20%2F%20English-c5a6ff?style=for-the-badge&labelColor=101713" alt="Turkish and English UI" />
    <img src="https://img.shields.io/badge/License-MIT-f3d58a?style=for-the-badge&labelColor=101713" alt="MIT License" />
  </p>
  <p>
    <a href="#-features">Features</a> ·
    <a href="#-quick-start">Quick start</a> ·
    <a href="#-screens-and-modules">Modules</a> ·
    <a href="#-api-examples">API examples</a> ·
    <a href="#-security-and-responsible-use">Responsible use</a> ·
    <a href="README.tr.md">Türkçe</a>
  </p>
</div>

> **Preview note:** The image above is an illustrative interface preview based on the current OMNITRACE layout, not a live screenshot. The app runs locally in your browser.

OMNITRACE is a modular starter workspace for **authorized, public-source OSINT research**. It brings identity leads, IP and domain context, indicator triage, analyst utilities, and investigation notes into one bilingual interface. The goal is not to magically identify people; it is to help analysts structure leads, record context, and keep uncertainty visible.

**Current release:** `v0.7.1` · **Platform:** local-first web application · **Backend:** FastAPI · **Database:** SQLite by default, PostgreSQL supported

---

## 🧭 Contents

- [Why OMNITRACE?](#-why-omnitrace)
- [Features](#-features)
- [Screens and modules](#-screens-and-modules)
- [Architecture](#-architecture-at-a-glance)
- [Quick start](#-quick-start)
- [Docker and PostgreSQL](#-docker-and-postgresql)
- [API examples](#-api-examples)
- [Testing](#-testing)
- [Project structure](#-project-structure)
- [Security and responsible use](#-security-and-responsible-use)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)
- [License](#-license)

## 🧩 Why OMNITRACE?

OSINT work can get scattered across browser tabs, terminal commands, text files, and case notes. OMNITRACE gives those small tasks a shared workspace with a consistent workflow:

1. **Collect a lead** from a public source or a user-provided indicator.
2. **Inspect the context** with focused parsing and lookup helpers.
3. **Record scope and notes** in the investigation workspace.
4. **Export or reuse results** in JSON, CSV, Markdown/JSON case reports, or quick reports.
5. **Keep uncertainty explicit.** A candidate is a lead, not a verified conclusion.

### Design principles

- **Passive-first:** no port scanning, exploitation, or arbitrary URL fetching.
- **Evidence-aware:** distinguish a candidate, a parsed value, and a verified fact.
- **Local-first:** the interface and analyst utilities are designed for local use.
- **Bilingual:** Turkish and English interface labels.
- **Modular:** a foundation for carefully scoped provider adapters and future case workflows.

## ✨ Features

| Module | What it does | Important boundary |
|---|---|---|
| **Identity Intelligence** | Generates candidate public-profile URLs from a fixed provider registry; supports platform selection and recent search history. | URLs are not automatically checked. Username similarity does not establish identity. |
| **IP Intelligence** | Validates IPv4/IPv6 and classifies global, private, loopback, and reserved ranges; links to public RDAP records. | No guaranteed geolocation, ownership, reputation, or safety verdict. |
| **Domain & DNS** | Bounded A, AAAA, MX, NS, and TXT lookups, with RDAP and Certificate Transparency search links. | DNS needs network access and may time out or return no records. |
| **Domain Registry (RDAP)** | Retrieves bounded public RDAP registration metadata for a domain: registrar entities, events, nameservers, statuses, and DNSSEC signing flag. | Registry records may be redacted, stale, or incomplete; they do not prove who operates a site. |
| **Email authentication (SPF/DMARC)** | Summarizes public SPF and DMARC TXT policies for a domain, including the SPF `all` qualifier and DMARC `p`/`sp`/`pct` values. | Self-published DNS policies do not by themselves prove sender legitimacy or domain security. |
| **Passive subdomain discovery** | Uses public Certificate Transparency records to discover certificate-listed names. | Does not probe discovered hosts. Public records may be incomplete or stale. |
| **Email domain check** | Validates email syntax and checks whether the domain publishes public MX records. | Does not verify a mailbox or prove that a person controls it. |
| **URL inspector** | Parses HTTP(S) URL components locally and highlights basic indicators. | The submitted URL is not fetched by this tool. |
| **Hash identifier** | Recognizes common hexadecimal digest lengths and offers optional external lookup links. | Length-based algorithm identification can be ambiguous; reputation is not queried automatically. |
| **Bulk IOC triage** | Classifies and deduplicates up to 100 IPs, CIDRs, ASNs, MACs, CVEs, domains, URLs, email addresses, and common hashes. | Classification is a helper, not a threat verdict. |
| **Indicator Watchlist** | Saves IPs, CIDRs, ASNs, MACs, CVEs, domains, URLs, email addresses, and hashes with an automatic type, note, and optional case link. Supports type/case/text filtering, inline note editing, duplicate detection, and JSON/CSV export. | A saved value is a local record, not a verdict. A case link is organizational context, not evidence of involvement. |
| **Investigation workspace** | Create, inspect, edit, and delete cases; see linked indicators; download per-case JSON or Markdown reports with scope, indicators, type summary, and limitations. | Reports aggregate analyst-entered data; they are not automated verification or a multi-user service. |
| **Analyst Lab** | Ten browser-local utilities for preparing and organizing data. | Outputs still need analyst review and corroboration. |
| **Workspace settings** | Matrix green, cyber blue, signal purple, or amber accents; compact layout and motion preference. | Preferences are stored in the current browser. |
| **Exports** | Identity results as JSON/CSV, copied candidate URLs, case reports as JSON/Markdown, timestamped quick reports, and the indicator watchlist as JSON/CSV. | Exported leads and indicators retain their unverified status. |

### Analyst Lab: 10 local-first utilities

<details>
<summary><strong>Open the utility list</strong></summary>

1. IOC extractor for likely IPs, domains, URLs, emails, and hashes in pasted text.
2. Defang/refang helper for safely sharing indicators.
3. Base64 text encode/decode with UTF-8 support.
4. URL-component encode/decode.
5. SHA-256 digest of text (not a file hash tool).
6. Unix timestamp converter for seconds or milliseconds.
7. IPv4 CIDR calculator for network, broadcast, and usable-host count.
8. Source-quality checklist.
9. Simple relationship mapper for recording leads.
10. Timestamped quick-report builder.

</details>

### What's new in v0.7.1

- **URL parsing:** an explicitly supplied port `0` is preserved instead of being replaced by the scheme default.
- **DNS TXT records:** split TXT strings are joined into a single value in Domain & DNS results.
- **SPF/DMARC parsing:** lookalike tags such as `v=spf10` or `v=dmarc10` are ignored, and out-of-range DMARC `pct` values return `null`.
- **Input validation:** email local parts with leading/trailing dots are rejected; punycode TLDs (`xn--…`) are accepted.
- **Indicator deduplication:** duplicate checks use Unicode-aware casefolding in both creation and case-move conflict checks.
- **Watchlist UI:** the selected case filter resets cleanly and the list refreshes after a case is renamed or deleted.
- **Analyst Lab:** the timestamp converter rejects empty or non-integer input instead of interpreting it as `0`.

### v0.7.0 highlights

- **Case workspace:** case detail endpoints return linked indicators and summary counts; cases can be edited and deleted. Deleting a case keeps linked indicators in the watchlist and detaches them portably across SQLite and PostgreSQL.
- **Case reports:** download JSON or Markdown reports per case. Reports combine scope notes, linked indicators, type summaries, generation time, and explicit limitations.
- **Domain RDAP enrichment:** bounded lookup of public domain registration metadata, including registrar entities, events, nameservers, statuses, and DNSSEC signing flag.
- **SPF/DMARC check:** passive DNS summarization of public SPF and DMARC TXT policies with parsed `all` qualifier and DMARC policy fields.
- **Extended indicator types:** classify CIDR ranges, ASN numbers, MAC addresses, and CVE IDs locally; use them in bulk triage, the watchlist, filters, and exports.
- **Watchlist improvements:** inline note editing, text search, case filter, delete confirmation, and safe case moves that prevent duplicates in the target case (`409 Conflict`).
- **UI hardening:** case cards show linked indicator counts and expandable linked-indicator lists; database wording is now backend-agnostic.

### Release history

| Tag | Highlights |
|---|---|
| [`v0.7.1`](https://github.com/raxwqx/OMNITRACE/releases/tag/v0.7.1) | URL port `0`, split TXT and SPF/DMARC parsing fixes, stricter email/punycode validation, Unicode-aware indicator deduplication, watchlist filter refresh and timestamp input fixes. |
| [`v0.7.0`](https://github.com/raxwqx/OMNITRACE/releases/tag/v0.7.0) | Case workspace, edit/delete and JSON/Markdown reports, domain RDAP, SPF/DMARC checks, CIDR/ASN/MAC/CVE indicators, watchlist search/filter/inline note editing. |
| [`v0.6.0`](https://github.com/raxwqx/OMNITRACE/releases/tag/v0.6.0) | Indicator Watchlist, case filtering and JSON/CSV export, identifier validation fixes, CI and security hardening. |

See [`CHANGELOG.md`](CHANGELOG.md) for the full list of changes.

## 🖥️ Screens and modules

The interface uses a dark, Matrix-inspired theme with acid-green accents. The startup sequence plays on each fresh page load and can be skipped.

| Screen | Purpose |
|---|---|
| **Overview** | High-level workspace snapshot and module entry points. |
| **Identity Intelligence** | Build candidate profile links across supported platforms and export the result list. |
| **OSINT Toolkit** | Inspect IPs, domains, DNS/RDAP, SPF/DMARC policies, email domains, URLs, hashes, and bulk indicators. |
| **Investigations** | Create, edit, delete, and inspect cases; view linked indicators; download JSON or Markdown case reports. |
| **Indicator Watchlist** | Save indicators with a type, note, and optional case; filter by type/case/text, edit notes, export, and remove entries. |
| **Analyst Lab** | Run ten small local-first data preparation utilities in the browser. |
| **Settings** | Switch language and adjust visual preferences. |

## 🏗️ Architecture at a glance

```mermaid
flowchart TD
    A[Browser UI<br/>HTML · CSS · JavaScript] --> B[FastAPI application]
    B --> C[Identity API]
    B --> D[Intelligence API]
    B --> E[Investigation API]
    B --> L[Indicator Watchlist API]
    C --> F[Provider registry<br/>candidate URLs]
    D --> G[IP/CIDR/ASN/MAC/CVE · DNS · RDAP<br/>SPF/DMARC · CT search · IOC triage]
    E --> H[SQLAlchemy persistence]
    L --> H
    H --> I[(SQLite local default)]
    H --> J[(PostgreSQL optional)]
    A --> K[Analyst Lab<br/>browser-local utilities]
```

### Technology stack

- **Backend:** Python 3.11+, FastAPI, Uvicorn
- **Data layer:** SQLAlchemy; SQLite for local development; PostgreSQL support for Docker deployments
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Testing:** pytest and FastAPI `TestClient`
- **Packaging:** shell launch/test scripts, Dockerfile, Docker Compose

## 🚀 Quick start

### Option A: launch script (recommended)

On Kali Linux or another Linux distribution with Python 3.11+, extract the release archive, open a terminal in the `OMNITRACE/` folder, and run:

```bash
chmod +x ./run.sh ./test.sh
./run.sh
```

Then open:

- **Web app:** <http://127.0.0.1:8000>
- **Interactive API docs:** <http://127.0.0.1:8000/docs>
- **Health endpoint:** <http://127.0.0.1:8000/api/health>

The launcher creates a project-local virtual environment, installs the app dependencies if needed, and starts the local server. Keep the terminal open while using OMNITRACE. Press `Ctrl+C` to stop it.

### Option B: manual installation

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip

cd OMNITRACE
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[test]'
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

If editable installation is blocked by a local packaging policy, install dependencies directly:

```bash
python -m pip install -r requirements.txt
python -m pip install pytest pytest-cov httpx
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

### First-run notes

- Keep the app bound to `127.0.0.1` unless you understand the exposure implications.
- The default local database is SQLite.
- DNS lookups and public record queries require network access.
- The app does not need external OSINT API keys for its current core workflows.
- Do not enter passwords, secrets, or private personal records into research forms.

## 🐳 Docker and PostgreSQL

Docker Compose runs OMNITRACE alongside PostgreSQL and waits for the database health check before starting the app.

```bash
# Set a unique local password for this development environment.
export POSTGRES_PASSWORD='replace-with-a-long-local-password'
docker compose up --build
```

Open <http://127.0.0.1:8000>. The default port binding is loopback-only by design; this is a local deployment configuration, **not** a hardened public production setup.

To stop the services:

```bash
docker compose down
```

To remove the local database volume as well, use `docker compose down -v` only if you intentionally want to delete its stored data.

For PostgreSQL outside Compose, configure `DATABASE_URL` with a SQLAlchemy URL such as:

```text
postgresql+psycopg://user:password@host:5432/omnitrace
```

Install the optional PostgreSQL dependencies with `python -m pip install -e '.[test,postgres]'`. Keep credentials in environment variables or a local `.env` file that is never committed.

## 🔌 API examples

Start OMNITRACE first. The examples below use the local API at `127.0.0.1:8000`.

### Health check

```bash
curl http://127.0.0.1:8000/api/health
```

### Identity candidate search

```bash
curl -X POST http://127.0.0.1:8000/api/identity/search \
  -H 'Content-Type: application/json' \
  -d '{"username":"example_user","platforms":["github","reddit","instagram"]}'
```

The result is a list of candidate URLs. It is not a check that those accounts exist.

### IP intelligence

```bash
curl -X POST http://127.0.0.1:8000/api/intel/ip \
  -H 'Content-Type: application/json' \
  -d '{"value":"8.8.8.8"}'
```

### Domain and DNS records

```bash
curl -X POST http://127.0.0.1:8000/api/intel/domain \
  -H 'Content-Type: application/json' \
  -d '{"value":"example.org"}'
```

### Domain registry (RDAP) and mail authentication

```bash
curl -X POST http://127.0.0.1:8000/api/intel/domain-rdap \
  -H 'Content-Type: application/json' \
  -d '{"value":"example.org"}'

curl -X POST http://127.0.0.1:8000/api/intel/mail-auth \
  -H 'Content-Type: application/json' \
  -d '{"value":"example.org"}'
```

Both endpoints are passive and bounded. Domain RDAP fetches public registry metadata; mail authentication summarizes self-published SPF and DMARC TXT records.

### Parse a URL locally

```bash
curl -X POST http://127.0.0.1:8000/api/intel/url \
  -H 'Content-Type: application/json' \
  -d '{"value":"https://example.org/path?q=1"}'
```

The URL parser inspects the supplied string. It does not request the destination URL.

### Batch indicator triage

```bash
curl -X POST http://127.0.0.1:8000/api/intel/batch \
  -H 'Content-Type: application/json' \
  -d '{"indicators":["8.8.8.8","10.0.0.0/8","AS15169","CVE-2021-44228","example.org","https://example.org","d41d8cd98f00b204e9800998ecf8427e"]}'
```

### Indicator watchlist

```bash
# Add an indicator (the type is classified automatically)
curl -X POST http://127.0.0.1:8000/api/indicators \
  -H 'Content-Type: application/json' \
  -d '{"value":"8.8.8.8","note":"Resolver IP","case_id":null}'

# List and filter by type
curl 'http://127.0.0.1:8000/api/indicators?indicator_type=ip'

# Indicators attached to one case
curl 'http://127.0.0.1:8000/api/indicators?case_id=1'

# Update a note or move/detach an indicator (case_id: null detaches)
curl -X PATCH http://127.0.0.1:8000/api/indicators/1 \
  -H 'Content-Type: application/json' \
  -d '{"note":"Reviewed context","case_id":1}'

# Remove an entry
curl -X DELETE http://127.0.0.1:8000/api/indicators/1
```

Saving an indicator is a local database write. No network request is made for the indicator value, and a `duplicate` flag in the response marks values already tracked for that case. Moving an indicator into a case that already contains the same value returns `409 Conflict`.

### Investigation workspace and reports

```bash
# Create and list cases
curl -X POST http://127.0.0.1:8000/api/cases \
  -H 'Content-Type: application/json' \
  -d '{"title":"Authorized OSINT exercise","notes":"Scope and authorization recorded."}'

curl http://127.0.0.1:8000/api/cases

# Case detail with linked indicators, update, report, and delete
curl http://127.0.0.1:8000/api/cases/1

curl -X PATCH http://127.0.0.1:8000/api/cases/1 \
  -H 'Content-Type: application/json' \
  -d '{"title":"Updated title","notes":"Updated scope notes"}'

curl 'http://127.0.0.1:8000/api/cases/1/report?format=markdown'
curl 'http://127.0.0.1:8000/api/cases/1/report?format=json'

curl -X DELETE http://127.0.0.1:8000/api/cases/1
```

Deleting a case keeps its linked indicators on the watchlist without a case attachment.

For the full interactive schema, visit <http://127.0.0.1:8000/docs>.

## 🧪 Testing

Run the bundled test script:

```bash
./test.sh
```

Or activate the virtual environment and run:

```bash
python -m pytest -q
```

The test suite uses a temporary SQLite database and mocks external RDAP/Certificate Transparency responses where appropriate. It does not require live OSINT provider access. JavaScript syntax checks are also run when Node.js is available. GitHub Actions runs the same checks on Python 3.11, 3.12, and 3.13 for every push and pull request.

## 📁 Project structure

```text
OMNITRACE/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── identity.py       # Identity candidate search API
│   │   │   ├── cases.py          # Case workspace, detail, reports, delete
│   │   │   ├── indicators.py     # Indicator watchlist create/list/update/delete
│   │   │   └── intel.py          # IP/DNS/RDAP/SPF-DMARC/email/URL/hash/bulk IOC
│   │   ├── core/                 # App configuration
│   │   ├── models/               # Request/response schemas and DB models
│   │   ├── services/             # Identity, case, and indicator services
│   │   ├── db.py                 # SQLAlchemy engine and sessions
│   │   └── main.py               # FastAPI app and static frontend
│   └── tests/                    # API and service tests
├── frontend/
│   ├── index.html                # App shell and views
│   ├── styles.css                # Dark Matrix-inspired theme
│   └── app.js                    # Navigation and browser-side tools
├── docs/assets/
│   └── omnitrace-preview.svg     # README interface illustration
├── .github/
│   ├── workflows/tests.yml       # CI matrix
│   └── dependabot.yml            # Dependency updates
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
├── run.sh                        # Local launcher
├── test.sh                       # Test runner
├── CHANGELOG.md
├── SECURITY.md
├── README.md                     # English (this file)
├── README.tr.md                  # Turkish
└── LICENSE
```

## 🛡️ Security and responsible use

OMNITRACE is a research starter, **not yet a hardened multi-user public service**. Before exposing any deployment to the internet, address at least the following:

- Add authentication, authorization, and per-user case isolation.
- Review CSRF protections, trusted-host handling, CORS, and HTTPS termination.
- Add rate limits, audit logs, backup/restore, data-retention controls, and secret management.
- Keep integrations allowlisted. Never turn user input into arbitrary server-side fetches; that can create SSRF risk.
- Follow source-provider terms, API rules, privacy requirements, and applicable law.
- Record provenance, retrieval time, scope, and confidence for future enrichment adapters.
- Do not treat username similarity, an IP address, or a single public record as proof of identity or intent.

### Data interpretation rules

- **Candidate ≠ confirmed account.** A generated profile URL may not exist.
- **Public ≠ accurate.** Public records can be stale, incomplete, or misleading.
- **Parsed ≠ safe.** A syntactically valid indicator has no automatic safety verdict.
- **Correlation ≠ identity.** Similar usernames or shared infrastructure are not proof that two entities are the same person.
- **Analyst tools ≠ source of truth.** Review and corroborate outputs before making decisions.
- **Watchlist ≠ threat verdict.** The watchlist only stores the values and notes you enter. Exported JSON/CSV files may contain investigation data; review them before sharing.

## 🗺️ Roadmap

Planned work, subject to design and testing:

- **v0.8:** database migrations, authentication, and user-scoped investigations.
- **v0.8+:** evidence graph, timeline, and richer HTML/JSON reports with provenance records.
- **Future adapters:** opt-in threat-intelligence integrations with explicit API keys, source provenance, and rate-limit handling.
- **v1.0:** deployment hardening, integration tests, and operational documentation.

Roadmap items are plans, not features promised in the current release.

## 🤝 Contributing

Issues, careful bug reports, documentation improvements, and scoped pull requests are welcome.

1. Open an issue describing the problem or proposed change.
2. Keep changes focused and document any new data collection or network behavior.
3. Add or update tests for behavior changes.
4. Run `./test.sh` before submitting a pull request.
5. Never include API keys, personal data, investigation records, or real-world sensitive indicators in test fixtures.

## 📜 License

Released under the [MIT License](LICENSE).

---

<div align="center">
  <strong>OMNITRACE</strong><br />
  <sub>Built for responsible public-source research · v0.7.1</sub><br />
  <sub>TR / EN · Local-first · Evidence-aware</sub>
</div>
