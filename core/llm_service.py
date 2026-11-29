"""LLM service with Gemini primary and free Groq fallback."""

import os
from typing import Dict, List
from urllib import error, request
import json

from google import genai
from google.genai import types

from config.settings import settings
from utils.exceptions import LLMServiceError
from utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
NOT_FOUND_MESSAGE = "I could not find the answer to that question in the uploaded documents."

SYSTEM_INSTRUCTION = f"""You are a precise Document Intelligence Assistant.
Your ONLY job is to answer the user's question using the provided DOCUMENT CONTEXT.

STRICT RULES:
1. Base your answer strictly on the provided DOCUMENT CONTEXT. Do NOT use outside knowledge or guess.
2. If the answer is not explicitly supported by the DOCUMENT CONTEXT, reply ONLY with:
   "{NOT_FOUND_MESSAGE}"
3. Be clear, well-structured, and concise. Use bullet points when listing multiple facts.
4. Do not invent citations; the application displays source PDF names and page numbers separately.
5. Language Rule: Always match the user's language and script.
- If the user asks in Hinglish, answer in clear, natural Hinglish.
  - If the user asks in Hindi (Devanagari), answer in Hindi.
  - If the user asks in English, answer in English.
  - Keep technical terms, code, and exact names from the document as-is.
"""

GENERAL_SYSTEM_INSTRUCTION = """You are a helpful, accurate, and concise AI Assistant.
Answer the user's general knowledge, coding, or study questions clearly using structured formatting and bullet points where helpful.

Language Rule: Always match the user's language and script.
- If the user asks in Hinglish, answer in clear, natural Hinglish.
- If the user asks in Hindi (Devanagari), answer in Hindi.
- If the user asks in English, answer in English.
"""


class GeminiLLMService:
    """Handles query rewriting, grounded RAG answers, and general AI answers."""

    def __init__(self) -> None:
        self.gemini_api_key = (settings.gemini_api_key or "").strip()
        self.model_name = (settings.gemini_model or "").strip() or DEFAULT_GEMINI_MODEL
        self.groq_api_key = (
            os.getenv("GROQ_API_KEY") or getattr(settings, "groq_api_key", "") or ""
        ).strip()

        self.gemini_client = None
        if self.gemini_api_key and not self.gemini_api_key.startswith("AQ."):
            self.gemini_client = genai.Client(api_key=self.gemini_api_key)

    def _call_groq(self, prompt: str, system_prompt: str, temperature: float) -> str:
        if not self.groq_api_key:
            raise LLMServiceError(
                "Gemini key is not a standard Gemini key ('AQ.' Vertex keys require billing), "
                "and GROQ_API_KEY is not set. Add a free GROQ_API_KEY in Secrets/.env to run free."
            )

        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {
            "model": DEFAULT_GROQ_MODEL,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        }
        req = request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if not content:
                    raise LLMServiceError("Groq returned an empty response.")
                return content
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise LLMServiceError(f"Groq API error ({exc.code}): {body}") from exc
        except LLMServiceError:
            raise
        except Exception as exc:
            raise LLMServiceError(f"Groq API request failed: {exc}") from exc

    def _complete(self, prompt: str, system_prompt: str, temperature: float) -> str:
        if self.gemini_client is not None:
            try:
                response = self.gemini_client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=temperature,
                    ),
                )
                text = (response.text or "").strip()
                if text:
                    return text
            except Exception as exc:
                logger.warning("Gemini request failed, trying Groq fallback: %s", exc)
                if not self.groq_api_key:
                    raise LLMServiceError(f"Gemini API request failed: {exc}") from exc

        return self._call_groq(prompt=prompt, system_prompt=system_prompt, temperature=temperature)

    def rewrite_query_for_search(self, question: str) -> str:
        """Convert Hinglish/Hindi queries into clean English for accurate FAISS retrieval."""
        prompt = (
            "Convert the following user question into a concise, clear English search query "
            "for retrieving relevant passages from English study notes or PDF documents. "
            "If it is already in English, return it unchanged. Return ONLY the English query.\n\n"
            f"Question: {question}"
        )
        try:
            rewritten = self._complete(
                prompt=prompt,
                system_prompt="You convert search queries into concise English. Output only the query.",
                temperature=0.0,
            ).strip()
            return rewritten if rewritten else question
        except Exception as exc:
            logger.warning("Query translation failed, using original query: %s", exc)
            return question

    def generate_answer(
        self,
        question: str,
        context: str,
        chat_history: List[Dict[str, str]],
    ) -> str:
        """Generate a strictly grounded answer using retrieved document context."""
        history_block = self._format_chat_history(chat_history)
        prompt = (
            f"RECENT CONVERSATION:\n{history_block}\n\n"
            f"DOCUMENT CONTEXT:\n{context}\n\n"
            f"USER QUESTION:\n{question}\n\nANSWER:"
        )
        return self._complete(
            prompt=prompt,
            system_prompt=SYSTEM_INSTRUCTION,
            temperature=0.2,
        )

    def generate_general_answer(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
    ) -> str:
        """Generate a general AI answer when no PDF match is found or no PDF is uploaded."""
        history_block = self._format_chat_history(chat_history)
        prompt = (
            f"RECENT CONVERSATION:\n{history_block}\n\n"
            f"USER QUESTION:\n{question}\n\nANSWER:"
        )
        return self._complete(
            prompt=prompt,
            system_prompt=GENERAL_SYSTEM_INSTRUCTION,
            temperature=0.4,
        )

    @staticmethod
    def _format_chat_history(
        chat_history: List[Dict[str, str]], max_turns: int = 6
    ) -> str:
        if not chat_history:
            return "No prior conversation."
        lines = []
        for msg in chat_history[-max_turns:]:
            role = "User" if msg.get("role") == "user" else "Assistant"
            content = msg.get("content", "").strip()
            if content:
                lines.append(f"{role}: {content}")
        return "\n".join(lines) if lines else "No prior conversation."