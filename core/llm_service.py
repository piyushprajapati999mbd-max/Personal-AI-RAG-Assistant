"""Google Gemini LLM service using the official google-genai SDK."""

from typing import Dict, List

from google import genai
from google.genai import types

from config.settings import settings
from utils.exceptions import LLMServiceError
from utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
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
        api_key = (settings.gemini_api_key or "").strip()
        if not api_key:
            raise LLMServiceError(
                "GEMINI_API_KEY is missing. Please add it to .env or Streamlit Secrets."
            )
        if api_key.startswith("AQ."):
            raise LLMServiceError(
                "Detected a Vertex AI 'AQ.' key. Please use a standard Gemini API key "
                "('AIza...') from Google AI Studio or Google Cloud Generative Language API."
            )

        self.client = genai.Client(api_key=api_key)
        configured_model = (settings.gemini_model or "").strip()
        self.model_name = configured_model or DEFAULT_GEMINI_MODEL

    def rewrite_query_for_search(self, question: str) -> str:
        """Convert Hinglish/Hindi queries into clean English for accurate FAISS retrieval."""
        prompt = (
            "Convert the following user question into a concise, clear English search query "
            "for retrieving relevant passages from English study notes or PDF documents. "
            "If it is already in English, return it unchanged. Return ONLY the English query.\n\n"
            f"Question: {question}"
        )
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.0),
            )
            english_query = (response.text or "").strip()
            return english_query if english_query else question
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
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.2,
                ),
            )
            answer = (response.text or "").strip()
            if not answer:
                raise LLMServiceError("Gemini returned an empty response.")
            return answer
        except LLMServiceError:
            raise
        except Exception as exc:
            raise LLMServiceError(f"Gemini API request failed: {exc}") from exc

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
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=GENERAL_SYSTEM_INSTRUCTION,
                    temperature=0.4,
                ),
            )
            answer = (response.text or "").strip()
            if not answer:
                raise LLMServiceError("Gemini returned an empty response.")
            return answer
        except LLMServiceError:
            raise
        except Exception as exc:
            raise LLMServiceError(f"Gemini API request failed: {exc}") from exc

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