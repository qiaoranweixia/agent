# generic_agent_v2/tools/builtin.py
# (Please paste the code here)
# generic_agent_v2/tools/builtin.py
import asyncio
from pydantic import BaseModel, Field
from tools.base import BaseTool

class ScratchpadArgs(BaseModel):
    notes: str = Field(..., description="工作记忆内容。记录当前任务的关键参数、进度、待办事项。")

class UpdateScratchpadTool(BaseTool):
    name = "update_scratchpad"
    description = "更新短期工作记忆（Scratchpad）。每轮对话你都会自动看到这里的内容，防失忆必备。"
    args_schema = ScratchpadArgs

    async def execute(self, args: ScratchpadArgs, context: dict):
        memory = context.get("memory")
        if memory:
            memory.update_scratchpad(args.notes)
            return "✅ 短期工作记忆已更新。"
        return "❌ 找不到记忆引擎。"

class MemorizeArgs(BaseModel):
    title: str = Field(..., description="经验总结标题(英文或拼音)，如 'netease_cloud_music'。")
    content: str = Field(..., description="Markdown 格式。必须包含：遇到的坑、正确参数、最佳执行步骤。")

class MemorizeExperienceTool(BaseTool):
    name = "memorize_experience"
    description = "【极其重要】持久化保存你的试错经验！花费多次精力完成复杂任务后，务必调用此工具写 SOP 记录，下次就不会再踩坑。"
    args_schema = MemorizeArgs

    async def execute(self, args: MemorizeArgs, context: dict):
        memory = context.get("memory")
        if memory:
            memory.save_experience(args.title, args.content)
            return f"✅ 宝贵的经验已存入记忆库 ({args.title}_sop.md)！"
        return "❌ 保存失败。"

class AskUserArgs(BaseModel):
    question: str = Field(..., description="向用户提出的明确问题")

class AskUserTool(BaseTool):
    name = "ask_user"
    description = "遇到需要权限、密码、不可逆操作或陷入死循环无法解决的阻碍时，调用此工具向用户提问。"
    args_schema = AskUserArgs

    async def execute(self, args: AskUserArgs, context: dict):
        print(f"\n\n[Agent 提问] ❓: {args.question}")
        answer = await asyncio.to_thread(input, "👤 你的回答: ")
        return f"用户回答: {answer}"