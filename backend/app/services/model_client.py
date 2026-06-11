import base64
import json
import mimetypes
import time
from pathlib import Path
from typing import Any

import httpx

from app.config import get_settings
from app.services.context_manager import ContextPackage


def _image_data_url(path: str) -> str:
    file_path = Path(path)
    mime_type = mimetypes.guess_type(file_path.name)[0] or "image/png"
    encoded = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def _safe_json_parse(text: str) -> dict[str, Any]:
    normalized = text.strip()
    if normalized.startswith("```"):
        normalized = normalized.strip("`")
        normalized = normalized.removeprefix("json").strip()
    try:
        parsed = json.loads(normalized)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _normalize_usage(usage: dict[str, Any] | None) -> dict[str, Any]:
    usage = usage or {}
    input_tokens = usage.get("input_tokens") or usage.get("prompt_tokens") or 0
    output_tokens = usage.get("output_tokens") or usage.get("completion_tokens") or 0
    total_tokens = usage.get("total_tokens") or input_tokens + output_tokens
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "image_tokens": usage.get("image_tokens", 0),
        "reasoning_tokens": (usage.get("output_tokens_details") or {}).get("reasoning_tokens", 0),
    }


def _extract_text(raw: dict[str, Any]) -> str:
    text_out = ""
    choices = (raw.get("output") or {}).get("choices") or []
    if choices:
        message = choices[0].get("message") or {}
        content = message.get("content") or []
        if isinstance(content, str):
            return content
        for item in content:
            if isinstance(item, dict) and item.get("text"):
                text_out += item["text"]
    return text_out


class ModelClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def recognize(
        self,
        text: str,
        image_paths: list[str],
        context: ContextPackage | None = None,
    ) -> dict[str, Any]:
        prompt = context.final_prompt if context else self._single_turn_prompt(text)
        context_payload = context.to_log_payload() if context else None

        if not self.settings.dashscope_api_key:
            return self._mock_response(text=text, prompt=prompt, image_paths=image_paths, context_payload=context_payload)

        return await self._call_dashscope(text=text, prompt=prompt, image_paths=image_paths, context_payload=context_payload)

    def _mock_response(
        self,
        text: str,
        prompt: str,
        image_paths: list[str],
        context_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        parsed = {
            "molecular_formula": None,
            "smiles": None,
            "answer": "开发模式占位回答：后端已完成 session 记忆读取、最近消息上下文拼接和单模型问答链路。",
            "reasoning_summary": f"收到文本：{text or '未输入文本'}；收到图片数量：{len(image_paths)}。",
            "confidence": 0.0,
        }
        latency_ms = int((time.perf_counter() - start) * 1000)
        return {
            "text": json.dumps(parsed, ensure_ascii=False),
            "parsed": parsed,
            "raw_response": {"mock": True},
            "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "image_tokens": 0, "reasoning_tokens": 0},
            "latency_ms": latency_ms,
            "error": None,
            "model_name": self.settings.default_model_name,
            "request_payload": {
                "text": text,
                "prompt": prompt,
                "image_count": len(image_paths),
                "context": context_payload,
            },
        }

    async def _call_dashscope(
        self,
        text: str,
        prompt: str,
        image_paths: list[str],
        context_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        start = time.perf_counter()
        content: list[dict[str, str]] = [{"image": _image_data_url(path)} for path in image_paths]
        content.append({"text": prompt})
        payload = {
            "model": self.settings.default_model_name,
            "input": {
                "messages": [{"role": "user", "content": content}],
            },
            "parameters": {
                "enable_thinking": False,
            },
        }

        request_log_payload = {
            "model": payload["model"],
            "text": text,
            "prompt": prompt,
            "image_count": len(image_paths),
            "context": context_payload,
        }

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{self.settings.dashscope_base_url}/services/aigc/multimodal-generation/generation",
                    headers={
                        "Authorization": f"Bearer {self.settings.dashscope_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                raw = response.json()
        except httpx.HTTPStatusError as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {
                "text": "",
                "parsed": {},
                "raw_response": {"status_code": exc.response.status_code, "body": exc.response.text},
                "usage": {},
                "latency_ms": latency_ms,
                "error": f"DashScope HTTP {exc.response.status_code}: {exc.response.text}",
                "model_name": self.settings.default_model_name,
                "request_payload": request_log_payload,
            }
        except Exception as exc:
            latency_ms = int((time.perf_counter() - start) * 1000)
            return {
                "text": "",
                "parsed": {},
                "raw_response": {},
                "usage": {},
                "latency_ms": latency_ms,
                "error": str(exc),
                "model_name": self.settings.default_model_name,
                "request_payload": request_log_payload,
            }

        text_out = _extract_text(raw)
        usage = _normalize_usage(raw.get("usage") or {})
        parsed = _safe_json_parse(text_out)
        latency_ms = int((time.perf_counter() - start) * 1000)
        return {
            "text": text_out,
            "parsed": parsed,
            "raw_response": raw,
            "usage": usage,
            "latency_ms": latency_ms,
            "error": None,
            "model_name": self.settings.default_model_name,
            "request_payload": request_log_payload,
        }

    def _single_turn_prompt(self, text: str) -> str:
        return (
            "你是一个化学分子结构识别助手。请根据用户文本和图片识别化学结构。"
            "如果能识别分子式，请给出 molecular_formula；如果能识别 SMILES，请给出 smiles。"
            "请只输出 JSON，字段包括 molecular_formula, smiles, answer, reasoning_summary, confidence。\n\n"
            f"用户问题：{text or '请识别图片中的化学结构，并给出可能的分子式、SMILES 和简要依据。'}"
        )
