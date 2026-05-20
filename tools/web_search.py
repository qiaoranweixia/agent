# generic_agent_v2/tools/web_search.py
# (Please paste the code here)
# generic_agent_v2/tools/web_search.py
import asyncio
import warnings
from pydantic import BaseModel, Field
from tools.base import BaseTool

try:
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS

        warnings.filterwarnings("ignore", category=RuntimeWarning, module="duckduckgo_search")
    SEARCH_AVAILABLE = True
except ImportError:
    SEARCH_AVAILABLE = False


class WebSearchArgs(BaseModel):
    query: str = Field(..., description="搜索关键词")
    max_results: int = Field(5, description="最大返回数量")


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "极速搜索引擎。查新闻、查文档、查报错。比爬虫更快、省 Token。"
    args_schema = WebSearchArgs

    async def execute(self, args: WebSearchArgs, context: dict):
        if not SEARCH_AVAILABLE: return "❌ 缺少依赖。请宿主机运行: pip install ddgs"

        def _search():
            try:
                with DDGS() as ddgs:
                    results = list(ddgs.text(args.query, max_results=args.max_results))
                if not results: return f"⚠️ 未找到关于 '{args.query}' 的结果。"

                formatted = [f"🔍 搜索: {args.query}"]
                for r in results:
                    formatted.append(
                        f"- **{r.get('title', '无')}**: {r.get('body', '无')} \n  [链接: {r.get('href', '无')}]")
                return "\n".join(formatted)
            except Exception as e:
                return f"❌ 搜索失败: {str(e)}\n👉 [建议]: 如果超时，请稍后重试或改用 code_run 写爬虫。"

        return await asyncio.to_thread(_search)