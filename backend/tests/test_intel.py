from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.api.intel import classify_indicator

client = TestClient(app)

def test_ip_intelligence_classifies_public_ip():
    response = client.post('/api/intel/ip', json={'value': '8.8.8.8'})
    assert response.status_code == 200
    data = response.json()
    assert data['type'] == 'ip'
    assert data['version'] == 4
    assert data['is_global'] is True
    assert data['rdap_url'] == 'https://rdap.org/ip/8.8.8.8'

def test_ip_intelligence_rejects_invalid_address():
    response = client.post('/api/intel/ip', json={'value': '999.999.1.1'})
    assert response.status_code == 422

def test_url_inspector_never_fetches_url_and_reports_http():
    response = client.post('/api/intel/url', json={'value': 'http://example.org/path?q=1'})
    assert response.status_code == 200
    data = response.json()
    assert data['host'] == 'example.org'
    assert data['scheme'] == 'http'
    assert data['query_present'] is True
    assert any('unencrypted' in note for note in data['security_notes'])
    assert 'did not fetch' in data['note']

def test_url_inspector_rejects_non_http_scheme():
    response = client.post('/api/intel/url', json={'value': 'file:///etc/passwd'})
    assert response.status_code == 422

def test_hash_identifier_recognizes_sha256_length():
    digest = 'a' * 64
    response = client.post('/api/intel/hash', json={'value': digest})
    assert response.status_code == 200
    assert response.json()['algorithm_candidate'] == 'SHA-256'
    assert response.json()['format_valid'] is True

def test_bulk_triage_deduplicates_and_classifies():
    response = client.post('/api/intel/batch', json={'indicators': [
        '8.8.8.8', 'EXAMPLE.ORG', 'https://example.org', '8.8.8.8', 'a' * 64
    ]})
    assert response.status_code == 200
    data = response.json()
    assert data['count'] == 4
    assert data['counts_by_type']['ip'] == 1
    assert data['counts_by_type']['domain'] == 1
    assert data['counts_by_type']['url'] == 1
    assert data['counts_by_type']['hash'] == 1

def test_domain_endpoint_rejects_invalid_domain_before_dns():
    response = client.post('/api/intel/domain', json={'value': 'not a domain'})
    assert response.status_code == 422

def test_email_check_does_not_claim_mailbox_verification(monkeypatch):
    import dns.resolver
    monkeypatch.setattr(dns.resolver, "resolve", lambda *args, **kwargs: (_ for _ in ()).throw(dns.resolver.NoAnswer))
    response = client.post('/api/intel/email', json={'value': 'analyst@example.org'})
    assert response.status_code == 200
    assert 'does not verify a mailbox' in response.json()['note']

def test_local_classifier_flags_private_ip():
    data = classify_indicator('192.168.1.10')
    assert data['type'] == 'ip'
    assert data['is_private'] is True



def test_subdomain_discovery_rejects_invalid_domain_without_provider_request():
    response = client.post('/api/intel/subdomains', json={'value': 'not a domain'})
    assert response.status_code == 422

def test_ip_rdap_rejects_private_ip_without_provider_request():
    response = client.post('/api/intel/ip-rdap', json={'value': '192.168.1.10'})
    assert response.status_code == 422


def test_ipv6_loopback_is_classified_without_network_access():
    response = client.post("/api/intel/ip", json={"value": "::1"})
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == 6
    assert data["is_loopback"] is True
    assert data["is_global"] is False


def test_batch_rejects_more_than_one_hundred_items():
    response = client.post("/api/intel/batch", json={"indicators": ["example.org"] * 101})
    assert response.status_code == 422


def test_batch_rejects_all_blank_items():
    response = client.post("/api/intel/batch", json={"indicators": ["", "   "]})
    assert response.status_code == 422


def test_hash_endpoint_rejects_non_hex_digest():
    response = client.post("/api/intel/hash", json={"value": "g" * 64})
    assert response.status_code == 422


def test_url_inspector_rejects_invalid_port():
    response = client.post("/api/intel/url", json={"value": "https://example.org:99999/"})
    assert response.status_code == 422


def test_email_rejects_malformed_address():
    response = client.post("/api/intel/email", json={"value": "not-an-email"})
    assert response.status_code == 422


def test_domain_normalizes_case_and_trailing_dot(monkeypatch):
    import dns.resolver
    monkeypatch.setattr(dns.resolver, "resolve", lambda *args, **kwargs: (_ for _ in ()).throw(dns.resolver.NoAnswer))
    response = client.post("/api/intel/domain", json={"value": "EXAMPLE.ORG."})
    assert response.status_code == 200
    assert response.json()["domain"] == "example.org"


