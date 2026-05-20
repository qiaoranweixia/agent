# generic_agent_v2/tools/web_browser.py
# (Please paste the code here)
# generic_agent_v2/tools/web_browser.py
import httpx
from pydantic import BaseModel, Field
from tools.base import BaseTool


class WebExecuteJsArgs(BaseModel):
    script: str = Field(..., description="要执行的 JS 代码，支持顶层 await")
    switch_tab_id: str = Field(None, description="[可选] 标签页 ID")


class WebExecuteJsTool(BaseTool):
    name = "web_execute_js"
    description = "执行 JS 控制真实浏览器。如果 503 报错，绝对禁止再次调用！"
    args_schema = WebExecuteJsArgs

    async def execute(self, args: WebExecuteJsArgs, context: dict):
        payload = {"cmd": "execute_js", "code": args.script, "sessionId": args.switch_tab_id, "timeout": 15.0}
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post("http://127.0.0.1:18766/link", json=payload)
                response.raise_for_status()
                data = response.json().get("r", {})
                if "error" in data:
                    return f"❌ JS 报错: {data['error']}\n👉 [建议]: 检查选择器。多次失败请改用 code_run Python 爬虫。"

                res = str(data.get("data") or data.get("result", "成功，无返回值"))
                if len(res) > 3000: res = res[:1500] + "\n...[过长截断]...\n" + res[-1500:]
                return {"status": "success", "js_return": res}
        except httpx.HTTPError as e:
            return (f"❌ 浏览器服务异常 ({str(e)})\n⛔ [系统强制指令]: TMWebDriver 未启动！严禁再次调用此工具！\n"
                    f"👉 [备用方案]: 请立即改用 `code_run` 工具，编写 Python (requests/bs4) 脚本来获取数据！")