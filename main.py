# generic_agent_v2/main.py
# (Please paste the code here)
# generic_agent_v2/main.py
import os, sys, asyncio

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    import mykey
except ImportError:
    print("❌ 找不到 mykey.py"); sys.exit(1)

from core.registry import ToolRegistry
from core.memory import MemoryEngine
from core.llm_client import OpenAILLMClient
from interfaces.cli_adapter import CLIAdapter


async def main():
    cfg = getattr(mykey, 'oai_config', None)
    llm_client = OpenAILLMClient(api_key=cfg['apikey'], base_url=cfg['apibase'], model=cfg['model'])
    memory = MemoryEngine(memory_dir="./memory_data")
    registry = ToolRegistry()
    registry.auto_discover()

    cli = CLIAdapter(llm_client, registry, memory)
    await cli.start()


if __name__ == "__main__":
    if os.name == 'nt': asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())