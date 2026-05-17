"""Tableau REST API + TSC connector.

Enumerates workbooks, extracts TDS/TWBX metadata, and maps VizQL
definitions to the NormalisedIR format.
"""
import tableauserverclient as TSC
from typing import Any


class TableauConnector:
    def __init__(self, credentials: dict):
        self.server_url = credentials.get("server_url", "")
        self.token_name = credentials.get("token_name", "")
        self.token_value = credentials.get("token_value", "")
        self.site_id = credentials.get("site_id", "")
        self._server: TSC.Server | None = None

    async def discover_assets(self) -> list[dict]:
        tableau_auth = TSC.PersonalAccessTokenAuth(
            self.token_name, self.token_value, site_id=self.site_id
        )
        server = TSC.Server(self.server_url, use_server_version=True)

        assets = []
        with server.auth.sign_in(tableau_auth):
            all_workbooks, _ = server.workbooks.get()
            for wb in all_workbooks:
                server.workbooks.populate_views(wb)
                server.workbooks.populate_connections(wb)

                visual_types = list({v.content_url.split("/")[-1] for v in wb.views})
                data_sources = [c.server_address or c.datasource_name for c in wb.connections]

                assets.append({
                    "id": wb.id,
                    "name": wb.name,
                    "type": "dashboard" if len(wb.views) > 1 else "report",
                    "owner": wb.owner_id,
                    "last_modified": wb.updated_at.isoformat() if wb.updated_at else "",
                    "data_sources": data_sources,
                    "calculated_fields": self._extract_calculated_fields(wb),
                    "visualisation_types": visual_types or ["bar_chart"],
                    "tables": [],
                    "columns": [],
                    "filters": [],
                    "measures": [],
                    "set_analysis": [],
                    "lod_expressions": [],
                })
        return assets

    def _extract_calculated_fields(self, workbook) -> list[dict]:
        """Extract calculated field metadata from workbook TWBX XML if available."""
        try:
            import zipfile
            import xml.etree.ElementTree as ET
            import tempfile, os

            if not hasattr(workbook, "_file_path") or not workbook._file_path:
                return []

            with zipfile.ZipFile(workbook._file_path) as zf:
                twb_files = [n for n in zf.namelist() if n.endswith(".twb")]
                if not twb_files:
                    return []
                with zf.open(twb_files[0]) as f:
                    tree = ET.parse(f)
                    root = tree.getroot()

            return [
                {
                    "name": col.get("caption", col.get("name", "")),
                    "expression": col.findtext("calculation[@class='tableau']", ""),
                    "datatype": col.get("datatype", "string"),
                }
                for col in root.findall(".//column[@calculation]")
            ]
        except Exception:
            return []
