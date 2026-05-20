# generic_agent_v2/core/registry.py
# (Please paste the code here)
import importlib
import pkgutil
from typing import Dict, Any, List
from tools.base import BaseTool


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool_instance: BaseTool):
        self._tools[tool_instance.name] = tool_instance

    def get_all_schemas(self) -> List[Dict[str, Any]]:
        return [tool.get_openai_schema() for tool in self._tools.values()]

    async def execute_tool(self, name: str, raw_args: dict, context: dict) -> Any:
        if name not in self._tools:
            return f"❌ 未知工具: {name}。请查阅工具列表。"
        tool = self._tools[name]
        try:
            # Pydantic 自动类型校验与拦截
            validated_args = tool.args_schema.model_validate(raw_args)
            return await tool.execute(validated_args, context)
        except Exception as e:
            return f"❌ 工具 [{name}] 参数校验或执行失败: {str(e)}\n请检查参数格式后重试。"

    def auto_discover(self, package_name="tools"):
        package = importlib.import_module(package_name)
        for _, module_name, _ in pkgutil.iter_modules(package.__path__):
            mod = importlib.import_module(f"{package_name}.{module_name}")
            for attr_name in dir(mod):
                attr = getattr(mod, attr_name)
                if isinstance(attr, type) and issubclass(attr, BaseTool) and attr is not BaseTool:
                    self.register(attr())