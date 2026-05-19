"""Validate and constrain generated SQL for read-only ocean_data access."""
import re
from typing import Optional

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|"
    r"EXECUTE|CALL|COPY|VACUUM|SET\s+SESSION)\b",
    re.IGNORECASE | re.DOTALL,
)


def _extract_sql_block(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:sql)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text


def sanitize_sql(raw: str, default_limit: int = 500) -> Optional[str]:
    """
    Allow only a single SELECT against ocean_data (or subqueries).
    Appends LIMIT if missing. Returns None if unsafe or empty.
    """
    if not raw:
        return None
    sql = _extract_sql_block(raw).strip()
    # Take first statement only
    if ";" in sql:
        sql = sql.split(";")[0].strip()
    if not sql:
        return None
    if not re.match(r"^\s*SELECT\b", sql, re.IGNORECASE):
        return None
    if _FORBIDDEN.search(sql):
        return None
    # Restrict to expected table name in outer query (heuristic: must mention ocean_data)
    if not re.search(r"\bocean_data\b", sql, re.IGNORECASE):
        return None
    if not re.search(r"\bLIMIT\s+\d+\b", sql, re.IGNORECASE):
        sql = sql.rstrip().rstrip(";") + f" LIMIT {int(default_limit)}"
    return sql
