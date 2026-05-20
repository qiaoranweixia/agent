# generic_agent_v2/core/llm_client.py
# (Please paste the code here)
import json
import uuid
import asyncio
from openai import AsyncOpenAI
from typing import AsyncGenerator, Dict, Any


class OpenAILLMClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    async def stream_chat(self, messages: list, tools: list = None) -> AsyncGenerator[Dict[str, Any], None]:
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools if tools else None,
                stream=True
            )
            tool_call_buffer = {}

            async for chunk in response:
                if not chunk.choices: continue
                delta = chunk.choices[0].delta

                if delta.content:
                    yield {"type": "text", "delta": delta.content}

                if delta.tool_calls:
                    for tc in delta.tool_calls:
                        idx = tc.index
                        if idx not in tool_call_buffer:
                            # 填补部分模型（如Ollama）漏传ID的Bug
                            safe_id = tc.id if tc.id else f"call_{uuid.uuid4().hex[:12]}"
                            safe_name = tc.function.name if tc.function.name else "unknown_tool"
                            tool_call_buffer[idx] = {"id": safe_id, "name": safe_name, "arguments": ""}
                        if tc.function.arguments:
                            tool_call_buffer[idx]["arguments"] += tc.function.arguments

            for tc in tool_call_buffer.values():
                try:
                    args_dict = json.loads(tc["arguments"])
                    yield {"type": "tool_call", "id": tc["id"], "name": tc["name"], "arguments": args_dict}
                except json.JSONDecodeError:
                    yield {"type": "error", "delta": f"工具参数 JSON 解析失败: {tc['arguments']}"}

        except Exception as e:
            yield {"type": "error", "delta": f"LLM API 请求异常: {str(e)}"}