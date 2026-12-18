from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.cases import initialize

initialize()
client = TestClient(app)


def _create_case(title: str, notes: str = "Scope") -> dict:
    response = client.post("/api/cases", json={"title": title, "notes": notes})
    assert response.status_code == 201
    return response.json()


def test_case_detail_update_and_delete_detaches_indicators():
    case = _create_case("Case detail test", "Initial notes")
    case_id = case["id"]

    empty_detail = client.get(f"/api/cases/{case_id}")
    assert empty_detail.status_code == 200
    assert empty_detail.json()["indicators"] == []
    assert empty_detail.json()["indicator_count"] == 0

    indicator = client.post("/api/indicators", json={
        "value": "case-detail.example", "case_id": case_id, "note": "linked"
    })
    assert indicator.status_code == 201

    detail = client.get(f"/api/cases/{case_id}").json()
    assert detail["indicator_count"] == 1
    assert detail["indicator_summary"]["counts_by_type"] == {"domain": 1}
    assert detail["indicators"][0]["value"] == "case-detail.example"

    updated = client.patch(f"/api/cases/{case_id}", json={
        "title": "Updated title", "notes": "  Updated notes  "
    })
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "Updated title"
    assert body["notes"] == "Updated notes"

    assert client.patch(f"/api/cases/{case_id}", json={"title": "   "}).status_code == 422
    assert client.patch(f"/api/cases/{case_id}", json={}).status_code == 422
    assert client.patch("/api/cases/999999", json={"title": "x"}).status_code == 404
    assert client.get("/api/cases/999999").status_code == 404

    listed = client.get("/api/cases").json()["cases"]
    match = next(item for item in listed if item["id"] == case_id)
    assert match["indicator_count"] == 1

    assert client.delete(f"/api/cases/{case_id}").status_code == 204
    assert client.get(f"/api/cases/{case_id}").status_code == 404
    assert client.delete(f"/api/cases/{case_id}").status_code == 404

    all_items = client.get("/api/indicators?limit=500").json()["indicators"]
    detached = next(item for item in all_items if item["value"] == "case-detail.example")
    assert detached["case_id"] is None
    assert detached["case_title"] is None


def test_case_report_json_and_markdown():
    case = _create_case("Report case", "Scope notes | pipe")
    case_id = case["id"]
    client.post("/api/indicators", json={
        "value": "report-indicator.example", "note": "note | pipe", "case_id": case_id
    })

    json_response = client.get(f"/api/cases/{case_id}/report")
    assert json_response.status_code == 200
    report = json_response.json()
    assert report["product"] == "OMNITRACE"
    assert report["case"]["id"] == case_id
    assert len(report["indicators"]) == 1
    assert report["indicator_summary"]["counts_by_type"]["domain"] == 1
    assert any("not threat verdicts" in note for note in report["notes"])

    markdown_response = client.get(f"/api/cases/{case_id}/report?format=markdown")
    assert markdown_response.status_code == 200
    assert markdown_response.headers["content-type"].startswith("text/markdown")
    assert "# OMNITRACE Case Report" in markdown_response.text
    assert "Report case" in markdown_response.text
    assert "report-indicator.example" in markdown_response.text
    assert "note \\| pipe" in markdown_response.text
    assert "## Limitations" in markdown_response.text

    assert client.get(f"/api/cases/{case_id}/report?format=xml").status_code == 422
    assert client.get("/api/cases/999999/report").status_code == 404


def test_empty_case_report_explains_missing_indicators():
    case = _create_case("Empty report case", "")
    response = client.get(f"/api/cases/{case['id']}/report?format=markdown")
    assert response.status_code == 200
    assert "_No indicators linked to this case._" in response.text
    assert "_No notes recorded._" in response.text