def test_ip_rdap_provider_result_is_safely_serialized(monkeypatch):
    from backend.app.api import intel
    monkeypatch.setattr(intel, "_fetch_public_json", lambda url, **kwargs: {
        "name": "TEST-NET", "handle": "TEST-1", "startAddress": "8.8.8.0",
        "endAddress": "8.8.8.255", "country": "US", "type": "DIRECT ALLOCATION",
        "entities": [{"handle": "EXAMPLE", "roles": ["registrant"]}],
        "events": [{"eventAction": "registration", "eventDate": "2020-01-01T00:00:00Z"}],
    })
    response = client.post("/api/intel/ip-rdap", json={"value": "8.8.8.8"})
    assert response.status_code == 200
    data = response.json()
    assert data["network_name"] == "TEST-NET"
    assert data["entities"][0]["handle"] == "EXAMPLE"
    assert data["events"][0]["action"] == "registration"


def test_subdomain_discovery_filters_outside_names_and_deduplicates(monkeypatch):
    from backend.app.api import intel
    monkeypatch.setattr(intel, "_fetch_public_json", lambda url, **kwargs: [
        {"name_value": "www.example.org\n*.example.org"},
        {"name_value": "api.example.org."},
        {"name_value": "example.org.evil.test\nother.test"},
    ])
    response = client.post("/api/intel/subdomains", json={"value": "EXAMPLE.ORG."})
    assert response.status_code == 200
    data = response.json()
    assert data["subdomains"] == ["api.example.org", "example.org", "www.example.org"]
    assert data["count"] == 3


def test_provider_failure_returns_gateway_error(monkeypatch):
    from urllib.error import URLError
    from backend.app.api import intel
    def fail(*args, **kwargs):
        raise URLError("offline")
    monkeypatch.setattr(intel, "_fetch_public_json", fail)
    response = client.post("/api/intel/ip-rdap", json={"value": "8.8.8.8"})
    assert response.status_code == 502
    assert "provider unavailable" in response.json()["detail"].lower()


def test_extended_indicator_types_are_classified_locally():
    cidr = classify_indicator("10.20.30.0/24")
    assert cidr["type"] == "cidr"
    assert cidr["normalized"] == "10.20.30.0/24"
    assert cidr["prefixlen"] == 24
    assert cidr["num_addresses"] == 256
    assert cidr["is_private"] is True

    asn = classify_indicator("as15169")
    assert asn["type"] == "asn"
    assert asn["normalized"] == "AS15169"
    assert asn["number"] == 15169
    assert asn["rdap_url"] == "https://rdap.org/autnum/15169"

    cve = classify_indicator("cve-2021-44228")
    assert cve["type"] == "cve"
    assert cve["normalized"] == "CVE-2021-44228"
    assert cve["cve_url"].endswith("CVE-2021-44228")

    mac = classify_indicator("02-00-5E-10-00-01")
    assert mac["type"] == "mac"
    assert mac["normalized"] == "02:00:5e:10:00:01"
    assert mac["is_locally_administered"] is True
    assert mac["is_multicast"] is False

    assert classify_indicator("AS0")["type"] == "unknown"


def test_domain_rdap_serializes_registry_metadata(monkeypatch):
    from backend.app.api import intel
    monkeypatch.setattr(intel, "_fetch_public_json", lambda url, **kwargs: {
        "ldhName": "example.org",
        "handle": "D123",
        "status": ["client transfer prohibited"],
        "secureDNS": {"delegationSigned": True},
        "entities": [{
            "handle": "REG-1",
            "roles": ["registrar"],
            "vcardArray": ["vcard", [
                ["version", {}, "text", "4.0"],
                ["fn", {}, "text", "Example Registrar"],
            ]],
        }],
        "events": [{"eventAction": "registration", "eventDate": "1995-08-14T04:00:00Z"}],
        "nameservers": [{"ldhName": "NS1.EXAMPLE.ORG"}, {"bad": 1}],
    })
    response = client.post("/api/intel/domain-rdap", json={"value": "EXAMPLE.ORG."})
    assert response.status_code == 200
    data = response.json()
    assert data["domain"] == "example.org"
    assert data["ldh_name"] == "example.org"
    assert data["status"] == ["client transfer prohibited"]
    assert data["entities"] == [{
        "handle": "REG-1", "roles": ["registrar"], "name": "Example Registrar"
    }]
    assert data["nameservers"] == ["NS1.EXAMPLE.ORG"]
    assert data["events"][0]["action"] == "registration"
    assert data["dnssec_signed"] is True
    assert "not establish" in data["note"]


def test_domain_rdap_rejects_invalid_domain_and_provider_failure(monkeypatch):
    assert client.post("/api/intel/domain-rdap", json={"value": "bad domain"}).status_code == 422
    from urllib.error import URLError
    from backend.app.api import intel

    def fail(*args, **kwargs):
        raise URLError("offline")

    monkeypatch.setattr(intel, "_fetch_public_json", fail)
    response = client.post("/api/intel/domain-rdap", json={"value": "example.org"})
    assert response.status_code == 502


