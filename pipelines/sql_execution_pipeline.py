import logging
from typing import Any, Dict

import pandas as pd
import psycopg2
from psycopg2 import sql as psql

from support.rag_settings import load_rag_settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_s = load_rag_settings()
postgres_conn = {
    "dbname": _s.db_name,
    "user": _s.db_user,
    "password": _s.db_password,
    "host": _s.db_host,
    "port": _s.db_port,
}


class SQLExecutionPipeline:
    """Execute read-oriented SQL against PostgreSQL."""

    def __init__(self):
        self.connection_params = postgres_conn

    def execute_query(self, sql_query: str, limit: int = 1000) -> Dict[str, Any]:
        try:
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            logger.info("Executing SQL: %s…", sql_query[:120])
            cursor.execute(sql_query)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            results = cursor.fetchmany(limit)
            df = pd.DataFrame(results, columns=columns) if results else pd.DataFrame()
            clean_query = sql_query.rstrip().rstrip(";")
            cursor.execute(f"SELECT COUNT(*) FROM ({clean_query}) as subquery")
            total_count = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return {
                "success": True,
                "data": df.to_dict("records") if not df.empty else [],
                "columns": columns,
                "row_count": len(df),
                "total_count": total_count,
                "query": sql_query,
                "execution_time": None,
                "error": None,
            }
        except psycopg2.Error as e:
            logger.error("PostgreSQL error: %s", e)
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "total_count": 0,
                "query": sql_query,
                "execution_time": None,
                "error": str(e),
            }
        except Exception as e:
            logger.error("Unexpected error: %s", e)
            return {
                "success": False,
                "data": [],
                "columns": [],
                "row_count": 0,
                "total_count": 0,
                "query": sql_query,
                "execution_time": None,
                "error": str(e),
            }

    def test_connection(self) -> bool:
        try:
            conn = psycopg2.connect(**self.connection_params)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            conn.close()
            return True
        except Exception as e:
            logger.error("Connection test failed: %s", e)
            return False

    def get_table_info(self, table_name: str = "ocean_data") -> Dict[str, Any]:
        try:
            conn = psycopg2.connect(**self.connection_params)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
                """,
                (table_name,),
            )
            columns = cursor.fetchall()
            count_q = psql.SQL("SELECT COUNT(*) FROM {}").format(psql.Identifier(table_name))
            cursor.execute(count_q)
            row_count = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return {
                "table_name": table_name,
                "columns": [{"name": c[0], "type": c[1], "nullable": c[2]} for c in columns],
                "row_count": row_count,
            }
        except Exception as e:
            logger.error("get_table_info: %s", e)
            return {"table_name": table_name, "columns": [], "row_count": 0, "error": str(e)}


def main():
    pipeline = SQLExecutionPipeline()
    if not pipeline.test_connection():
        print("Connection failed")
        return
    print("OK:", pipeline.get_table_info())


if __name__ == "__main__":
    main()
