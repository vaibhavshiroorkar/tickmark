"""Model errors turned into HTTP errors the UI can explain."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from google.genai.errors import APIError
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError

from tickmark.answer.rag import LLMOutputError

log = logging.getLogger(__name__)


def _gemini_error(_: Request, e: Exception) -> JSONResponse:
    # LangChain wraps the SDK's APIError, so the status code is on __cause__.
    sdk = e if isinstance(e, APIError) else e.__cause__
    code = sdk.code if isinstance(sdk, APIError) else None
    log.warning("Gemini API error %s: %s", code, e)
    if code == 429:
        return JSONResponse({"detail": "Gemini quota reached. The free tier allows 5 "
                                       "requests a minute: wait a minute and try again. "
                                       "If it persists, the daily quota is used up."}, 429)
    if code in (500, 503):
        return JSONResponse({"detail": "Gemini is overloaded. Try again shortly."}, 503)
    return JSONResponse({"detail": f"Gemini API error {code or 'unknown'}."}, 502)


def _bad_llm_output(_: Request, e: LLMOutputError) -> JSONResponse:
    log.warning("Unusable model output: %s", e)
    return JSONResponse({"detail": "The model returned an unusable answer. Try again."}, 502)


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ChatGoogleGenerativeAIError, _gemini_error)
    app.add_exception_handler(APIError, _gemini_error)
    app.add_exception_handler(LLMOutputError, _bad_llm_output)