def test_mail_auth_parses_spf_and_dmarc_policies(monkeypatch):
    import dns.resolver

    class FakeTXT:
        def __init__(self, *parts):
            self.strings = [part.encode() for part in parts]

    class Answers(list):
        rrset = True

    def fake_resolve(name, rdtype, **kwargs):
        if name == "example.org":
            return Answers([
                FakeTXT("v=spf1 include:_spf.example.org ", "-all"),
                FakeTXT("unrelated-record"),
            ])
        if name == "_dmarc.example.org":
            return Answers([
                FakeTXT("v=DMARC1; p=quarantine; sp=reject; pct=50; rua=mailto:d@example.org")
            ])
        raise dns.resolver.NoAnswer

    monkeypatch.setattr(dns.resolver, "resolve", fake_resolve)
    response = client.post("/api/intel/mail-auth", json={"value": "example.org"})
    assert response.status_code == 200
    data = response.json()
    assert data["spf"]["present"] is True
    assert data["spf"]["all_qualifier"] == "fail"
    assert data["spf"]["records"] == ["v=spf1 include:_spf.example.org -all"]
    assert data["dmarc"]["present"] is True
    assert data["dmarc"]["policy"] == "quarantine"
    assert data["dmarc"]["subdomain_policy"] == "reject"
    assert data["dmarc"]["pct"] == 50
    assert data["lookup_errors"] == {}


def test_mail_auth_handles_missing_records_and_lookup_errors(monkeypatch):
    import dns.resolver

    def no_answer(*args, **kwargs):
        raise dns.resolver.NoAnswer

    monkeypatch.setattr(dns.resolver, "resolve", no_answer)
    data = client.post("/api/intel/mail-auth", json={"value": "no-mail.example"}).json()
    assert data["spf"]["present"] is False
    assert data["dmarc"]["present"] is False
    assert data["spf"]["all_qualifier"] is None
    assert client.post("/api/intel/mail-auth", json={"value": "bad domain"}).status_code == 422

    def timeout(*args, **kwargs):
        raise dns.resolver.LifetimeTimeout

    monkeypatch.setattr(dns.resolver, "resolve", timeout)
    error_data = client.post("/api/intel/mail-auth", json={"value": "slow.example"}).json()
    assert error_data["lookup_errors"] == {
        "spf": "LifetimeTimeout", "dmarc": "LifetimeTimeout"
    }


def test_url_port_zero_is_preserved_and_invalid_email_local_parts_rejected():
    response = client.post("/api/intel/url", json={"value": "https://example.org:0/"})
    assert response.status_code == 200
    assert response.json()["port"] == 0
    for value in (".user@example.org", "user.@example.org"):
        assert client.post("/api/intel/email", json={"value": value}).status_code == 422
        assert classify_indicator(value)["type"] == "unknown"


def test_domain_txt_records_join_split_strings(monkeypatch):
    import dns.resolver

    class FakeTXT:
        strings = [b"v=spf1 ", b"include:_spf.example.org ", b"-all"]

    class Answers(list):
        rrset = True

    def fake_resolve(name, rdtype, **kwargs):
        if rdtype == "TXT":
            return Answers([FakeTXT()])
        raise dns.resolver.NoAnswer

    monkeypatch.setattr(dns.resolver, "resolve", fake_resolve)
    response = client.post("/api/intel/domain", json={"value": "example.org"})
    assert response.status_code == 200
    assert response.json()["records"]["TXT"] == ["v=spf1 include:_spf.example.org -all"]


def test_mail_auth_ignores_lookalike_tags_and_out_of_range_pct(monkeypatch):
    import dns.resolver

    class FakeTXT:
        def __init__(self, text):
            self.strings = [text.encode()]

    class Answers(list):
        rrset = True

    def fake_resolve(name, rdtype, **kwargs):
        if name == "example.org":
            return Answers([FakeTXT("v=spf10 -all")])
        if name == "_dmarc.example.org":
            return Answers([FakeTXT("v=dmarc1; p=reject; pct=250")])
        raise dns.resolver.NoAnswer

    monkeypatch.setattr(dns.resolver, "resolve", fake_resolve)
    response = client.post("/api/intel/mail-auth", json={"value": "example.org"})
    assert response.status_code == 200
    data = response.json()
    assert data["spf"]["present"] is False
    assert data["dmarc"]["present"] is True
    assert data["dmarc"]["policy"] == "reject"
    assert data["dmarc"]["pct"] is None


def test_punycode_tld_domain_is_classified():
    data = classify_indicator("example.xn--p1ai")
    assert data["type"] == "domain"
    assert data["normalized"] == "example.xn--p1ai"
    assert classify_indicator("example.xn--")["type"] == "unknown"
