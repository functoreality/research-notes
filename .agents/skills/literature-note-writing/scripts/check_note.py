"""检查 UTF-8 文献笔记。0：通过（可有警告），1：格式错误，2：输入错误。"""
import re
import sys
from collections import Counter
from pathlib import Path

# 搜索行尾的「# 可选」。去掉行首的 # 即可启用，加回则关闭；保留行尾标记供测试识别。
# 多行检查只切换函数调用，函数定义保持原样。长期调整检查项时同步更新 SKILL.md §5.2。


def check(lines):
    """检查不带行尾换行符的原始行，保留缩进、空行和行内空格。"""
    counts = Counter()

    def report(level, label, detail=""):
        # PASS 也计入汇总，但不能把失败时的修正提示当作通过信息打印。
        counts[level] += 1
        if level == "PASS":
            # print(f"  [PASS] {label}")  # 可选
            return
        print(f"  [{level}] {label}  {detail}")

    # 保留物理行号；首行和引文不参与正文措辞检查。
    body = [(n, line) for n, line in enumerate(lines, 1)
            if n > 1 and not line.lstrip(" \t").startswith(">")]

    def pattern(level, label, regex, hint=""):
        """正文规则：每条规则在同一行只计一次，显示首个匹配和原文；整条规则只提示一次。"""
        matched = False
        for n, line in body:
            match = re.search(regex, line)
            if match:
                matched = True
                report(level, f"{label} L{n}", f"匹配: {match[0]}")
                print(f"    L{n}: {line}")
        if not matched:
            report("PASS", label)
        elif hint:
            print(f"    ({hint})")

    print("--- 必须项 ---")
    # 沿用旧版首行正则。普通笔记允许缺少 arXiv ID，故默认关闭。
    def check_arxiv_title():
        valid = lines and re.match(r"^\* [\w\s-]*\d{4}\.\d{5} ", lines[0])
        report("PASS" if valid else "FAIL", "首行格式", "应匹配: * 方法名-arXivID TLDR")

    # check_arxiv_title()  # 可选

    # 这里只检查创建日期和 by 标记是否存在，署名与日期的真实性需人工核对。
    created = any(re.search(r"created on [0-9]{4}-[0-9]{2}-[0-9]{2} by", line)
                  for line in lines)
    report("PASS" if created else "FAIL", "created-on行",
           "应匹配: > created on YYYY-MM-DD by 框架+模型")

    # 仅当恰有一行非空且无缩进时才按单篇处理；英文开头只是方法简称的近似判断。
    top_count = sum(not line.startswith("\t") for line in lines if line)
    if top_count == 1 and re.match(r"^\* [A-Za-z]", lines[0]):
        full_name = any(line.startswith("\t* 方法全称：") for line in lines)
        report("PASS" if full_name else "FAIL", "方法全称行",
               "首行含方法名缩写时，在 created-on 行后补「方法全称：xxx」。若已是全称，可忽略此误报。")

    # 单个 — 可分隔检索入口；双星号和双下划线按字面匹配，不解析 Markdown。
    pattern("FAIL", "中文破折号（——）", "——")
    pattern("FAIL", "粗体/斜体标记", r"\*\*|__", "URL 中可能误报，按行内容判断")

    # 全文检查，含首行和引文。只允许 Tab 缩进，列表或引文标记后须有空格。
    invalid = [(n, line) for n, line in enumerate(lines, 1)
               if not re.match(r"^\t*[*>] ", line)]
    for n, line in invalid:
        report("FAIL", f"行格式 L{n}", line[:80])
    if not invalid:
        report("PASS", "行首格式")

    print("--- 建议项 ---")
    # 只匹配整行小标题，以免正文中提到“引言”等词也触发提示。
    pattern("WARN", "论文结构标题", r"^\t*\* (引言|相关工作|摘要)$",
            "按笔记逻辑组织，避免照搬论文章节。")
    # pattern("WARN", "第三人称归因", r"作者(认为|提出|发现|指出|强调)")  # 可选

    def check_quote_count():
        # 合集也按文件统计；不能据此推断每篇都有引文。
        quotes = sum(bool(re.match(r"^\t*> (?!created on)", line)) for line in lines)
        report("PASS" if quotes else "WARN", f"引文数量({quotes})",
               "没有引文，检查高度压缩的关键论断是否需要补充原文。")

    # check_quote_count()  # 可选

    # pattern("WARN", "第三人称主语", r"(本文|该论文|本工作)")  # 可选
    # pattern("WARN", "元概括句式", r"(这本质上是|核心贡献不是|揭示了一个机制)")  # 可选

    # 标签须紧跟分隔符；强调词须组成完整套语，避免把普通技术词单独标出。
    pattern("WARN", "无意义标签（不提示查阅时机）",
            r"(关键|核心|主要|重要|独特|反直觉|意外)(设计|创新|诊断|洞察|发现|观察|判断|结论|贡献|消融)[:：—]")
    pattern("WARN", "空洞强调词", r"(值得注意|值得一提|值得关注|有趣)的是")

    # 标题、条目、引文使用同一阈值。每行只计一次，120 字符仍属 LONG。
    print("--- 行长度 (LONG>100, VLONG>120) ---")
    long_lines = 0
    for n, line in enumerate(lines, 1):
        size = len(line)  # Unicode 码点，含缩进与列表标记，不含换行符
        if size > 100:
            long_lines += 1
            kind = "VLONG" if size > 120 else "LONG"
            report("WARN", f"[{kind} {size}c L{n}]", line[:100] + "…")
    if long_lines:
        if len(lines[0]) > 100:
            print("  首行可参考专家笔记均值 56–63 字符，优先压缩 TLDR。")
        print("  先删冗余修饰词、过渡语和元概括，必要时拆成多个独立判断，不用换行续写 bullet。")
        print("  长引文可按标点分行，每行以 > 标记并保留原文。标题和作者名单等固定信息勿改写。")
    else:
        report("PASS", "行长度")

    print("额外自查：括号内是否展开了已知概念？可检索 （[A-Za-z].*），详见写作规范 §5.2。")
    # 保留原自查正则作为检索线索，不依赖 grep -P，也不自动判错。
    # print(r"  英文半角标点混入正文：^[^>].*[;,?](?!.*\$)（人工排除公式和引文）")  # 可选
    # print(r"  描述句式替代归因句式：(其原因|问题根源|背后的原因)")  # 可选

    # 仅 FAIL 阻止通过。自动化调用者可用退出码区分建议和格式错误。
    print(f"========== 汇总: PASS={counts['PASS']} WARN={counts['WARN']} FAIL={counts['FAIL']} ==========")
    if counts["FAIL"]:
        print(f"存在 {counts['FAIL']} 项必须修改的问题")
        return 1
    print(f"通过，但建议检查 {counts['WARN']} 项" if counts["WARN"] else "全部通过")
    return 0


def main():
    """按 UTF-8 读取文件；参数或读取错误返回 2，避免误判为笔记格式错误。"""
    if len(sys.argv) != 2:
        print("用法: python3 -X utf8 check_note.py <笔记文件路径>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        with path.open(encoding="utf-8") as stream:
            lines = [line.rstrip("\n") for line in stream]
    except (OSError, UnicodeError) as error:
        print(f"无法读取 {path}: {error}", file=sys.stderr)
        return 2
    print(f"========== 笔记格式检查: {path.name} ==========")
    return check(lines)


if __name__ == "__main__":
    sys.exit(main())
