"""QlikSense Engine API connector.

Enumerates apps, sheets, and hypercubes via WebSocket using the Engine API.
"""
import json
import asyncio
from typing import Any
import websockets


class QlikSenseConnector:
    def __init__(self, credentials: dict):
        self.url = credentials.get("url", "")
        self.api_key = credentials.get("api_key", "")
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        self._msg_id = 0

    async def discover_assets(self) -> list[dict]:
        apps = await self._get_apps()
        assets = []
        for app in apps:
            details = await self._get_app_details(app["id"])
            assets.append({
                "id": app["id"],
                "name": app["name"],
                "type": "dashboard" if details.get("sheet_count", 0) > 1 else "report",
                "owner": app.get("owner", {}).get("userId", ""),
                "last_modified": app.get("lastReloadTime", ""),
                "data_sources": details.get("data_sources", []),
                "calculated_fields": details.get("expressions", []),
                "visualisation_types": details.get("chart_types", []),
                "tables": details.get("tables", []),
                "columns": details.get("columns", []),
                "measures": details.get("measures", []),
                "set_analysis": details.get("set_analysis", []),
                "filters": details.get("filters", []),
            })
        return assets

    async def _get_apps(self) -> list[dict]:
        import httpx
        async with httpx.AsyncClient(headers=self.headers, verify=False) as client:
            resp = await client.get(f"{self.url}/api/v1/apps")
            resp.raise_for_status()
            return resp.json().get("data", [])

    async def _get_app_details(self, app_id: str) -> dict:
        """Connect via Engine API WebSocket to extract sheet/hypercube details."""
        ws_url = self.url.replace("https://", "wss://").replace("http://", "ws://")
        ws_url = f"{ws_url}/app/{app_id}"

        try:
            async with websockets.connect(
                ws_url,
                extra_headers={"Authorization": f"Bearer {self.api_key}"},
                ssl=None,
            ) as ws:
                await self._rpc(ws, "OpenDoc", [app_id])
                sheets = await self._rpc(ws, "GetSheetList", [])
                expressions = await self._rpc(ws, "GetVariableList", [])
                dimensions = await self._rpc(ws, "GetDimensionList", [])
                measures = await self._rpc(ws, "GetMeasureList", [])

                chart_types = set()
                for sheet in sheets.get("qItems", []):
                    for cell in sheet.get("qData", {}).get("cells", []):
                        chart_types.add(cell.get("type", "unknown"))

                return {
                    "sheet_count": len(sheets.get("qItems", [])),
                    "data_sources": [],
                    "expressions": [
                        {"name": e["qData"]["qName"], "expression": e["qData"]["qDefinition"]}
                        for e in expressions.get("qItems", [])
                    ],
                    "chart_types": list(chart_types),
                    "measures": [
                        {"name": m["qData"]["qLabel"], "expression": m["qData"]["qDefinition"]}
                        for m in measures.get("qItems", [])
                    ],
                    "tables": [],
                    "columns": [],
                    "filters": [],
                    "set_analysis": [],
                }
        except Exception:
            return {"sheet_count": 0, "data_sources": [], "expressions": [], "chart_types": [], "measures": [], "tables": [], "columns": [], "filters": [], "set_analysis": []}

    async def _rpc(self, ws, method: str, params: list) -> dict:
        self._msg_id += 1
        msg = {"jsonrpc": "2.0", "id": self._msg_id, "method": method, "handle": 1, "params": params}
        await ws.send(json.dumps(msg))
        response = await asyncio.wait_for(ws.recv(), timeout=30)
        return json.loads(response).get("result", {})
