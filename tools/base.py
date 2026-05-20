# generic_agent_v2/tools/base.py
# (Please paste the code here)
from pydantic import BaseModel
from typing import Dict, Any

class BaseTool:
    name: str = ""
    description: str = ""
    args_schema: type[BaseModel] = None

    async def execute(self, args: BaseModel, context: dict) -> Any: raise NotImplementedError

    @classmethod
    def get_openai_schema(cls) -> Dict[str, Any]:
        schema = cls.args_schema.model_json_schema()
        schema.pop("title", None)
        for prop in schema.get("properties", {}).values(): prop.pop("title", None)
        return {"type": "function", "function": {"name": cls.name, "description": cls.description, "parameters": schema}}