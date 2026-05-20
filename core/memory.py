# generic_agent_v2/core/memory.py
# (Please paste the code here)
import os
import glob
from datetime import datetime


class MemoryEngine:
    def __init__(self, memory_dir="../memory"):
        self.memory_dir = memory_dir
        self.scratchpad = ""
        os.makedirs(self.memory_dir, exist_ok=True)
        self._load_global_sops()

    def _load_global_sops(self):
        self.global_rules = ""
        insight_path = os.path.join(self.memory_dir, "global_mem_insight.txt")
        if os.path.exists(insight_path):
            with open(insight_path, "r", encoding="utf-8") as f:
                self.global_rules += f.read() + "\n"

        for md_file in glob.glob(os.path.join(self.memory_dir, "*.md")):
            name = os.path.basename(md_file)
            with open(md_file, "r", encoding="utf-8") as f:
                content = f.read()
            self.global_rules += f"\n--- [长期记忆 SOP: {name}] ---\n{content}\n"

    def save_experience(self, title: str, content: str):
        safe_title = "".join([c for c in title if c.isalnum() or c in " _-"]).strip()
        file_path = os.path.join(self.memory_dir, f"{safe_title}_sop.md")
        with open(file_path, "w", encoding="utf-8") as f: f.write(content)
        self._load_global_sops()

    def update_scratchpad(self, content: str):
        self.scratchpad = content

    def build_system_prompt(self, user_query: str = "") -> str:
        today = datetime.now().strftime('%Y-%m-%d %A')
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        workspace_dir = os.path.join(base_dir, "workspace")

        prompt = f"""你是物理级全能执行者。拥有文件读写、脚本执行、浏览器操作权限。
当前时间: {today}

# 🔴 核心行动原则 (最高优先级)
1. 🛑 【绝对隔离】：默认工作目录已被锁定在 `{workspace_dir}`。临时文件必须且只能保存在此目录下！
2. 探测优先：不空想，用工具探测。找文件用 `file_search`，系统级操作优先 PowerShell。
3. 灵活变通：工具连续报错时，绝对禁止死磕，改用其他方法！
4. 经验沉淀：解决复杂卡点后，必须调用 `memorize_experience` 写入 SOP。

# 🖥️ 【Windows 控制协议】 
- 启动GUI程序绝对禁止修改其入口代码！使用 code_run 执行 `import subprocess; subprocess.Popen(["python", "路径"])`，底层会自动防阻塞。
- 启动后调 `ui_focus_window(process_name="进程名")` 强行激活窗口。

# 📚 全局经验与事实库 (SOP)
{self.global_rules if self.global_rules else "无"}

# 📝 当前工作便签 (Scratchpad)
{self.scratchpad if self.scratchpad else "（空。长程任务请务必用 update_scratchpad 记录目标！）"}
"""
        return prompt