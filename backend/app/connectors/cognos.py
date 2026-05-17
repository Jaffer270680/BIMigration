"""IBM Cognos REST API v1 connector.

Enumerates reports and dashboards, extracts QuerySubject/QueryItem definitions
and report XML specifications.
"""
import httpx
import xml.etree.ElementTree as ET
from typing import Any


class CognosConnector:
    def __init__(self, credentials: dict):
        self.base_url = credentials.get("url", "").rstrip("/")
        self.username = credentials.get("username", "")
        self.password = credentials.get("password", "")
        self.namespace = credentials.get("namespace", "LDAP")
        self._session_token: str | None = None

    async def _authenticate(self) -> str:
        async with httpx.AsyncClient() as client:
            resp = await client.put(
                f"{self.base_url}/bi/v1/disp/rds/sessionOutput/conversationID",
                json={
                    "parameters": [
                        {"name": "CAMUsername", "value": self.username},
                        {"name": "CAMPassword", "value": self.password},
                        {"name": "CAMNamespace", "value": self.namespace},
                    ]
                },
            )
            resp.raise_for_status()
            return resp.headers.get("Set-Cookie", "")

    async def discover_assets(self) -> list[dict]:
        cookie = await self._authenticate()
        headers = {"Cookie": cookie, "Content-Type": "application/json"}

        async with httpx.AsyncClient(headers=headers) as client:
            resp = await client.get(
                f"{self.base_url}/bi/v1/disp/rds/reportData/report",
                params={"fmt": "HTMLFragment"},
            )
            resp.raise_for_status()
            reports_data = resp.json()

        assets = []
        for item in reports_data.get("data", []):
            spec = await self._get_report_spec(item["id"], headers)
            assets.append({
                "id": item["id"],
                "name": item.get("defaultName", ""),
                "type": item.get("type", "report").lower(),
                "owner": item.get("owner", ""),
                "last_modified": item.get("modificationTime", ""),
                "data_sources": self._extract_data_sources(spec),
                "calculated_fields": self._extract_expressions(spec),
                "visualisation_types": self._extract_visual_types(spec),
                "tables": self._extract_query_subjects(spec),
                "columns": self._extract_query_items(spec),
                "filters": self._extract_filters(spec),
                "measures": [],
                "set_analysis": [],
            })
        return assets

    async def _get_report_spec(self, report_id: str, headers: dict) -> ET.Element | None:
        async with httpx.AsyncClient(headers=headers) as client:
            try:
                resp = await client.get(
                    f"{self.base_url}/bi/v1/disp/rds/reportData/report/{report_id}",
                    params={"fmt": "XML"},
                )
                return ET.fromstring(resp.text)
            except Exception:
                return None

    def _extract_data_sources(self, spec: ET.Element | None) -> list[str]:
        if spec is None:
            return []
        return [ds.get("name", "") for ds in spec.findall(".//dataSource")]

    def _extract_expressions(self, spec: ET.Element | None) -> list[dict]:
        if spec is None:
            return []
        return [
            {"name": calc.get("name", ""), "expression": calc.findtext("expression", "")}
            for calc in spec.findall(".//calculatedMember")
        ]

    def _extract_visual_types(self, spec: ET.Element | None) -> list[str]:
        if spec is None:
            return []
        return list({chart.get("type", "table") for chart in spec.findall(".//chart")})

    def _extract_query_subjects(self, spec: ET.Element | None) -> list[dict]:
        if spec is None:
            return []
        return [{"name": qs.get("name", "")} for qs in spec.findall(".//querySubject")]

    def _extract_query_items(self, spec: ET.Element | None) -> list[dict]:
        if spec is None:
            return []
        return [
            {"name": qi.get("name", ""), "expression": qi.findtext("expression", "")}
            for qi in spec.findall(".//queryItem")
        ]

    def _extract_filters(self, spec: ET.Element | None) -> list[dict]:
        if spec is None:
            return []
        return [{"expression": f.findtext("filterExpression", "")} for f in spec.findall(".//detailFilter")]
