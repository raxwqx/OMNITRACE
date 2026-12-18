"""Safe, bounded OSINT utilities: validate and enrich public indicators only."""
from __future__ import annotations

import ipaddress
import re
import json
from urllib.parse import urlparse, urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import dns.exception
import dns.resolver
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from backend.app.core.config import APP_VERSION

router = APIRouter(prefix="/api/intel", tags=["OSINT Intelligence"])

class IndicatorRequest(BaseModel):
    value: str = Field(min_length=1, max_length=2048)

    @field_validator("value")
    @classmethod
    def strip_value(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Indicator cannot be blank.")
        return value

class BatchRequest(BaseModel):
    indicators: list[str] = Field(min_length=1, max_length=100)

    @field_validator("indicators")
    @classmethod
    def clean_indicators(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip() for v in values if v.strip()]
        if not cleaned:
            raise ValueError("Provide at least one indicator.")
        if any(len(v) > 2048 for v in cleaned):
            raise ValueError("Each indicator must be 2048 characters or fewer.")
        return cleaned

DOMAIN_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+"
    r"(?:[a-zA-Z]{2,63}|xn--[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,57}[a-zA-Z0-9])?)$"
)
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9.-]{1,253}$")
ASN_RE = re.compile(r"^AS(\d{1,10})$", re.IGNORECASE)
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.IGNORECASE)
MAC_RE = re.compile(r"^(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")
HASH_LENGTHS = {32: "MD5", 40: "SHA-1", 56: "SHA-224", 64: "SHA-256", 96: "SHA-384", 128: "SHA-512"}


def validate_domain(value: str) -> str:
    domain = value.strip().rstrip(".").lower()
    if not DOMAIN_RE.fullmatch(domain) or ".." in domain:
        raise ValueError("Enter a valid domain name, e.g. example.org.")
    return domain


def _valid_email_local(local: str) -> bool:
    return bool(local) and not local.startswith(".") and not local.endswith(".") and ".." not in local


