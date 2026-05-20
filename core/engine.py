# generic_agent_v2/core/engine.py
# (Please paste the code here)
import json
import uuid
import hashlib
from typing import AsyncGenerator
from core.events import AgentEvent
from core.registry import ToolRegistry
from core.memory import MemoryEngine


class TaskMonitor:
    def __init__(self, base_max_turns=15):
        self.max_turns = base_max_turns
        self.history_hashes = []
        self.consecutive_errors = 0
        self.has_asked_user = False

    def record_action(self, tool_calls):
        if not tool_calls: return
        action_hash = hashlib.md5(
            "".join([f"{tc['name']}:{tc['arguments']}" for tc in tool_calls]).encode()).hexdigest()
        self.history_hashes.append(action_hash)

    def is_in_rabbit_hole(self) -> bool:
        return len(self.history_hashes) >= 3 and self.history_hashes[-1] == self.history_hashes[-2] == \
            self.history_hashes[-3]

    def evaluate_extension(self, current_turn: int) -> tuple[bool, str]:
        if self.is_in_rabbit_hole() and not self.has_asked_user:
            self.has_asked_user = True
            return True, "⛔ [系统干预]: 监测到你连续 3 轮执行了完全相同的错误动作，已陷入死胡同！绝对禁止再次尝试该方案。请换方案或用 `ask_user` 求助！"
        if self.consecutive_errors >= 4 and not self.has_asked_user:
            self.has_asked_user = True
            return True, "⛔ [系统干预]: 连续 4 轮工具报错！请停止盲目尝试，改用其他工具或询问用户！"
        if current_turn == self.max_turns - 1 and not self.is_in_rabbit_hole() and self.consecutive_errors < 3:
            self.max_turns += 10
            return True, f"⏳ [系统提示]: 执行耗时较长。系统已额外延长 10 轮算力。请加快进度。"
        if current_turn >= 40:
            return False, "❌ [致命错误]: 达到系统绝对最大算力限制 (40 轮)。任务强制终止。"
        return False, ""


async def run_agent_loop(
        messages: list, llm_client, registry: ToolRegistry, memory: MemoryEngine, base_max_turns: int = 15
) -> AsyncGenerator[AgentEvent, None]:
    monitor = TaskMonitor(base_max_turns)
    turn = 0

    while turn < monitor.max_turns:
        turn += 1
        yield AgentEvent(type="text", content=f"\n\n**[Turn {turn}/{monitor.max_turns}] 思考中...**\n")

        response_text, tool_calls_this_turn = "", []

        async for chunk in llm_client.stream_chat(messages, tools=registry.get_all_schemas()):
            if chunk["type"] == "text":
                response_text += chunk["delta"]
                yield AgentEvent(type="text", content=chunk["delta"])
            elif chunk["type"] == "tool_call":
                tool_calls_this_turn.append(chunk)
            elif chunk["type"] == "error":
                yield AgentEvent(type="error", content=f"\n{chunk['delta']}")
                return

        # 记录大模型想法和意图
        assistant_msg = {"role": "assistant", "content": response_text if response_text else ""}
        if tool_calls_this_turn:
            assistant_msg["tool_calls"] = [{"id": tc["id"], "type": "function", "function": {"name": tc["name"],
                                                                                             "arguments": json.dumps(
                                                                                                 tc["arguments"],
                                                                                                 ensure_ascii=False)}}
                                           for tc in tool_calls_this_turn]
        messages.append(assistant_msg)

        if not tool_calls_this_turn:
            yield AgentEvent(type="finish", content="\n✅ 任务完成")
            break

        monitor.record_action(tool_calls_this_turn)
        context = {"memory": memory, "cwd": "./workspace"}
        has_error_this_turn = False

        for tc in tool_calls_this_turn:
            tool_name, tool_args_raw = tc["name"], tc["arguments"]
            yield AgentEvent(type="tool_start", tool_name=tool_name, tool_args=tool_args_raw)

            result = await registry.execute_tool(tool_name, tool_args_raw, context)
            result_str = json.dumps(result, ensure_ascii=False) if isinstance(result, (dict, list)) else str(result)

            if "❌" in result_str or "Error" in result_str: has_error_this_turn = True
            if not result_str.strip(): result_str = "✅ 执行完毕，无内容输出。"

            # 智能截断保护上下文
            if len(result_str) > 4000:
                result_str = result_str[
                             :2000] + f"\n\n...[内容截断，省略 {len(result_str) - 4000} 字]...\n\n" + result_str[-2000:]

            yield AgentEvent(type="tool_result", tool_name=tool_name, content=result_str[:150] + "...")
            messages.append({"role": "tool", "tool_call_id": tc["id"], "content": result_str})

        monitor.consecutive_errors = monitor.consecutive_errors + 1 if has_error_this_turn else 0
        should_inject, intervention_msg = monitor.evaluate_extension(turn)

        if should_inject:
            if "❌" in intervention_msg:
                yield AgentEvent(type="error", content=f"\n{intervention_msg}")
                messages.append({"role": "system", "content": intervention_msg})
                break
            else:
                yield AgentEvent(type="error", content=f"\n{intervention_msg}")
                messages.append({"role": "system", "content": intervention_msg})

    if turn >= monitor.max_turns and not intervention_msg.startswith("❌"):
        pause_msg = f"⏳ [系统提示]: 达到最大轮数限制 ({monitor.max_turns} 轮)，已暂停。请输入'继续'指令。"
        yield AgentEvent(type="error", content=f"\n{pause_msg}")
        messages.append({"role": "system", "content": pause_msg})