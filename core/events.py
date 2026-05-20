# generic_agent_v2/core/events.py
# (Please paste the code here)

from pydantic import BaseModel
from typing import Any, Optional, Dict

class AgentEvent(BaseModel):
    type: str  # 枚举: text, tool_start, tool_result, finish, error
    content: Optional[str] = None
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any] | str] = None
    data: Any = None