def classify_indicator(value: str) -> dict:
    raw = value.strip()
    try:
        address = ipaddress.ip_address(raw)
        return {"indicator": raw, "type": "ip", "normalized": str(address), "version": address.version,
                "is_global": address.is_global, "is_private": address.is_private,
                "is_loopback": address.is_loopback, "is_reserved": address.is_reserved,
                "is_multicast": address.is_multicast,
                "rdap_url": f"https://rdap.org/ip/{address}"}
    except ValueError:
        pass
    if "/" in raw and "://" not in raw:
        try:
            network = ipaddress.ip_network(raw, strict=False)
            return {"indicator": raw, "type": "cidr", "normalized": str(network),
                    "version": network.version, "prefixlen": network.prefixlen,
                    "num_addresses": network.num_addresses,
                    "is_private": network.is_private, "is_global": network.is_global,
                    "note": "CIDR is parsed locally; no hosts are scanned or contacted."}
        except ValueError:
            pass
    asn_match = ASN_RE.fullmatch(raw)
    if asn_match:
        number = int(asn_match.group(1))
        if 1 <= number <= 4294967295:
            return {"indicator": raw, "type": "asn", "normalized": f"AS{number}",
                    "number": number, "rdap_url": f"https://rdap.org/autnum/{number}",
                    "note": "Autonomous system number syntax only; registry data is not fetched automatically."}
    if CVE_RE.fullmatch(raw):
        cve = raw.upper()
        return {"indicator": raw, "type": "cve", "normalized": cve, "cve_id": cve,
                "cve_url": f"https://www.cve.org/CVERecord?id={cve}",
                "note": "CVE ID syntax only; severity and exploitation status are not checked."}
    if MAC_RE.fullmatch(raw):
        normalized = raw.replace("-", ":").lower()
        first_octet = int(normalized[:2], 16)
        return {"indicator": raw, "type": "mac", "normalized": normalized,
                "is_multicast": bool(first_octet & 1),
                "is_locally_administered": bool(first_octet & 2),
                "note": "Syntax and local bit flags only; vendor ownership is not resolved."}
    if re.fullmatch(r"(?i)[0-9a-f]+", raw) and len(raw) in HASH_LENGTHS:
        return {"indicator": raw, "type": "hash", "algorithm_candidates": [HASH_LENGTHS[len(raw)]],
                "note": "Length-based classification only; hashes are not reputation-checked."}
    if EMAIL_RE.fullmatch(raw) and ".." not in raw:
        local, domain = raw.rsplit("@", 1)
        if _valid_email_local(local) and DOMAIN_RE.fullmatch(domain) and not domain.startswith("-"):
            return {"indicator": raw, "type": "email", "normalized_domain": domain.lower(),
                    "note": "Syntax only; mailbox existence and ownership are not verified."}
    if "://" in raw:
        parsed = urlparse(raw)
        if parsed.scheme.lower() in {"http", "https"} and parsed.hostname:
            try:
                host = validate_domain(parsed.hostname) if not _is_ip(parsed.hostname) else str(ipaddress.ip_address(parsed.hostname))
            except ValueError:
                return {"indicator": raw, "type": "unknown", "error": "Invalid URL host."}
            try:
                parsed_port = parsed.port
            except ValueError:
                return {"indicator": raw, "type": "unknown", "error": "URL port is invalid."}
            port = parsed_port if parsed_port is not None else (443 if parsed.scheme.lower() == "https" else 80)
            return {"indicator": raw, "type": "url", "scheme": parsed.scheme.lower(), "host": host,
                    "port": port,
                    "path_present": bool(parsed.path and parsed.path != "/"),
                    "query_present": bool(parsed.query), "fragment_present": bool(parsed.fragment),
                    "note": "Parsed locally only; the URL was not requested or opened."}
        return {"indicator": raw, "type": "unknown", "error": "Only absolute HTTP/HTTPS URLs are supported."}
    try:
        domain = validate_domain(raw)
        return {"indicator": raw, "type": "domain", "normalized": domain,
                "rdap_url": f"https://rdap.org/domain/{domain}",
                "certificate_search_url": f"https://crt.sh/?q=%25.{domain}"}
    except ValueError:
        return {"indicator": raw, "type": "unknown", "error": "Not recognized as an IP, CIDR, ASN, MAC, CVE, domain, email, HTTP(S) URL, or common hash."}


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False




