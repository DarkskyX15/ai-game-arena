"""将 docs/course/ 下的报告文档按顺序拼接为 REPORT.md"""

from pathlib import Path

COURSE_DIR = Path(__file__).parent

FILES = [
    "01_可行性分析报告.md",
    "02_需求分析报告.md",
    "03_原型设计报告.md",
    "04_概要设计报告.md",
    "05_详细设计报告.md",
    "06_核心代码摘录.md",
    "07_使用说明书.md",
]

SEPARATOR = "\n\n---\n\n"


def main():
    parts = []
    for name in FILES:
        path = COURSE_DIR / name
        if not path.exists():
            print(f"[WARN] 文件不存在，跳过: {name}")
            continue
        parts.append(path.read_text(encoding="utf-8").strip())

    report = SEPARATOR.join(parts) + "\n"
    out = COURSE_DIR / "REPORT.md"
    out.write_text(report, encoding="utf-8")
    print(f"已生成: {out}  ({len(report)} 字符, {len(parts)} 个章节)")


if __name__ == "__main__":
    main()
