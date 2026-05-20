# generic_agent_v2/tools/file_ops.py
# (Please paste the code here)
# generic_agent_v2/tools/file_ops.py
import os
import re
import aiofiles
import fnmatch
from pydantic import BaseModel, Field
from tools.base import BaseTool


# --- 1. 智能文件读取 ---
class FileReadArgs(BaseModel):
    path: str = Field(..., description="文件相对或绝对路径")
    start: int = Field(1, description="起始行号")
    count: int = Field(200, description="读取的行数")
    show_linenos: bool = Field(True, description="是否显示行号（极度建议开启，辅助按行号修改）")


class FileReadTool(BaseTool):
    name = "file_read"
    description = "读取文件内容。修改文件前必须先调用此工具获取最新上下文和行号。"
    args_schema = FileReadArgs

    async def execute(self, args: FileReadArgs, context: dict):
        path = os.path.abspath(os.path.join(context.get("cwd", "./workspace"), args.path))
        if not os.path.exists(path): return f"❌ 文件不存在: {path}"
        if os.path.isdir(path):
            return f"❌ 这是一个目录！\n👉 [系统建议]：请改用 `file_search` 工具来查找文件，或用 `code_run` 执行 `os.listdir()`。"

        try:
            with open(path, 'r', encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
            total = len(lines)
            start_idx = max(0, args.start - 1)
            end_idx = min(total, start_idx + args.count)
            extracted = lines[start_idx:end_idx]
            if args.show_linenos: extracted = [f"{start_idx + i + 1}| {line}" for i, line in enumerate(extracted)]

            res = f"[FILE INFO] Path: {path} | Total: {total} lines.\n" + "".join(extracted)
            if end_idx < total: res += "\n... [内容已截断] ..."
            return res
        except Exception as e:
            return f"❌ 读取失败: {str(e)}"


# --- 2. 暴力文件写入 ---
class FileWriteArgs(BaseModel):
    path: str = Field(..., description="文件路径")
    content: str = Field(..., description="要写入的完整内容")
    mode: str = Field("overwrite", description="写入模式: 'overwrite' 或 'append'")


class FileWriteTool(BaseTool):
    name = "file_write"
    description = "创建新文件，或对文件进行全量覆盖/追加写入。"
    args_schema = FileWriteArgs

    async def execute(self, args: FileWriteArgs, context: dict):
        path = os.path.abspath(os.path.join(context.get("cwd", "./workspace"), args.path))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            async with aiofiles.open(path, "a" if args.mode == "append" else "w", encoding="utf-8") as f:
                await f.write(args.content)
            return f"✅ 成功{'追加' if args.mode == 'append' else '覆盖/创建'}文件: {args.path}"
        except Exception as e:
            return f"❌ 写入失败: {str(e)}"


# --- 3. 神级代码修改 (Fuzzy Patch) ---
class FilePatchArgs(BaseModel):
    path: str = Field(..., description="文件路径")
    new_content: str = Field(..., description="替换后的新代码/文本内容")
    old_content: str = Field("", description="【模式A】需要被替换的旧代码块。自动忽略缩进和换行符的差异！")
    start_line: int = Field(0, description="【模式B】替换的起始行号")
    end_line: int = Field(0, description="【模式B】替换的结束行号")


class FilePatchTool(BaseTool):
    name = "file_patch"
    description = "智能局部代码修改器。推荐提供 old_content 进行『模糊语义匹配』替换；或用 start_line/end_line 按行号替换。"
    args_schema = FilePatchArgs

    async def execute(self, args: FilePatchArgs, context: dict):
        path = os.path.abspath(os.path.join(context.get("cwd", "./workspace"), args.path))
        if not os.path.exists(path): return f"❌ 文件不存在: {path}"
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()

        if args.start_line > 0 and args.end_line > 0:
            lines = text.splitlines(keepends=True)
            if args.start_line > len(lines) or args.end_line < args.start_line:
                return "❌ 行号范围无效，请使用 file_read 重新确认行号。"
            new_c = args.new_content + ('\n' if not args.new_content.endswith('\n') else '')
            updated = "".join(lines[:args.start_line - 1]) + new_c + "".join(lines[args.end_line:])
            with open(path, 'w', encoding='utf-8') as f:
                f.write(updated)
            return f"✅ 成功按行号修改文件: {args.path}"
        elif args.old_content:
            parts = [re.escape(p) for p in re.split(r'\s+', args.old_content.strip()) if p]
            if not parts: return "❌ old_content 不能为空白。"
            matches = list(re.finditer(r'\s*'.join(parts), text))
            if len(matches) == 0:
                return "❌ 模糊匹配失败：找不到这段代码。\n👉 [建议]: 使用 `start_line` 和 `end_line` 按行号强行替换！"
            elif len(matches) > 1:
                return "❌ 匹配冲突：找到了多处相同代码。\n👉 [建议]: 请增加 old_content 的上下文，或者按行号替换！"

            s, e = matches[0].span()
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text[:s] + args.new_content + text[e:])
            return f"✅ 神级模糊匹配成功！无视缩进差异完美替换了代码。"
        else:
            return "❌ 参数错误：必须提供 old_content 或 行号。"


# --- 4. 目录搜索工具 ---
class FileSearchArgs(BaseModel):
    root_dir: str = Field(..., description="要搜索的根目录")
    pattern: str = Field(..., description="文件名匹配模式，如 '*.py' 或 '*monitor*'")
    max_depth: int = Field(3, description="最大搜索深度（默认 3）")


class FileSearchTool(BaseTool):
    name = "file_search"
    description = "在指定目录下搜索文件。当你忘记文件位置时使用此工具查找，绝对禁止自己写 Python 脚本全盘遍历。"
    args_schema = FileSearchArgs

    async def execute(self, args: FileSearchArgs, context: dict):
        root = os.path.abspath(args.root_dir)
        if not os.path.exists(root): return f"❌ 目录不存在: {root}"
        found = []
        base_depth = root.count(os.sep)
        for cur_root, dirs, files in os.walk(root):
            if cur_root.count(os.sep) - base_depth > args.max_depth:
                del dirs[:];
                continue
            for f in files:
                if fnmatch.fnmatch(f.lower(), args.pattern.lower()) or args.pattern.lower() in f.lower():
                    found.append(os.path.join(cur_root, f))
            if len(found) >= 20: break

        if not found: return f"⚠️ 在 '{root}' (深度 {args.max_depth}) 中未找到匹配 '{args.pattern}' 的文件。"
        res = f"🔍 共找到 {len(found)} 个文件:\n" + "\n".join([f"- {p}" for p in found[:20]])
        if len(found) == 20: res += "\n...[只显示前 20 个结果]..."
        return res