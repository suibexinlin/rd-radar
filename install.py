"""Install the bundled skill locally. No network calls or package installation."""
import os
from pathlib import Path
import shutil
import sys

SOURCE = Path(__file__).resolve().parent / "skills" / "rd-radar"
TARGET = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser() / "skills" / "rd-radar"
FILES = (
    "SKILL.md", "requirements.txt", "agents/openai.yaml",
    "assets/年报数据模板.xlsx", "assets/虚拟示例.xlsx", "assets/次年核对示例.xlsx",
    "assets/项目跟踪模板.csv", "assets/项目跟踪示例.csv",
    "references/method.md", "references/inputs.md", "references/follow-up.md",
    "scripts/followup.py", "scripts/inputs.py", "scripts/report.py",
    "scripts/scoring.py", "scripts/screen.py",
)


def main():
    for relative in FILES:
        item = SOURCE / relative
        if not item.is_file() or not item.resolve().is_relative_to(SOURCE.resolve()):
            sys.exit(f"文件缺失或路径异常，请先完整解压仓库。{relative}")
    if TARGET.exists() or TARGET.is_symlink():
        if all((TARGET / f).is_file() and (TARGET / f).read_bytes() == (SOURCE / f).read_bytes() for f in FILES):
            print("研投有数已安装，文件相同，无需重复安装。")
            return
        sys.exit(f"保留已有目录，请先核对原有版本。{TARGET}")
    TARGET.mkdir(parents=True, exist_ok=False)
    for relative in FILES:
        target = TARGET / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with (SOURCE / relative).open("rb") as source, target.open("xb") as dest:
            shutil.copyfileobj(source, dest)
    print(f"已安装研投有数。{TARGET}")
    print("请在新对话中输入 $rd-radar。如未显示，请重新启动 Codex。")


if __name__ == "__main__":
    main()
