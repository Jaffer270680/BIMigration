"""Generates Power BI Report JSON layout from NormalisedIR visual definitions."""
import uuid


class ReportGenerator:
    def generate(self, asset_name: str, visuals: list, filters: list, theme: dict, pages: list) -> dict:
        report_pages = []
        for i, page_def in enumerate(pages or [{"name": "Page 1"}]):
            page_visuals = [v for v in visuals if v.get("page_index", 0) == i]
            if not page_visuals and i == 0:
                page_visuals = visuals

            report_pages.append({
                "name": page_def.get("name", f"Page {i + 1}"),
                "displayName": page_def.get("name", f"Page {i + 1}"),
                "width": 1280,
                "height": 720,
                "visualContainers": [self._visual_container(v) for v in page_visuals],
                "filters": self._map_filters(filters),
            })

        return {
            "id": str(uuid.uuid4()),
            "reportId": str(uuid.uuid4()),
            "name": asset_name,
            "theme": theme or {"name": "Default"},
            "sections": report_pages,
            "config": {
                "version": "5.47",
                "themeCollection": {"baseTheme": {"name": "Default"}},
            },
        }

    def _visual_container(self, visual: dict) -> dict:
        return {
            "id": str(uuid.uuid4()),
            "position": {
                "x": visual.get("x", 0),
                "y": visual.get("y", 0),
                "z": visual.get("z", 0),
                "width": visual.get("width", 300),
                "height": visual.get("height", 200),
            },
            "config": {
                "singleVisual": {
                    "visualType": visual.get("pbi_visual_type", "tableEx"),
                    "projections": self._build_projections(visual),
                    "prototypeQuery": {
                        "Select": [
                            {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}, "Name": col}
                            for col in visual.get("fields", [])
                        ]
                    },
                }
            },
        }

    def _build_projections(self, visual: dict) -> dict:
        fields = visual.get("fields", [])
        if not fields:
            return {}
        return {
            "Category": [{"queryRef": f} for f in fields[:1]],
            "Y": [{"queryRef": f} for f in fields[1:2]],
        }

    def _map_filters(self, filters: list) -> list:
        result = []
        for f in filters:
            result.append({
                "type": "BasicFilter",
                "level": f.get("level", "ReportLevel"),
                "condition": f.get("expression", ""),
            })
        return result
