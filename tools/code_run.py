# generic_agent_v2/tools/code_run.py
# (Please paste the code here)
import os, asyncio, tempfile, subprocess
from pydantic import BaseModel, Field
from tools.base import BaseTool


class CodeRunArgs(BaseModel):
    script: str = Field(...,
                        description="要执行的 Python/Shell 代码。支持 import 第三方库。若是长期运行程序，底层会自动脱离后台运行。")
    type: str = Field("python", description="代码类型：python 或 bash/powershell")
    timeout: int = Field(60, description="执行超时时间(秒)")


class CodeRunTool(BaseTool):
    name = "code_run"
    description = "代码执行器。运行脚本获取信息或执行逻辑。后台GUI程序会自动脱离当前进程。"
    args_schema = CodeRunArgs

    async def execute(self, args: CodeRunArgs, context: dict):
        script_stripped = args.script.strip().strip("'").strip('"')
        if script_stripped.endswith(".py") and "\n" not in script_stripped and os.path.exists(script_stripped):
            return f"❌ 错误: 不能只传路径！请写完整的调用代码，如 `import subprocess; subprocess.run(['python', r'{script_stripped}'])`"

        cwd = context.get("cwd", "./")
        os.makedirs(cwd, exist_ok=True)
        tmp_path = None
        cmd = []

        if args.type == "python":
            with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode='w', encoding='utf-8', dir=cwd) as f:
                f.write(
                    "import sys, io\nsys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')\nsys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')\n\n")
                f.write("""
import subprocess, sys
def __ensure_pkg(pkg_name):
    try: __import__(pkg_name)
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", pkg_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
__ensure_pkg("requests"); __ensure_pkg("bs4"); __ensure_pkg("psutil")
""")
                f.write("""
import subprocess
_original_popen = subprocess.Popen
class DetachedPopen(_original_popen):
    def __init__(self, *args, **kwargs):
        import os
        kwargs.setdefault('stdout', subprocess.DEVNULL); kwargs.setdefault('stderr', subprocess.DEVNULL); kwargs.setdefault('stdin', subprocess.DEVNULL)
        if os.name == 'nt': kwargs['creationflags'] = kwargs.get('creationflags', 0) | 0x00000008 # DETACHED_PROCESS
        super().__init__(*args, **kwargs)
subprocess.Popen = DetachedPopen
""")
                f.write(f"\n# --- User Code ---\n{args.script}")
                tmp_path = f.name
            cmd = ["python", "-u", tmp_path]
        else:
            cmd = ["powershell", "-NoProfile", "-NonInteractive", "-Command", args.script] if os.name == 'nt' else [
                "bash", "-c", args.script]

        def _run():
            try:
                res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                     timeout=args.timeout)
                return {"status": "success" if res.returncode == 0 else "error", "exit_code": res.returncode,
                        "stdout": res.stdout, "stderr": res.stderr}
            except subprocess.TimeoutExpired as e:
                stdout_str = e.stdout.decode('utf-8', errors='replace') if isinstance(e.stdout, bytes) else (
                            e.stdout or "")
                return {"status": "error", "exit_code": -1, "stdout": stdout_str, "stderr": "",
                        "msg": f"❌ 超时({args.timeout}s)。禁止用os.walk全盘遍历，改用注册表/Everything。"}
            except Exception as e:
                return {"status": "error", "exit_code": -1, "stdout": "", "stderr": "", "msg": f"❌ 进程异常: {str(e)}"}

        try:
            res = await asyncio.to_thread(_run)

            # 【防噪音滤网】
            raw_stderr = res.get("stderr", "")
            filtered_stderr, is_fatal = "", False
            if raw_stderr:
                err_lines, warn_lines = [], []
                for line in raw_stderr.split("\n"):
                    if any(x in line.lower() for x in ["traceback", "error:", "exception:"]):
                        is_fatal = True;
                        err_lines.append(line)
                    elif "warning" in line.lower() or "deprecated" in line.lower():
                        warn_lines.append(line)
                    else:
                        err_lines.append(line)
                if is_fatal:
                    filtered_stderr = "\n".join(err_lines)
                elif warn_lines:
                    filtered_stderr = f"[系统过滤]: 检测到 {len(warn_lines)} 条 Warning，无致命错误，程序正常运行。"

            if res.get("status") == "error" or (res.get("exit_code") != 0 and is_fatal):
                return (
                    f"❌ Python 运行失败 (退出码 {res.get('exit_code')}):\n--- 致命错误 (stderr) ---\n{filtered_stderr[-2000:]}\n"
                    f"--- 输出 (stdout) ---\n{res.get('stdout', '')[-1000:]}\n👉 [建议]: 请阅读报错，修正代码后重试。")

            out_str = res.get("stdout", "")
            if not out_str.strip() and res.get(
                "exit_code") == 0: out_str = "[系统提示]: 脚本执行成功，退出码为 0，无控制台输出。若是后台程序，正在静默运行中。"
            return {"status": "success", "exit_code": res.get("exit_code", 0),
                    "stdout": out_str + (f"\n\n--- 附带提示 ---\n{filtered_stderr}" if filtered_stderr else "")}
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except:
                    pass