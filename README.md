```
# 🤖 Generic Agent V2 (Cowork)

🚀 **一个基于异步事件驱动、Pydantic 插件化、具备“自我纠错”和“长期记忆”能力的现代 PC 智能体操作系统。**

## ✨ 核心特性 (Features)

与传统的基于单次脚本循环的 Agent 不同，V2 架构致力于解决真实操作系统中的深水区痛点：

- 🛡️ **物理级隔离与防阻塞**：在 Windows/Linux 下运行未经审核的大模型代码时，底层驱动强制隔离进程管道（Detached Process），彻底解决 GUI 程序或 Web 服务导致的 Agent 假死问题，代码执行被严格限制在 `workspace/` 沙盒中。
- 🧠 **Auto-RAG 与心智探针**：内置 SQLite 追踪雷达。内置 `TaskMonitor`，能精准识别大模型的“死循环 (Rabbit Hole)”并强制阻断；具备“弹性续杯”算力机制。
- 🧬 **长期记忆进化**：自带 `update_scratchpad`（短期便签）和 `memorize_experience`（长期 SOP 沉淀）工具。Agent 在踩坑后会自动生成经验文档，并在下次启动时注入提示词，越用越聪明。
- 🔪 **神级代码修改 (Fuzzy Patch)**：抛弃传统脆弱的文本替换。内置基于正则表达式的模糊匹配引擎，完全无视大模型生成的换行符和缩进错误，精准实现外科手术级代码修改。
- 🎨 **生成式 UI 与事件流**：全面拥抱 `asyncio`。底层引擎抛出标准化 `AgentEvent`，前端（Streamlit / 飞书 / CLI）消费事件。彻底告别多线程锁，支持高并发，前端提供精致的 Anthropic 风格交互卡片。

## 📂 架构全景 (Architecture)

```text
generic_agent_v2/
├── core/                # 核心控制大脑
│   ├── engine.py        # 异步流式调度循环 / 弹性算力 / 死循环熔断
│   ├── memory.py        # 认知引擎 / Auto-RAG 上下文注入
│   ├── registry.py      # 工具注册中心 / Pydantic 参数校验
│   └── telemetry.py     # SQLite 黑匣子埋点
├── tools/               # 热插拔插件库 (Schema 代码即生成)
│   ├── code_run.py      # 防阻塞代码执行器 / 依赖自动静默安装
│   ├── file_ops.py      # 智能文件引擎 (Fuzzy Regex Patch)
│   ├── ui_control.py    # Windows 物理键鼠控制 / Alt焦点绕过
│   └── web_search.py    # 无 Key 高速轻量搜索雷达 (ddgs)
├── interfaces/          # 多端适配器
│   └── cli_adapter.py   # 极简终端模式
├── workspace/           # 🔒 绝对隔离的文件沙盒
├── memory_data/         # 🧠 长期经验沉淀 (Markdown SOPs)
├── main.py              # CLI 启动入口
└── stapp_v2.py          # Streamlit Web UI 启动入口
```

## 🛠️ 快速开始 (Quick Start)

### 1. 安装环境

codeBash



```
git clone https://github.com/YourUsername/Generic-Agent-V2.git
cd Generic-Agent-V2
pip install -r requirements.txt
```

### 2. 配置大模型 (支持 OpenAI 兼容接口与本地 Ollama)

在项目根目录创建 mykey.py 文件：

codePython



```
# mykey.py
oai_config = {
    'apikey': 'ollama',                           # 本地免鉴权，或者填入真实 API Key
    'apibase': "http://127.0.0.1:11434/v1",       # 必须带 /v1，云端模型则填官方 URL
    'model': "qwen2.5-coder:7b",                  # 推荐具有强大 Tool Use 能力的模型
    'api_mode': "chat_completions",
}
```

### 3. 启动 Agent!

**方式 A：极简开发者模式 (CLI)**

codeBash



```
cd generic_agent_v2
python main.py
```

**方式 B：Anthropic 风格 Web UI (推荐)**

codeBash



```
cd generic_agent_v2
streamlit run stapp_v2.py
```

## 🔮 待办路线图 (Roadmap)

- 

  纯异步事件流改造

  

  Pydantic 插件化与依赖自愈

  

  Windows 焦点强制劫持 (Alt Key Hack)

  

  接入 OmniParser 实现纯视觉无障碍坐标点击 (VLM)

  

  支持 Docker 隔离环境代码运行 (E2B 集成)

## 📄 License

MIT License