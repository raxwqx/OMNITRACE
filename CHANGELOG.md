# Changelog

Notable changes to OMNITRACE are documented here.

## 0.7.1 - Input validation, DNS and UI fixes

### Fixed

- URL classification now preserves explicit port `0` instead of replacing it with the scheme default.
- `/api/intel/domain` joins split DNS TXT strings instead of returning quoted fragments.
- SPF/DMARC detection ignores lookalike tags such as `v=spf10` or `v=dmarc10`, and out-of-range DMARC `pct` values are reported as `null`.
- Email validation rejects local parts with leading/trailing dots in both the analyzer and the indicator classifier.
- Domain validation accepts punycode TLDs (`xn--…`).
- Indicator duplicate detection uses Unicode-aware casefolding, so Unicode values differing only by case are deduplicated consistently.
- Watchlist case filter no longer gets stuck after its selected case is deleted; the list re-renders and refreshes when cases change.
- Analyst Lab timestamp converter rejects empty or non-integer input instead of treating it as `0`.
- UI wording aligned with "Investigation workspace" in both languages and static fallback text updated for the extended indicator types.

### Changed

- Bumped application, package, frontend asset, documentation, and preview
  versions to `0.7.1`.

## 0.7.0 - Case workspace, reports and passive enrichment

### Added

- **Case workspace:** `GET /api/cases/{id}` returns the case with linked
  indicators and type summary; `PATCH /api/cases/{id}` updates title/notes;
  `DELETE /api/cases/{id}` removes the case while keeping linked indicators in
  the watchlist and detaching them portably across SQLite and PostgreSQL.
- Case list responses include `indicator_count`.
- **Case reports:** `GET /api/cases/{id}/report` returns JSON or Markdown
  (`?format=markdown`) with case metadata, linked indicators, type summary,
  generation time, and explicit limitations. Browser download buttons included.
- **Domain RDAP enrichment:** `POST /api/intel/domain-rdap` retrieves bounded
  public registration metadata (entities, events, nameservers, statuses, DNSSEC
  signing flag).
- **Email authentication check:** `POST /api/intel/mail-auth` summarizes public
  SPF and DMARC TXT policies with parsed `all` qualifier and DMARC
  `p`/`sp`/`pct` fields.
- **Extended indicator classification:** locally classifies CIDR ranges, ASN
  numbers, MAC addresses, and CVE IDs; supported by bulk triage, watchlist
  filters, badges, and exports.
- **Indicator updates:** `PATCH /api/indicators/{id}` edits notes, moves an
  indicator between cases, or detaches it (`case_id: null`). Conflicting moves
  return `409 Conflict`.
- Watchlist UI: text search, case filter, inline note editing, and delete
  confirmation.
- Case cards now show linked indicator counts with expandable linked-indicator
  lists and edit/delete/report actions.
- Added 10 backend tests covering the new APIs and classifier types.

### Changed

- Bumped application, package, frontend asset, documentation, and preview
  versions to `0.7.0`.
- Database wording in the UI is now backend-agnostic (SQLite or PostgreSQL).
- OSINT output links now also surface `source_url` and `cve_url` values.

## 0.6.0 - Indicator Watchlist and hardening

### Added

- **Indicator Watchlist** (`Gösterge İzleme Listesi`): save IPs, domains,
  URLs, email addresses and hashes with automatic type classification, an
  optional note, and an optional case link.
- Case-linked filtering and per-type summaries for saved indicators.
- Duplicate detection per case, plus JSON and CSV export from the browser.
- `/api/indicators` endpoints: create, list/filter and delete. Saving is local
  and passive; no network request is made for an indicator.
- `SECURITY.md`, Dependabot configuration, and a GitHub Actions CI matrix
  (Python 3.11, 3.12, 3.13) with pip caching, lint, compile and JS checks.
- Full Turkish README (`README.tr.md`) alongside the English `README.md`.

### Fixed

- `/api/cases` no longer runs the same list query twice per request.
- Usernames made only of dots, underscores or hyphens are rejected.
- Case notes and indicator values are trimmed consistently.
- Unused imports and an unused variable were removed from the API modules.
- The outbound provider User-Agent now reports the real application version
  instead of a stale `0.4.1` string.
- The MIT license text is complete, so GitHub detects the license correctly.

## 0.5.1 - Matrix intro reliability and Analyst Lab

- Matrix startup intro now plays on every fresh page load and remains skippable.
- Removed stale localStorage and reduced-motion checks that could silently hide the intro.
- Saved “disable extra animations” preference no longer auto-skips the intro.
- Updated asset cache-busting and version labels to 0.5.1.
- Added a dedicated Analyst Lab with ten browser-local utilities: IOC extraction, defang/refang, Base64, URL component codec, SHA-256 text digest, Unix timestamp conversion, IPv4 CIDR calculation, source assessment checklist, relationship mapper, and quick report builder.
- Added user preferences for accent color, compact layout, and reduced motion. Preferences persist in the current browser.
- Expanded bilingual navigation and cache-busted frontend assets.
- Existing identity, IP/RDAP, DNS, passive Certificate Transparency subdomain discovery, email-domain, URL, hash, bulk IOC, and investigation-case workflows remain available.
- Added a detailed README with an illustrative interface preview, module guide, setup steps, API examples, architecture diagram, and responsible-use notes.
- Analyst utilities are assistive: outputs are not automatically verified facts.

## 0.4.1 - Reliability and packaging

- Fixed the Matrix startup intro replay behavior after upgrading from earlier builds.
- Added cache-busting asset versions so browsers pick up the current intro and theme.
- Corrected visible version labels and API health version.
- Added a single top-level `OMNITRACE/` folder to the release archive to avoid scattering files when extracting.
- Added `run.sh` and `test.sh` for repeatable local startup and verification.
- Isolated test data in a temporary SQLite database and expanded API validation/provider-mocking tests.
- Reject empty platform selections in the identity API instead of silently searching every platform.

## 0.4.0 - Matrix theme and passive intelligence

- Added passive public-IP RDAP enrichment and Certificate Transparency subdomain discovery.
- Added the Matrix-inspired black and acid-green theme with a startup terminal sequence.
