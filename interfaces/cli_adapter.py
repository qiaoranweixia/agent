# generic_agent_v2/interfaces/cli_adapter.py
# (Please paste the code here)
# generic_agent_v2/interfaces/cli_adapter.py
import asyncio
from core.engine import run_agent_loop


class CLIAdapter:
    def __init__(self, llm_client, registry, memory):
        self.llm_client = llm_client
        self.registry = registry
        self.memory = memory
        self.messages = [{"role": "system", "content": self.memory.build_system_prompt()}]

    def _trim_history_if_needed(self, max_history=30):
        if len(self.messages) > max_history:
            cut_idx = 1
            for i in range(len(self.messages) - 15, 1, -1):
                if self.messages[i]["role"] == "user":
                    cut_idx = i
                    break
            self.messages = [self.messages[0]] + self.messages[cut_idx:]

    async def start(self):
        print("🤖 Generic Agent V2 [CLI Mode] (输入 'exit' 退出)\n" + "=" * 50)
        while True:
            self.messages[0]["content"] = self.memory.build_system_prompt()
            query = input("\n👤 User: ")
            if query.lower() in ['exit', 'quit']: break
            self.messages.append({"role": "user", "content": query})
            self._trim_history_if_needed()

            print("\n🤖 Agent: ", end="")
            async for event in run_agent_loop(self.messages, self.llm_client, self.registry, self.memory):
                if event.type == "text":
                    print(event.content, end="", flush=True)
                elif event.type == "tool_start":
                    print(f"\n  [⚙️ 调用工具: {event.tool_name} | 参数: {event.tool_args}]", end="", flush=True)
                elif event.type == "tool_result":
                    print(f"\n  [✅ 工具返回: {event.content}]", end="", flush=True)
                elif event.type == "error":
                    print(f"\n  [⏸️ {event.content}]", end="", flush=True)
            print()