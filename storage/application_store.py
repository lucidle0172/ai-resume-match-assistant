from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from core.history_report_builder import build_application_history_markdown


DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "applications.db"
APPLICATION_STATUSES = ["待投递", "已投递", "已沟通", "面试中", "已结束"]


class ApplicationStore:
    """Persist local application analysis records with sqlite3."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS application_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT,
                    company_name TEXT,
                    job_title TEXT,
                    role_type TEXT,
                    workflow_type TEXT,
                    llm_enabled INTEGER,
                    score REAL,
                    tfidf_score REAL,
                    core_coverage_score REAL,
                    level TEXT,
                    matched_keywords_count INTEGER,
                    total_core_keywords INTEGER,
                    missing_keywords TEXT,
                    jd_preview TEXT,
                    resume_preview TEXT,
                    analysis_report TEXT,
                    agent_trace_report TEXT,
                    status TEXT,
                    notes TEXT
                )
                """
            )

    def save_record(self, record: dict) -> int:
        self.init_db()
        normalized = self._normalize_record(record)
        columns = list(normalized.keys())
        placeholders = ", ".join("?" for _ in columns)
        column_sql = ", ".join(columns)
        values = [normalized[column] for column in columns]
        with self._connect() as connection:
            cursor = connection.execute(
                f"INSERT INTO application_records ({column_sql}) VALUES ({placeholders})",
                values,
            )
            return int(cursor.lastrowid)

    def list_records(self, limit: int = 20) -> list[dict]:
        self.init_db()
        safe_limit = max(1, int(limit))
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM application_records
                ORDER BY datetime(created_at) DESC, id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def get_record(self, record_id: int) -> dict | None:
        self.init_db()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM application_records WHERE id = ?",
                (int(record_id),),
            ).fetchone()
        return self._row_to_dict(row) if row is not None else None

    def update_status(self, record_id: int, status: str, notes: str | None = None) -> bool:
        self.init_db()
        normalized_status = status if status in APPLICATION_STATUSES else "待投递"
        with self._connect() as connection:
            if notes is None:
                cursor = connection.execute(
                    "UPDATE application_records SET status = ? WHERE id = ?",
                    (normalized_status, int(record_id)),
                )
            else:
                cursor = connection.execute(
                    "UPDATE application_records SET status = ?, notes = ? WHERE id = ?",
                    (normalized_status, notes, int(record_id)),
                )
            return cursor.rowcount > 0

    def delete_record(self, record_id: int) -> bool:
        self.init_db()
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM application_records WHERE id = ?",
                (int(record_id),),
            )
            return cursor.rowcount > 0

    def export_records_to_markdown(self, records: list[dict]) -> str:
        return build_application_history_markdown(records)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _normalize_record(self, record: dict) -> dict[str, Any]:
        status = str(record.get("status") or "待投递")
        if status not in APPLICATION_STATUSES:
            status = "待投递"

        return {
            "created_at": str(record.get("created_at") or datetime.now().isoformat(timespec="seconds")),
            "company_name": _clean_text(record.get("company_name")),
            "job_title": _clean_text(record.get("job_title")),
            "role_type": _clean_text(record.get("role_type")),
            "workflow_type": _clean_text(record.get("workflow_type"), "rule_based"),
            "llm_enabled": 1 if record.get("llm_enabled") else 0,
            "score": _float(record.get("score")),
            "tfidf_score": _float(record.get("tfidf_score")),
            "core_coverage_score": _float(record.get("core_coverage_score")),
            "level": _clean_text(record.get("level")),
            "matched_keywords_count": _int(record.get("matched_keywords_count")),
            "total_core_keywords": _int(record.get("total_core_keywords")),
            "missing_keywords": _serialize_missing_keywords(record.get("missing_keywords")),
            "jd_preview": _clean_text(record.get("jd_preview")),
            "resume_preview": _clean_text(record.get("resume_preview")),
            "analysis_report": _clean_text(record.get("analysis_report")),
            "agent_trace_report": _clean_text(record.get("agent_trace_report")),
            "status": status,
            "notes": _clean_text(record.get("notes")),
        }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        data = dict(row)
        data["llm_enabled"] = bool(data.get("llm_enabled"))
        data["missing_keywords"] = _deserialize_missing_keywords(data.get("missing_keywords"))
        return data


def _clean_text(value: object, fallback: str = "") -> str:
    if value is None:
        return fallback
    return str(value).strip()


def _float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _int(value: object) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _serialize_missing_keywords(value: object) -> str:
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    if value is None:
        return json.dumps([], ensure_ascii=False)
    text = str(value).strip()
    if not text:
        return json.dumps([], ensure_ascii=False)
    return json.dumps([item.strip() for item in text.split("、") if item.strip()], ensure_ascii=False)


def _deserialize_missing_keywords(value: object) -> list[str]:
    if value is None:
        return []
    try:
        parsed = json.loads(str(value))
    except json.JSONDecodeError:
        text = str(value).strip()
        return [text] if text else []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]
