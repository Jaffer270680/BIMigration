"""Gemini LLM client with structured output, retry logic, and token tracking."""
import json
import time
from typing import Any
import google.auth
from google.oauth2 import service_account
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel
from app.config import settings


def _build_credentials():
    return service_account.Credentials.from_service_account_file(
        settings.google_application_credentials,
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )


class GeminiClient:
    def __init__(self, use_flash: bool = False):
        model_id = settings.gemini_flash_model if use_flash else settings.gemini_model
        self._llm = ChatGoogleGenerativeAI(
            model=model_id,
            credentials=_build_credentials(),
            temperature=0.1,
            max_retries=3,
        )
        self._parser = JsonOutputParser()
        self.total_tokens = 0

    async def _invoke(self, prompt: str, system: str = "") -> dict:
        messages = []
        if system:
            messages.append(("system", system))
        messages.append(("human", prompt))

        template = ChatPromptTemplate.from_messages(messages)
        chain = template | self._llm | self._parser

        start = time.monotonic()
        result = await chain.ainvoke({})
        elapsed = time.monotonic() - start

        return result if isinstance(result, dict) else {"result": result}

    async def classify(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system="You are a BI migration classifier. Return JSON with key 'category'.",
        )

    async def resolve_expression(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system="You are a BI formula analyst. Return JSON with key 'natural_language'.",
        )

    async def translate_to_dax(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system=(
                "You are a Power BI DAX expert. "
                "Return JSON with keys: 'dax', 'table', 'format_string'."
            ),
        )

    async def generate_m_query(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system="You are a Power Query M expert. Return JSON with keys: 'm_script', 'connection_type'.",
        )

    async def fix_dax(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system="You are a DAX debugger. Return JSON with key 'corrected_dax'.",
        )

    async def fix_schema(self, prompt: str) -> dict:
        return await self._invoke(
            prompt,
            system="You are a schema mapper. Return JSON with key 'remapped_columns'.",
        )

    async def generate_summary_narrative(self, summary_data: dict) -> str:
        prompt = f"Generate a concise executive summary for this BI migration report:\n{json.dumps(summary_data, indent=2)}"
        result = await self._invoke(prompt, system="You are a BI migration consultant writing an executive summary.")
        return result.get("summary", "")
