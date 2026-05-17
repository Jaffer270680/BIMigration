"""Power BI REST API client with Azure AD authentication."""
import httpx
from msal import ConfidentialClientApplication
from app.config import settings


class PowerBIClient:
    _SCOPES = ["https://analysis.windows.net/powerbi/api/.default"]
    _BASE = settings.powerbi_api_url

    def __init__(self):
        self._msal = ConfidentialClientApplication(
            client_id=settings.azure_client_id,
            client_credential=settings.azure_client_secret,
            authority=f"https://login.microsoftonline.com/{settings.azure_tenant_id}",
        )
        self._token: str | None = None

    def _get_token(self) -> str:
        result = self._msal.acquire_token_for_client(scopes=self._SCOPES)
        if "access_token" not in result:
            raise RuntimeError(f"Power BI auth failed: {result.get('error_description')}")
        return result["access_token"]

    def _headers(self) -> dict:
        if not self._token:
            self._token = self._get_token()
        return {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}

    async def validate_dax(self, dax_measures: list[dict]) -> list[dict]:
        errors = []
        async with httpx.AsyncClient(headers=self._headers()) as client:
            for measure in dax_measures:
                resp = await client.post(
                    f"{self._BASE}/datasets/validateExpression",
                    json={"expression": measure.get("dax", "")},
                )
                if resp.status_code != 200:
                    errors.append({
                        "name": measure.get("name"),
                        "expression": measure.get("dax"),
                        "message": resp.json().get("error", {}).get("message", "Validation failed"),
                    })
        return errors

    async def upload_pbix(self, workspace_id: str, pbix_path: str, name: str, publish_mode: str) -> dict:
        async with httpx.AsyncClient(timeout=120) as client:
            with open(pbix_path, "rb") as f:
                files = {"file": (f"{name}.pbix", f, "application/octet-stream")}
                resp = await client.post(
                    f"{self._BASE}/groups/{workspace_id}/imports",
                    headers={"Authorization": self._headers()["Authorization"]},
                    files=files,
                    params={"datasetDisplayName": name, "nameConflict": publish_mode},
                )
        if resp.status_code not in (200, 202):
            raise RuntimeError(f"Upload failed: {resp.text}")

        import_id = resp.json().get("id", "")
        report_url = f"https://app.powerbi.com/groups/{workspace_id}/reports/{import_id}"
        return {
            "import_id": import_id,
            "report_id": import_id,
            "dataset_id": import_id,
            "publish_url": report_url,
            "refresh_status": "pending",
        }

    async def configure_datasources(self, dataset_id: str) -> None:
        async with httpx.AsyncClient(headers=self._headers()) as client:
            await client.patch(
                f"{self._BASE}/datasets/{dataset_id}/datasources",
                json={},
            )

    async def trigger_refresh(self, dataset_id: str) -> None:
        async with httpx.AsyncClient(headers=self._headers()) as client:
            await client.post(f"{self._BASE}/datasets/{dataset_id}/refreshes", json={})
