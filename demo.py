"""Run the offline demonstration using only the bundled fictional records."""
import datetime as dt
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
skill = base / "skills" / "rd-radar"
assets = skill / "assets"
output = base / "outputs" / ("虚拟回访_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S") + ".xlsx")
if __name__ == "__main__":
    subprocess.run([
        sys.executable, "-B", str(skill / "scripts" / "screen.py"),
        "--input", str(assets / "虚拟示例.xlsx"), "--year", "2023",
        "--as-of", "2024-06-30", "--group", "both", "--all-pairs",
        "--projects", str(assets / "项目跟踪示例.csv"), "--review-as-of", "2025-06-30",
        "--verify", str(assets / "次年核对示例.xlsx"), "--verify-as-of", "2025-06-30",
        "--output", str(output),
    ], check=True)
    print(output)
