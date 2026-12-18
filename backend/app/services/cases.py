from datetime import datetime, timezone
from sqlalchemy import func, select, update
from backend.app.core.config import APP_VERSION
from backend.app.db import Base, SessionLocal, engine
from backend.app.models.db_models import Case, Indicator


def initialize(_db_path=None):
    """Create current schema. _db_path is retained for compatibility with v0.1 tests."""
    from backend.app.models import db_models  # noqa: F401  (register all tables)
    Base.metadata.create_all(bind=engine)


def _serialize(row: Case, indicator_count: int | None = None) -> dict:
    created_at = row.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    payload = {
        "id": row.id,
        "title": row.title,
        "notes": row.notes,
        "created_at": created_at.isoformat(),
    }
    if indicator_count is not None:
        payload["indicator_count"] = indicator_count
    return payload


def create_case(title: str, notes: str, _db_path=None) -> dict:
    with SessionLocal() as session:
        row = Case(title=title, notes=notes)
        session.add(row)
        session.commit()
        session.refresh(row)
        return {**_serialize(row), "indicator_count": 0}


def list_cases(_db_path=None) -> list[dict]:
    indicator_count = (
        select(func.count(Indicator.id))
        .where(Indicator.case_id == Case.id)
        .correlate(Case)
        .scalar_subquery()
    )
    with SessionLocal() as session:
        rows = session.execute(
            select(Case, indicator_count).order_by(Case.id.desc())
        ).all()
        return [_serialize(row, count or 0) for row, count in rows]


def get_case(case_id: int, _db_path=None) -> dict | None:
    from backend.app.services.indicators import indicator_summary, serialize_indicator

    with SessionLocal() as session:
        row = session.get(Case, case_id)
        if row is None:
            return None
        indicators = session.scalars(
            select(Indicator).where(Indicator.case_id == case_id).order_by(Indicator.id.desc())
        ).all()
        serialized_indicators = [
            {**serialize_indicator(item, row.title), "duplicate": False}
            for item in indicators
        ]
        return {
            **_serialize(row, len(serialized_indicators)),
            "indicators": serialized_indicators,
            "indicator_summary": indicator_summary(serialized_indicators),
        }


def update_case(case_id: int, changes: dict, _db_path=None) -> dict | None:
    allowed = {"title", "notes"}
    changes = {key: value for key, value in changes.items() if key in allowed}
    if not changes or all(value is None for value in changes.values()):
        raise ValueError("Provide a title or notes value to update.")
    with SessionLocal() as session:
        row = session.get(Case, case_id)
        if row is None:
            return None
        if changes.get("title") is not None:
            row.title = changes["title"]
        if changes.get("notes") is not None:
            row.notes = changes["notes"]
        session.commit()
        session.refresh(row)
        count = session.scalar(select(func.count(Indicator.id)).where(Indicator.case_id == case_id))
        return _serialize(row, count or 0)


def delete_case(case_id: int, _db_path=None) -> bool:
    with SessionLocal() as session:
        row = session.get(Case, case_id)
        if row is None:
            return False
        # Keep linked indicators in the registry, but detach them portably across
        # SQLite and PostgreSQL without relying on implicit FK cascade behavior.
        session.execute(
            update(Indicator).where(Indicator.case_id == case_id).values(case_id=None)
        )
        session.delete(row)
        session.commit()
        return True


def build_case_report(case_id: int, _db_path=None) -> dict | None:
    from backend.app.services.indicators import indicator_summary, serialize_indicator

    with SessionLocal() as session:
        row = session.get(Case, case_id)
        if row is None:
            return None
        indicators = session.scalars(
            select(Indicator).where(Indicator.case_id == case_id).order_by(Indicator.id.asc())
        ).all()
        serialized_indicators = [
            {**serialize_indicator(item, row.title), "duplicate": False}
            for item in indicators
        ]
        return {
            "product": "OMNITRACE",
            "version": APP_VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case": _serialize(row, len(serialized_indicators)),
            "indicators": serialized_indicators,
            "indicator_summary": indicator_summary(serialized_indicators),
            "notes": [
                "Indicators are analyst-entered values and are not threat verdicts.",
                "Account existence, ownership, and maliciousness are not automatically verified.",
                "Public records may be stale, incomplete, redacted, or misleading.",
            ],
        }


def _md_cell(value) -> str:
    return str(value if value is not None else "").replace("\\", "\\\\").replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>")


def render_case_report_markdown(report: dict) -> str:
    case = report["case"]
    lines = [
        "# OMNITRACE Case Report",
        "",
        f"- **Case ID:** {case['id']}",
        f"- **Title:** {case['title']}",
        f"- **Created (UTC):** {case['created_at']}",
        f"- **Report generated (UTC):** {report['generated_at']}",
        f"- **Product version:** {report['version']}",
        "",
        "## Scope & Notes",
        "",
        case["notes"] or "_No notes recorded._",
        "",
        f"## Indicators ({len(report['indicators'])})",
        "",
    ]
    if report["indicators"]:
        lines.extend([
            "| Type | Value | Note | Added (UTC) |",
            "| --- | --- | --- | --- |",
        ])
        for item in report["indicators"]:
            lines.append(
                f"| {_md_cell(item['indicator_type'])} | {_md_cell(item['value'])} | "
                f"{_md_cell(item['note'])} | {_md_cell(item['created_at'])} |"
            )
    else:
        lines.append("_No indicators linked to this case._")
    lines.extend(["", "## Summary by Type", ""])
    counts = report["indicator_summary"]["counts_by_type"]
    if counts:
        lines.extend(f"- **{kind}:** {count}" for kind, count in sorted(counts.items()))
    else:
        lines.append("- No indicators recorded.")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {note}" for note in report["notes"])
    lines.append("")
    return "\n".join(lines)