def _fetch_public_json(url: str, *, timeout: float = 5.0, max_bytes: int = 2_000_000):
    """Fetch JSON only from fixed, public OSINT providers with a strict size/time bound."""
    request = Request(url, headers={"User-Agent": f"OMNITRACE-OSINT/{APP_VERSION} (passive research)", "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"Provider returned HTTP {response.status}")
        raw = response.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise RuntimeError("Provider response exceeded the size limit")
        return json.loads(raw.decode("utf-8"))


@router.post("/ip-rdap")
def inspect_ip_rdap(payload: IndicatorRequest):
    """Retrieve registration-network metadata for a public IP via the RDAP aggregator."""
    try:
        address = ipaddress.ip_address(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Enter a valid IPv4 or IPv6 address.") from exc
    if not address.is_global:
        raise HTTPException(status_code=422, detail="RDAP enrichment is limited to globally routable IP addresses.")
    try:
        data = _fetch_public_json(f"https://rdap.org/ip/{address}")
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=f"RDAP provider unavailable: {type(exc).__name__}") from exc
    events = data.get("events", []) if isinstance(data, dict) else []
    entities = data.get("entities", []) if isinstance(data, dict) else []
    return {
        "ip": str(address), "version": address.version,
        "network_name": data.get("name"), "handle": data.get("handle"),
        "start_address": data.get("startAddress"), "end_address": data.get("endAddress"),
        "country": data.get("country"), "type": data.get("type"),
        "entities": [{"handle": e.get("handle"), "roles": e.get("roles", [])} for e in entities if isinstance(e, dict)],
        "events": [{"action": e.get("eventAction"), "date": e.get("eventDate")} for e in events if isinstance(e, dict)],
        "rdap_url": f"https://rdap.org/ip/{address}",
        "note": "Registry metadata describes address allocation, not the physical location of a person or device. ASN details may not be present in every RDAP response."
    }


def _entity_display_name(entity: dict) -> str | None:
    vcard = entity.get("vcardArray")
    if isinstance(vcard, list) and len(vcard) >= 2 and isinstance(vcard[1], list):
        for prop in vcard[1]:
            if isinstance(prop, list) and len(prop) >= 4 and prop[0] == "fn" and isinstance(prop[3], str):
                return prop[3]
    return None


@router.post("/domain-rdap")
def inspect_domain_rdap(payload: IndicatorRequest):
    """Retrieve public domain registration metadata via the RDAP aggregator."""
    try:
        domain = validate_domain(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        data = _fetch_public_json(f"https://rdap.org/domain/{domain}")
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=f"RDAP provider unavailable: {type(exc).__name__}") from exc
    if not isinstance(data, dict):
        data = {}
    statuses = data.get("status") if isinstance(data.get("status"), list) else []
    entities = data.get("entities") if isinstance(data.get("entities"), list) else []
    events = data.get("events") if isinstance(data.get("events"), list) else []
    nameservers = data.get("nameservers") if isinstance(data.get("nameservers"), list) else []
    secure_dns = data.get("secureDNS") if isinstance(data.get("secureDNS"), dict) else {}
    return {
        "domain": domain,
        "ldh_name": data.get("ldhName") or data.get("unicodeName") or domain,
        "handle": data.get("handle"),
        "status": [item for item in statuses if isinstance(item, str)],
        "entities": [
            {
                "handle": item.get("handle"),
                "roles": [role for role in item.get("roles", []) if isinstance(role, str)] if isinstance(item.get("roles"), list) else [],
                "name": _entity_display_name(item),
            }
            for item in entities if isinstance(item, dict)
        ],
        "events": [
            {"action": item.get("eventAction"), "date": item.get("eventDate")}
            for item in events if isinstance(item, dict)
        ],
        "nameservers": [
            item.get("ldhName") for item in nameservers
            if isinstance(item, dict) and isinstance(item.get("ldhName"), str)
        ],
        "dnssec_signed": bool(secure_dns.get("delegationSigned")) if secure_dns else None,
        "rdap_url": f"https://rdap.org/domain/{domain}",
        "note": "Registry metadata describes domain registration records and may be redacted. It does not establish who operates the site or whether it is malicious."
    }


@router.post("/subdomains")
def discover_subdomains(payload: IndicatorRequest):
    """Discover names from certificate-transparency records; never probes discovered hosts."""
    try:
        domain = validate_domain(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    query = urlencode({"q": f"%.{domain}", "output": "json"})
    try:
        data = _fetch_public_json(f"https://crt.sh/?{query}", timeout=7.0, max_bytes=2_000_000)
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=502, detail=f"Certificate transparency source unavailable: {type(exc).__name__}") from exc
    names: set[str] = set()
    if isinstance(data, list):
        for row in data:
            if not isinstance(row, dict):
                continue
            for raw_name in str(row.get("name_value", "")).splitlines():
                name = raw_name.strip().lower().lstrip("*.").rstrip(".")
                if name == domain or name.endswith("." + domain):
                    names.add(name)
    results = sorted(names)[:5000]
    return {
        "domain": domain, "source": "crt.sh / Certificate Transparency",
        "count": len(results), "subdomains": results,
        "source_url": f"https://crt.sh/?q=%25.{domain}",
        "note": "Names are derived from public certificate records. They may be stale, duplicated across certificates, or no longer resolve. OMNITRACE does not scan or contact discovered hosts."
    }


@router.post("/ip")
def inspect_ip(payload: IndicatorRequest):
    try:
        address = ipaddress.ip_address(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Enter a valid IPv4 or IPv6 address.") from exc
    result = classify_indicator(str(address))
    result["rdap_note"] = "Open the public RDAP record to review registry data; no location is inferred from the address."
    return result


def _txt_value(answer) -> str:
    strings = getattr(answer, "strings", None)
    if strings:
        return "".join(
            part.decode("utf-8", errors="replace") if isinstance(part, bytes) else str(part)
            for part in strings
        )
    return str(answer).strip('"')


@router.post("/domain")
def inspect_domain(payload: IndicatorRequest):
    try:
        domain = validate_domain(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    records: dict[str, list[str]] = {kind: [] for kind in ("A", "AAAA", "MX", "NS", "TXT")}
    errors: dict[str, str] = {}
    for kind in records:
        try:
            answers = dns.resolver.resolve(domain, kind, lifetime=2.0, raise_on_no_answer=False)
            if not answers.rrset:
                records[kind] = []
            elif kind == "TXT":
                records[kind] = [_txt_value(answer) for answer in answers]
            else:
                records[kind] = [str(answer).strip('"') for answer in answers]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            records[kind] = []
        except (dns.resolver.NoNameservers, dns.resolver.LifetimeTimeout, dns.exception.DNSException) as exc:
            errors[kind] = type(exc).__name__
    return {"domain": domain, "records": records, "lookup_errors": errors,
            "rdap_url": f"https://rdap.org/domain/{domain}",
            "certificate_search_url": f"https://crt.sh/?q=%25.{domain}",
            "note": "DNS answers are time-sensitive and do not prove ownership or maliciousness."}


@router.post("/email")
def inspect_email(payload: IndicatorRequest):
    value = payload.value
    if not EMAIL_RE.fullmatch(value) or ".." in value:
        raise HTTPException(status_code=422, detail="Enter an email address in a valid format.")
    local, domain_raw = value.rsplit("@", 1)
    if not _valid_email_local(local):
        raise HTTPException(status_code=422, detail="Enter an email address in a valid format.")
    try:
        domain = validate_domain(domain_raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="The email domain is invalid.") from exc
    mx: list[str] = []
    status = "unknown"
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=2.0, raise_on_no_answer=False)
        mx = sorted(str(answer.exchange).rstrip(".") for answer in answers) if answers.rrset else []
        status = "records_found" if mx else "no_mx_record_found"
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        status = "no_mx_record_found"
    except dns.exception.DNSException:
        status = "lookup_error"
        mx = []
    return {"address": value, "local_part_present": bool(local), "domain": domain,
            "mx_status": status, "mx_records": mx,
            "note": "This checks syntax and public mail-routing records only. It does not verify a mailbox, owner, or account."}


def _starts_with_tag(record: str, tag: str, extra_delimiters: str = "") -> bool:
    lowered = record.lower()
    if not lowered.startswith(tag):
        return False
    if len(lowered) == len(tag):
        return True
    next_char = lowered[len(tag)]
    return next_char.isspace() or next_char in extra_delimiters


@router.post("/mail-auth")
def inspect_mail_auth(payload: IndicatorRequest):
    """Summarize public SPF and DMARC TXT policies without sending mail."""
    try:
        domain = validate_domain(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    lookup_errors: dict[str, str] = {}

    def query_txt(name: str, key: str) -> list[str]:
        try:
            answers = dns.resolver.resolve(name, "TXT", lifetime=2.0, raise_on_no_answer=False)
            return [_txt_value(answer) for answer in answers] if answers.rrset else []
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return []
        except (dns.resolver.NoNameservers, dns.resolver.LifetimeTimeout, dns.exception.DNSException) as exc:
            lookup_errors[key] = type(exc).__name__
            return []

    txt_records = query_txt(domain, "spf")
    spf_records = [record.strip() for record in txt_records if _starts_with_tag(record.strip(), "v=spf1")]
    dmarc_txt = query_txt(f"_dmarc.{domain}", "dmarc")
    dmarc_records = [
        record.strip() for record in dmarc_txt
        if _starts_with_tag(record.strip(), "v=dmarc1", ";")
    ]

    spf: dict = {"present": bool(spf_records), "records": spf_records, "all_qualifier": None}
    if spf_records:
        match = re.search(r"(?:^|\s)([+\-~?]?all)(?=\s|$)", spf_records[0], re.IGNORECASE)
        if match:
            mechanism = match.group(1).lower()
            spf["all_qualifier"] = {
                "-all": "fail", "~all": "softfail", "?all": "neutral",
                "+all": "pass", "all": "pass",
            }.get(mechanism, mechanism)

    dmarc: dict = {
        "present": bool(dmarc_records),
        "record": dmarc_records[0] if dmarc_records else None,
        "policy": None, "subdomain_policy": None, "pct": None,
    }
    if dmarc_records:
        record = dmarc_records[0]
        for key, pattern in (
            ("policy", r"\bp=([a-z]+)"),
            ("subdomain_policy", r"\bsp=([a-z]+)"),
            ("pct", r"\bpct=(\d{1,3})"),
        ):
            match = re.search(pattern, record, re.IGNORECASE)
            if match:
                if key == "pct":
                    pct = int(match.group(1))
                    dmarc[key] = pct if 0 <= pct <= 100 else None
                else:
                    dmarc[key] = match.group(1).lower()
    return {
        "domain": domain, "spf": spf, "dmarc": dmarc, "lookup_errors": lookup_errors,
        "note": "SPF and DMARC are self-published DNS TXT policies. Their presence or absence does not by itself prove sender legitimacy, domain ownership, or security."
    }


@router.post("/url")
def inspect_url(payload: IndicatorRequest):
    result = classify_indicator(payload.value)
    if result.get("type") != "url":
        raise HTTPException(status_code=422, detail="Enter a valid absolute HTTP or HTTPS URL.")
    parsed = urlparse(payload.value)
    result["username_in_url"] = parsed.username is not None
    result["contains_query_parameters"] = bool(parsed.query)
    result["security_notes"] = []
    if parsed.scheme.lower() == "http":
        result["security_notes"].append("HTTP is unencrypted; prefer HTTPS where available.")
    if parsed.username is not None or parsed.password is not None:
        result["security_notes"].append("URL contains user-info credentials; treat it as sensitive and do not share it casually.")
    result["note"] = "Analysis is local only. OMNITRACE did not fetch, follow redirects, or open this URL."
    return result


@router.post("/hash")
def inspect_hash(payload: IndicatorRequest):
    value = payload.value.lower()
    if not re.fullmatch(r"[0-9a-f]+", value) or len(value) not in HASH_LENGTHS:
        raise HTTPException(status_code=422, detail="Enter a hexadecimal digest with a common hash length (32, 40, 56, 64, 96, or 128).")
    algorithm = HASH_LENGTHS[len(value)]
    return {"hash": value, "algorithm_candidate": algorithm, "hex_length": len(value),
            "format_valid": True, "lookup_links": [
                {"name": "VirusTotal", "url": f"https://www.virustotal.com/gui/search/{value}"},
                {"name": "MalwareBazaar", "url": f"https://bazaar.abuse.ch/browse.php?search={value}"}],
            "note": "Algorithm is inferred from digest length and can be ambiguous; reputation is not queried automatically."}


@router.post("/batch")
def batch_triage(payload: BatchRequest):
    unique: list[str] = []
    seen: set[str] = set()
    for item in payload.indicators:
        key = item.strip()
        if key.casefold() not in seen:
            seen.add(key.casefold())
            unique.append(key)
    results = [classify_indicator(item) for item in unique]
    counts: dict[str, int] = {}
    for item in results:
        counts[item["type"]] = counts.get(item["type"], 0) + 1
    return {"count": len(results), "counts_by_type": counts, "results": results,
            "note": "Batch triage is local and passive; it does not contact target hosts or verify account ownership."}
