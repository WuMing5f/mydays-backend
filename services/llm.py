"""DeepSeek LLM 客户端"""
import httpx
import json
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL


async def ask_llm(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 4096,
    json_mode: bool = False,
) -> dict:
    """调用 DeepSeek，返回 {content, tokens_used, error}"""
    if not DEEPSEEK_API_KEY:
        return {"content": "", "tokens_used": 0, "error": "DEEPSEEK_API_KEY 未设置"}

    body = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{DEEPSEEK_BASE_URL}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=body,
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "content": data["choices"][0]["message"]["content"],
                "tokens_used": data.get("usage", {}).get("total_tokens", 0),
                "model": data.get("model", ""),
            }
    except Exception as e:
        return {"content": "", "tokens_used": 0, "error": str(e)[:500]}


async def ask_llm_json(system_prompt: str, user_prompt: str, **kwargs) -> dict:
    """调用 LLM 并解析 JSON 返回"""
    result = await ask_llm(system_prompt, user_prompt, json_mode=True, **kwargs)
    content = result.get("content", "")
    if content:
        try:
            parsed = json.loads(content)
            result["parsed"] = parsed
        except json.JSONDecodeError:
            result["parsed"] = None
            result["parse_error"] = True
    return result
