#!/usr/bin/env python3
"""
Local ocean RAG: Chroma retrieval + grounded Mistral/Llama answers + optional PostgreSQL SQL.
Uses GPU when available. Chroma credentials from environment (Chroma Cloud or local persist).
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import torch
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from sqlalchemy import URL, create_engine, text

from support.chroma_store import get_chroma_client
from support.llm_inference import LocalInstructLLM, preview_rows, try_load_first_model
from support.ocean_prompts import ANSWER_SYSTEM, SQL_SYSTEM, answer_user_message, sql_user_message
from support.rag_settings import RagSettings, load_rag_settings
from support.sql_guard import sanitize_sql

load_dotenv()


class AdvancedLocalRAG:
    def __init__(self):
        self.settings: RagSettings = load_rag_settings()
        self._setup_llm()
        self._setup_embeddings()
        self._setup_chroma()
        self._setup_database()
        self.available_platforms: Optional[List[str]] = None
        self.model_name: Optional[str] = None

    def _setup_llm(self) -> None:
        self.llm: Optional[LocalInstructLLM] = None
        self.model_name = None
        llm, mid = try_load_first_model(
            self.settings.model_candidates,
            self.settings.hf_token,
            self.settings,
        )
        self.llm = llm
        self.model_name = mid
        if not self.llm:
            print("No local instruct LLM loaded — SQL and long answers will use fallbacks.")

    def _setup_embeddings(self) -> None:
        print(f"Loading embeddings: {self.settings.embedding_model_id} …")
        self.embeddings = SentenceTransformer(self.settings.embedding_model_id)
        if torch.cuda.is_available():
            try:
                self.embeddings = self.embeddings.cuda()
            except Exception:
                pass
        print("Embeddings ready.")

    def _setup_chroma(self) -> None:
        self.collection = None
        try:
            client = get_chroma_client(self.settings)
            self.collection = client.get_or_create_collection(self.settings.chroma_collection)
            print(f"Chroma collection ready: {self.settings.chroma_collection}")
        except Exception as e:
            print(f"Chroma unavailable: {e}. Retrieval disabled until credentials are set.")

    def _setup_database(self) -> None:
        cfg = self.settings
        try:
            url = URL.create(
                drivername="postgresql+psycopg2",
                username=cfg.db_user,
                password=cfg.db_password or None,
                host=cfg.db_host,
                port=int(cfg.db_port) if str(cfg.db_port).isdigit() else 5432,
                database=cfg.db_name,
            )
            self.engine = create_engine(url, pool_pre_ping=True)
            with self.engine.connect() as c:
                c.execute(text("SELECT 1"))
            print("PostgreSQL connection OK.")
        except Exception as e:
            print(f"PostgreSQL unavailable: {e}")
            self.engine = None

    def get_available_platforms(self) -> List[str]:
        if not self.engine:
            return []
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text("SELECT DISTINCT platform_id FROM ocean_data ORDER BY platform_id LIMIT 50")
                )
                return [str(row[0]).strip() for row in result.fetchall() if row[0]]
        except Exception as e:
            print(f"Platform list failed: {e}")
            return []

    def retrieve_documents(self, query: str, k: int = 8) -> List[Dict[str, Any]]:
        if not self.collection:
            return []
        try:
            qe = self.embeddings.encode(query).tolist()
            results = self.collection.query(query_embeddings=[qe], n_results=k)
            documents: List[Dict[str, Any]] = []
            if results.get("documents") and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    documents.append(
                        {
                            "content": doc,
                            "metadata": results["metadatas"][0][i] if results.get("metadatas") else {},
                            "score": results["distances"][0][i] if results.get("distances") else 0.0,
                        }
                    )
            return documents
        except Exception as e:
            print(f"Retrieval failed: {e}")
            return []

    def generate_sql(self, user_query: str) -> Optional[str]:
        if not self.llm:
            return None
        raw = self.llm.generate(
            SQL_SYSTEM,
            sql_user_message(user_query),
            max_new_tokens=256,
            temperature=0.05,
        )
        return sanitize_sql(raw, self.settings.sql_row_limit)

    def classify_mode(self, query: str) -> str:
        q = query.lower()
        text_overrides = [
            "in text",
            "text only",
            "no chart",
            "without visualization",
            "explain in words",
        ]
        if any(k in q for k in text_overrides):
            return "text"

        viz_keywords = [
            "plot",
            "chart",
            "graph",
            "visualize",
            "visualization",
            "compare",
            "comapre",
            "vs",
            "versus",
            "trend",
            "over time",
            "distribution",
            "histogram",
            "scatter",
            "bar",
            "line",
            "map",
        ]
        return "visualization" if any(k in q for k in viz_keywords) else "text"

    def extract_features(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        features: Dict[str, Any] = {
            "mode": self.classify_mode(query),
            "metric": "temperature" if "temperature" in q else ("salinity" if "salinity" in q else None),
            "compare": any(k in q for k in ["compare", "vs", "versus"]),
            "trend": any(k in q for k in ["trend", "over time", "by date", "time series"]),
            "distribution": any(k in q for k in ["distribution", "histogram", "frequency"]),
            "map": any(k in q for k in ["map", "spatial", "location", "geographic"]),
            "platform_id": None,
            "region": None,
            "date_start": None,
            "date_end": None,
        }
        m = re.search(r"\bplatform\s+(\d+)\b", q)
        if m:
            features["platform_id"] = m.group(1)

        years = re.findall(r"\b(19\d{2}|20\d{2})\b", q)
        if len(years) >= 2:
            features["date_start"] = f"{years[0]}-01-01"
            features["date_end"] = f"{years[1]}-12-31"
        elif len(years) == 1:
            features["date_start"] = f"{years[0]}-01-01"
            features["date_end"] = f"{years[0]}-12-31"

        if "arabian sea" in q:
            features["region"] = {"name": "Arabian Sea", "lat": (13, 17), "lon": (63, 67)}
        elif "bay of bengal" in q:
            features["region"] = {"name": "Bay of Bengal", "lat": (13, 17), "lon": (88, 92)}
        elif "indian ocean" in q:
            features["region"] = {"name": "Indian Ocean", "lat": (-22, -18), "lon": (78, 82)}
        return features

    def build_deterministic_sql(self, query: str) -> Tuple[Optional[str], Dict[str, Any]]:
        f = self.extract_features(query)
        where: List[str] = []
        if f["platform_id"]:
            where.append(f"platform_id = '{f['platform_id']}'")
        if f["date_start"] and f["date_end"]:
            where.append(f"date BETWEEN '{f['date_start']}' AND '{f['date_end']}'")
        if f["region"]:
            lat0, lat1 = f["region"]["lat"]
            lon0, lon1 = f["region"]["lon"]
            where.append(f"latitude BETWEEN {lat0} AND {lat1}")
            where.append(f"longitude BETWEEN {lon0} AND {lon1}")
        if "high temperature" in query.lower() and f["metric"] in (None, "temperature"):
            where.append("temperature > 25")
            f["metric"] = "temperature"
        if "low salinity" in query.lower() and f["metric"] in (None, "salinity"):
            where.append("salinity < 34")
            f["metric"] = "salinity"

        where_sql = f" WHERE {' AND '.join(where)}" if where else ""
        metric = f["metric"] or "temperature"

        if f["mode"] == "visualization":
            if f["trend"]:
                sql = (
                    f"SELECT date, AVG({metric}) AS value "
                    f"FROM ocean_data{where_sql} GROUP BY date ORDER BY date "
                    f"LIMIT {self.settings.sql_row_limit}"
                )
                f["x_axis"], f["y_axis"], f["graph_type"] = "date", "value", "line"
                return sql, f
            if f["compare"] or "by platform" in query.lower():
                sql = (
                    f"SELECT platform_id, AVG({metric}) AS value "
                    f"FROM ocean_data{where_sql} GROUP BY platform_id ORDER BY value DESC "
                    f"LIMIT {self.settings.sql_row_limit}"
                )
                f["x_axis"], f["y_axis"], f["graph_type"] = "platform_id", "value", "bar"
                return sql, f
            if f["map"]:
                sql = (
                    f"SELECT latitude, longitude, {metric}, date, platform_id "
                    f"FROM ocean_data{where_sql} ORDER BY date DESC "
                    f"LIMIT {self.settings.sql_row_limit}"
                )
                f["x_axis"], f["y_axis"], f["graph_type"] = "latitude", "longitude", "scatter"
                return sql, f
            if f["distribution"]:
                sql = (
                    f"SELECT {metric} AS value FROM ocean_data{where_sql} "
                    f"ORDER BY value LIMIT {self.settings.sql_row_limit}"
                )
                f["x_axis"], f["y_axis"], f["graph_type"] = "value", "value", "histogram"
                return sql, f
            sql = (
                f"SELECT date, {metric}, platform_id, latitude, longitude, depth "
                f"FROM ocean_data{where_sql} ORDER BY date DESC "
                f"LIMIT {self.settings.sql_row_limit}"
            )
            f["x_axis"], f["y_axis"], f["graph_type"] = "date", metric, "line"
            return sql, f

        sql = (
            "SELECT platform_id, date, temperature, salinity, latitude, longitude, depth "
            f"FROM ocean_data{where_sql} ORDER BY date DESC LIMIT {self.settings.sql_row_limit}"
        )
        return sql, f

    def execute_sql(self, sql_query: Optional[str]) -> Dict[str, Any]:
        if not sql_query or not self.engine:
            return {"success": False, "error": "No safe SQL or database offline", "data": []}
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(sql_query))
                cols = list(result.keys()) if result.keys() else []
                rows = result.fetchall()
                data = [dict(zip(cols, row)) for row in rows]
                return {
                    "success": True,
                    "data": data,
                    "row_count": len(data),
                    "columns": cols,
                    "query": sql_query,
                }
        except Exception as e:
            return {"success": False, "error": str(e), "data": [], "query": sql_query}

    def _rows_to_docs(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for r in rows[: min(200, self.settings.sql_row_limit)]:
            parts = [f"{k}: {v}" for k, v in r.items() if v is not None]
            out.append({"content": ", ".join(parts), "metadata": dict(r), "score": 0.0})
        return out

    def analyze_retrieved_data(self, docs: List[Dict]) -> Dict[str, Any]:
        if not docs:
            return {}
        analysis: Dict[str, Any] = {
            "platforms": set(),
            "temperature_range": {"min": float("inf"), "max": float("-inf")},
            "salinity_range": {"min": float("inf"), "max": float("-inf")},
            "locations": [],
            "date_range": {"min": None, "max": None},
            "depths": [],
            "statistics": {},
        }
        temperatures: List[float] = []
        salinities: List[float] = []
        for doc in docs:
            md = doc.get("metadata") or {}
            if "platform_id" in md and md["platform_id"] is not None:
                analysis["platforms"].add(str(md["platform_id"]))
            if md.get("temperature") is not None:
                try:
                    t = float(md["temperature"])
                    temperatures.append(t)
                    analysis["temperature_range"]["min"] = min(analysis["temperature_range"]["min"], t)
                    analysis["temperature_range"]["max"] = max(analysis["temperature_range"]["max"], t)
                except (TypeError, ValueError):
                    pass
            if md.get("salinity") is not None:
                try:
                    s = float(md["salinity"])
                    salinities.append(s)
                    analysis["salinity_range"]["min"] = min(analysis["salinity_range"]["min"], s)
                    analysis["salinity_range"]["max"] = max(analysis["salinity_range"]["max"], s)
                except (TypeError, ValueError):
                    pass
            if md.get("latitude") is not None and md.get("longitude") is not None:
                analysis["locations"].append({"lat": md["latitude"], "lon": md["longitude"]})
            if md.get("date") is not None:
                ds = str(md["date"])
                dr = analysis["date_range"]
                if dr["min"] is None or ds < dr["min"]:
                    dr["min"] = ds
                if dr["max"] is None or ds > dr["max"]:
                    dr["max"] = ds
            if md.get("depth") is not None:
                try:
                    analysis["depths"].append(float(md["depth"]))
                except (TypeError, ValueError):
                    pass
        if temperatures:
            m = sum(temperatures) / len(temperatures)
            analysis["statistics"]["avg_temperature"] = m
            analysis["statistics"]["temp_std"] = (
                sum((t - m) ** 2 for t in temperatures) / len(temperatures)
            ) ** 0.5
        if salinities:
            m = sum(salinities) / len(salinities)
            analysis["statistics"]["avg_salinity"] = m
            analysis["statistics"]["sal_std"] = (sum((s - m) ** 2 for s in salinities) / len(salinities)) ** 0.5
        analysis["platforms"] = list(analysis["platforms"])
        return analysis

    def classify_query_type(self, query: str) -> str:
        q = query.lower()
        analytical = [
            "show",
            "plot",
            "graph",
            "chart",
            "visualize",
            "trend",
            "pattern",
            "distribution",
            "compare",
            "analyze",
            "scatter",
            "histogram",
            "map",
            "heatmap",
        ]
        statistical = [
            "average",
            "mean",
            "maximum",
            "minimum",
            "max",
            "min",
            "count",
            "standard deviation",
            "median",
        ]
        if any(w in q for w in analytical):
            return "analytical"
        if any(w in q for w in statistical):
            return "statistical"
        if "compare" in q or " vs " in q or "versus" in q:
            return "comparison"
        return "textual"

    def extract_data_points(self, docs: List[Dict], _query_type: str) -> Dict[str, Any]:
        if not docs:
            return {"data_points": [], "metadata": {}}
        data_points: List[Dict[str, Any]] = []
        meta = {
            "total_records": len(docs),
            "platforms": set(),
            "date_range": {"min": None, "max": None},
            "variables": set(),
        }
        for doc in docs:
            md = doc.get("metadata") or {}
            if md.get("platform_id") is not None:
                meta["platforms"].add(str(md["platform_id"]))
            if md.get("date") is not None:
                ds = str(md["date"])
                if meta["date_range"]["min"] is None or ds < meta["date_range"]["min"]:
                    meta["date_range"]["min"] = ds
                if meta["date_range"]["max"] is None or ds > meta["date_range"]["max"]:
                    meta["date_range"]["max"] = ds
            dp = {
                "id": md.get("id", len(data_points)),
                "platform_id": str(md.get("platform_id", "")).strip(),
                "date": md.get("date"),
                "latitude": md.get("latitude"),
                "longitude": md.get("longitude"),
                "depth": md.get("depth"),
                "temperature": md.get("temperature"),
                "salinity": md.get("salinity"),
                "score": doc.get("score", 0.0),
            }
            if dp["temperature"] is not None:
                meta["variables"].add("temperature")
            if dp["salinity"] is not None:
                meta["variables"].add("salinity")
            data_points.append(dp)
        meta["platforms"] = list(meta["platforms"])
        meta["variables"] = list(meta["variables"])
        return {"data_points": data_points, "metadata": meta}

    def determine_graph_type(self, query: str, data_points: List[Dict]) -> str:
        q = query.lower()
        if any(w in q for w in ["trend", "over time", "by date", "temporal"]):
            return "line"
        if any(w in q for w in ["distribution", "histogram", "frequency"]):
            return "histogram"
        if any(w in q for w in ["correlation", "relationship", "scatter"]):
            return "scatter"
        if any(w in q for w in ["map", "location", "geographic", "spatial"]):
            return "map"
        if any(w in q for w in ["compare", "comparison", "vs", "versus"]):
            return "bar"
        if len(data_points) > 50:
            return "scatter"
        if len(data_points) > 20:
            return "line"
        return "bar"

    def generate_json_response(
        self, query: str, docs: List[Dict], sql_results: Optional[Dict[str, Any]], spec: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        ext = self.extract_data_points(docs, "analytical")
        data_points = ext["data_points"]
        metadata = ext["metadata"]
        graph_type = (spec or {}).get("graph_type") or self.determine_graph_type(query, data_points)
        ql = query.lower()
        x_axis = (spec or {}).get("x_axis", "date")
        y_axis = (spec or {}).get("y_axis", "temperature")
        if spec is None:
            x_axis, y_axis = "date", "temperature"
        if spec is None:
            if "salinity" in ql and "temperature" not in ql:
                y_axis = "salinity"
            elif "depth" in ql:
                x_axis, y_axis = "depth", "temperature" if "temperature" in ql else "salinity"
            elif "latitude" in ql or "longitude" in ql:
                x_axis, y_axis = "latitude", "longitude"
        return {
            "query_type": "analytical",
            "response_format": "json",
            "graph_type": graph_type,
            "x_axis": x_axis,
            "y_axis": y_axis,
            "data_points": data_points,
            "metadata": {
                "total_records": metadata["total_records"],
                "platforms": metadata["platforms"],
                "date_range": metadata["date_range"],
                "variables": metadata["variables"],
                "query": query,
            },
            "visualization_config": {
                "title": f"Oceanographic analysis: {query}",
                "x_label": x_axis.replace("_", " ").title(),
                "y_label": y_axis.replace("_", " ").title(),
                "color_by": "platform_id" if len(metadata["platforms"]) > 1 else None,
            },
        }

    def generate_json_from_sql(
        self, query: str, sql_results: Optional[Dict[str, Any]], spec: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Build visualization payload directly from SQL rows.
        This is the most faithful source for charting trend/compare requests.
        """
        if not sql_results or not sql_results.get("success"):
            return None
        rows = sql_results.get("data") or []
        if not rows:
            return None

        x_axis = spec.get("x_axis", "date")
        y_axis = spec.get("y_axis", "value")
        graph_type = spec.get("graph_type", "line")

        # Fallback to available columns if planned axes are absent.
        sample = rows[0]
        if x_axis not in sample:
            if "date" in sample:
                x_axis = "date"
            elif "platform_id" in sample:
                x_axis = "platform_id"
            else:
                x_axis = next(iter(sample.keys()))
        if y_axis not in sample:
            numeric_candidates = []
            for k, v in sample.items():
                if k == x_axis:
                    continue
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    numeric_candidates.append(k)
            y_axis = numeric_candidates[0] if numeric_candidates else x_axis

        points: List[Dict[str, Any]] = []
        for i, r in enumerate(rows):
            p = dict(r)
            p.setdefault("id", i)
            p.setdefault("score", 0.0)
            points.append(p)

        # Keep payload UI-friendly
        points = points[: min(len(points), self.settings.sql_row_limit)]

        if graph_type == "line" and x_axis == "date":
            points = sorted(points, key=lambda p: str(p.get("date", "")))

        variables = []
        for candidate in ("temperature", "salinity", "value", y_axis):
            if candidate in sample and candidate not in variables:
                variables.append(candidate)

        platforms = sorted(
            {str(p.get("platform_id")) for p in points if p.get("platform_id") not in (None, "")}
        )
        date_values = [str(p.get("date")) for p in points if p.get("date") is not None]
        date_range = {
            "min": min(date_values) if date_values else None,
            "max": max(date_values) if date_values else None,
        }

        return {
            "query_type": "analytical",
            "response_format": "json",
            "graph_type": graph_type,
            "x_axis": x_axis,
            "y_axis": y_axis,
            "data_points": points,
            "metadata": {
                "total_records": len(points),
                "platforms": platforms,
                "date_range": date_range,
                "variables": variables,
                "query": query,
                "source": "sql",
            },
            "visualization_config": {
                "title": f"Oceanographic analysis: {query}",
                "x_label": x_axis.replace("_", " ").title(),
                "y_label": y_axis.replace("_", " ").title(),
                "color_by": "platform_id" if len(platforms) > 1 else None,
            },
        }

    def _generate_scientific_fallback(
        self, query: str, data_analysis: Dict[str, Any], docs: List[Dict]
    ) -> str:
        temp_range = data_analysis.get("temperature_range", {})
        sal_range = data_analysis.get("salinity_range", {})
        platforms = data_analysis.get("platforms", [])
        stats = data_analysis.get("statistics", {})
        if "temperature" in query.lower() and temp_range.get("min") != float("inf"):
            avg = stats.get("avg_temperature", (temp_range["min"] + temp_range["max"]) / 2)
            return (
                f"From {len(docs)} retrieved measurements, temperature spans "
                f"{temp_range['min']:.2f}°C to {temp_range['max']:.2f}°C (mean ≈ {avg:.2f}°C) "
                f"across {len(platforms)} platform(s)."
            )
        if "salinity" in query.lower() and sal_range.get("min") != float("inf"):
            avg = stats.get("avg_salinity", (sal_range["min"] + sal_range["max"]) / 2)
            return (
                f"Salinity ranges from {sal_range['min']:.3f} to {sal_range['max']:.3f} "
                f"(mean ≈ {avg:.3f}) over {len(platforms)} platform(s)."
            )
        return (
            f"Retrieved {len(docs)} oceanographic records from {len(platforms)} platform(s). "
            "Refine region, time window, or variable for a sharper answer."
        )

    def generate_natural_answer(
        self,
        user_query: str,
        docs: List[Dict],
        sql_results: Optional[Dict[str, Any]],
        sql_query: Optional[str],
    ) -> str:
        retrieved = "\n---\n".join(d["content"] for d in docs[:12]) if docs else ""
        preview = ""
        if sql_results is not None and sql_results.get("success") and sql_results.get("data"):
            preview = preview_rows(sql_results["data"])
        if self.llm:
            user_msg = answer_user_message(user_query, retrieved, sql_query or "", preview)
            text = self.llm.generate(
                ANSWER_SYSTEM,
                user_msg,
                max_new_tokens=600,
                temperature=0.2,
            )
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) > 40:
                return text
        return self._generate_scientific_fallback(
            user_query, self.analyze_retrieved_data(docs), docs
        )

    async def query(self, user_query: str) -> Dict[str, Any]:
        try:
            docs = self.retrieve_documents(user_query)
            sql_query, features = self.build_deterministic_sql(user_query)
            if not sql_query:
                sql_query = self.generate_sql(user_query)
            sql_results = self.execute_sql(sql_query) if sql_query else {"success": False, "data": []}

            if "platform" in user_query.lower():
                if self.available_platforms is None:
                    self.available_platforms = self.get_available_platforms()
                qp = next((w for w in user_query.split() if w.isdigit()), None)
                if qp and self.available_platforms and qp not in self.available_platforms:
                    avail = ", ".join(self.available_platforms[:12])
                    return {
                        "success": True,
                        "response": (
                            f"Platform {qp} is not in the current database slice. "
                            f"Example IDs: {avail}"
                        ),
                        "query_type": "textual",
                        "response_format": "text",
                        "sql_query": sql_query,
                        "sql_results": sql_results,
                        "retrieved_docs": docs,
                        "retrieved_docs_count": len(docs),
                        "metadata": {"model": self.model_name},
                    }

            merged_docs = docs
            if sql_results and sql_results.get("success") and sql_results.get("data"):
                if not merged_docs:
                    merged_docs = self._rows_to_docs(sql_results["data"])
                elif len(merged_docs) < 3:
                    merged_docs = merged_docs + self._rows_to_docs(sql_results["data"])[:50]

            qtype = "analytical" if features.get("mode") == "visualization" else "textual"
            wants_viz = features.get("mode") == "visualization"

            narrative = self.generate_natural_answer(user_query, docs, sql_results, sql_query)

            if wants_viz and merged_docs:
                json_body = self.generate_json_from_sql(user_query, sql_results, features)
                if not json_body:
                    json_body = self.generate_json_response(
                        user_query, merged_docs, sql_results, spec=features
                    )
                json_body["text_summary"] = narrative
                return {
                    "success": True,
                    "response": json_body,
                    "query": user_query,
                    "query_type": qtype,
                    "response_format": "json",
                    "sql_query": sql_query,
                    "sql_results": sql_results,
                    "retrieved_docs": docs,
                    "retrieved_docs_count": len(docs),
                    "data_analysis": self.analyze_retrieved_data(merged_docs),
                    "metadata": {"model": self.model_name, "system": "advanced_local_rag"},
                }

            return {
                "success": True,
                "response": narrative,
                "query": user_query,
                "query_type": qtype,
                "response_format": "text",
                "sql_query": sql_query,
                "sql_results": sql_results,
                "retrieved_docs": docs,
                "retrieved_docs_count": len(docs),
                "data_analysis": self.analyze_retrieved_data(docs),
                "metadata": {"model": self.model_name, "system": "advanced_local_rag"},
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error processing your query.",
            }

    def approx_document_count(self) -> int:
        if self.collection:
            try:
                return int(self.collection.count())
            except Exception:
                pass
        if self.engine:
            try:
                with self.engine.connect() as c:
                    r = c.execute(text("SELECT COUNT(*) FROM ocean_data"))
                    return int(r.scalar() or 0)
            except Exception:
                pass
        return 0
