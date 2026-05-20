# generic_agent_v2/tools/ui_control.py
# (Please paste the code here)
# generic_agent_v2/tools/ui_control.py
import time, os, sys, asyncio, ctypes
from pydantic import BaseModel, Field
from tools.base import BaseTool

try:
    import pygetwindow as gw
    import pyperclip
    import psutil

    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
    try:
        from drivers import ljqCtrl
    except ImportError:
        ljqCtrl = None  # 如果没有 ljqCtrl 文件，这部分会报错，需确保存在
    UI_AVAILABLE = True if ljqCtrl else False
except ImportError:
    UI_AVAILABLE = False


def _force_activate(hwnd):
    user32 = ctypes.windll.user32
    if user32.IsIconic(hwnd): user32.ShowWindow(hwnd, 9)
    # Alt 黑魔法绕过 Windows 焦点锁定
    user32.keybd_event(0x12, 0, 0, 0);
    user32.keybd_event(0x12, 0, 2, 0)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.5)


def _find_hwnds_by_process_name(process_name):
    hwnds, target_pids = [], []
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
            target_pids.append(proc.info['pid'])
    if not target_pids: return []

    def callback(hwnd, _):
        if ctypes.windll.user32.IsWindowVisible(hwnd) and ctypes.windll.user32.GetWindowTextLengthW(hwnd) > 0:
            pid = ctypes.c_ulong()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in target_pids: hwnds.append(hwnd)
        return True

    ctypes.windll.user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)(callback), 0)
    return hwnds


class WindowFocusArgs(BaseModel):
    title_keyword: str = Field(None, description="要寻找的窗口标题关键字")
    process_name: str = Field(None, description="【备选方案】如果按标题找不到，提供进程名（如 'cloudmusic.exe'）强行唤起。")


class WindowFocusTool(BaseTool):
    name = "ui_focus_window"
    description = "【GUI 前置操作】模拟键鼠前必须先激活窗口。如果 title 失败，请务必尝试 process_name。"
    args_schema = WindowFocusArgs

    async def execute(self, args: WindowFocusArgs, context: dict):
        if not UI_AVAILABLE: return "❌ UI 模块/驱动 不可用。"

        def _focus():
            target_hwnd, window_title = None, ""
            if args.title_keyword:
                windows = gw.getWindowsWithTitle(args.title_keyword)
                if windows: target_hwnd, window_title = windows[0]._hWnd, windows[0].title

            if not target_hwnd and args.process_name:
                hwnds = _find_hwnds_by_process_name(args.process_name)
                if hwnds:
                    target_hwnd = hwnds[0]
                    length = ctypes.windll.user32.GetWindowTextLengthW(target_hwnd)
                    buf = ctypes.create_unicode_buffer(length + 1)
                    ctypes.windll.user32.GetWindowTextW(target_hwnd, buf, length + 1)
                    window_title = buf.value

            if not target_hwnd:
                all_titles = sorted(list(set([w.title for w in gw.getAllWindows() if w.title.strip()])))
                return f"❌ 未找到窗口。\n当前活动窗口有：{', '.join(all_titles[:15])}...\n👉 [建议]：目标可能没启动，请用 code_run 确保启动。"
            try:
                _force_activate(target_hwnd)
                return f"✅ 成功强行激活窗口: '{window_title}'"
            except Exception as e:
                return f"❌ 强行激活失败: {str(e)}"

        return await asyncio.to_thread(_focus)


class TypeTextArgs(BaseModel):
    text: str = Field(..., description="要输入的文本")
    press_enter: bool = Field(False, description="输入后是否回车？")


class TypeTextTool(BaseTool):
    name = "ui_type_text"
    description = "【GUI 输入】通过剪贴板安全输入中英文。必须确认输入框已获得焦点。"
    args_schema = TypeTextArgs

    async def execute(self, args: TypeTextArgs, context: dict):
        if not UI_AVAILABLE: return "❌ UI 模块不可用。"

        def _type():
            pyperclip.copy(args.text);
            time.sleep(0.1)
            ljqCtrl.Press('ctrl+v');
            time.sleep(0.2)
            if args.press_enter: ljqCtrl.Press('enter'); time.sleep(0.1)
            return f"✅ 输入成功: '{args.text}'"

        return await asyncio.to_thread(_type)


class PressKeyArgs(BaseModel):
    keys: str = Field(..., description="快捷键如 'enter', 'tab', 'ctrl+f'")


class PressKeyTool(BaseTool):
    name = "ui_press_key"
    description = "【GUI 按键】向窗口发送快捷键。"
    args_schema = PressKeyArgs

    async def execute(self, args: PressKeyArgs, context: dict):
        if not UI_AVAILABLE: return "❌ UI 模块不可用。"

        def _press():
            ljqCtrl.Press(args.keys)
            return f"✅ 按下快捷键: {args.keys}"

        return await asyncio.to_thread(_press)