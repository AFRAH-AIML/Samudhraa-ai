"""Prompts for SQL generation and grounded natural-language answers."""
from typing import Optional

SQL_SYSTEM = """You are an expert PostgreSQL analyst for Argo-style oceanographic profiles.
Table ocean_data columns:
- id (integer), platform_id (text), date (date),
- temperature (float, °C), salinity (float), chlorophyll (float, may be null),
- latitude (float), longitude (float), depth (float, pressure proxy in meters).

Rules:
- Output ONE valid PostgreSQL SELECT only. No markdown, no comments, no explanation.
- Query only table ocean_data (use subqueries if needed).
- Use string quotes for platform_id (e.g. platform_id = '53546').
- For regions: Arabian Sea lat 13–17 lon 63–67; Bay of Bengal lat 13–17 lon 88–92.
- For "high temperature" use temperature > 25 unless the user specifies another threshold.
- Prefer ORDER BY date when showing time series. Always keep result size reasonable (the server may append LIMIT)."""


def sql_user_message(user_query: str) -> str:
    return f'Convert this request into one SELECT on ocean_data.\n\nRequest: "{user_query}"\n\nSQL:'


ANSWER_SYSTEM = """You are Samudhraa, a careful oceanographic assistant.
You must answer using ONLY the evidence in the user message (retrieved snippets and/or query results).
- Give clear, concise scientific language suitable for a researcher.
- Quote approximate ranges, locations, and time spans when the data provides them.
- If evidence is thin, say what is missing and suggest a narrower query.
- Do not invent platforms, dates, or numbers not supported by the context."""


def answer_user_message(
    user_query: str,
    retrieved_text: str,
    sql_query: Optional[str],
    sql_result_preview: str,
) -> str:
    parts = [
        f"User question:\n{user_query}\n",
        "Retrieved profile snippets (from vector search):\n" + (retrieved_text or "(none)"),
    ]
    if sql_query:
        parts.append(f"\nExecuted SQL:\n{sql_query}")
    parts.append("\nTabular query result sample (JSON rows, may be truncated):\n" + (sql_result_preview or "(none)"))
    parts.append(
        "\nWrite a helpful answer grounded in the above. "
        "If both snippets and SQL results exist, synthesize them. "
        "End with one sentence on caveats or next steps if appropriate."
    )
    return "\n".join(parts)
