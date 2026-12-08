#!/usr/bin/env python3
"""発表スライドの正本（slides/slides.md）から，スライドの PDF と検査結果を出す．記入形式は ../slides/README.md

使い方: python3 tools/slides.py [<slides.md>] [<出力フォルダ>]
        省いた時は，この道具の隣の ../slides/slides.md と ../out/slides
出す物: slides.pdf（スライド），check.md（検査結果），build/（組版の中間物．.gitignore に入れてある）
要る物: python3（標準ライブラリだけ），pandoc，lualatex（beamer・luatexja），ヒラギノ角ゴ ProN（macOS に付属）
流れ:   slides.md → 下読み（読む時だけの補い）→ pandoc（slides_filter.lua）→ build/slides.tex → lualatex → slides.pdf
        体裁（文字の大きさ・色・フォント）は slides_style.tex だけで定める
正本:   slides.md は読むだけで，書き換えない．::: todo の処理（実際の記法への書き換え）は，この道具の外で行う
画像:   slides.md のフォルダからの相対パスで引く．lualatex はそのフォルダで走らせる
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILTER = HERE / "slides_filter.lua"
STYLE = HERE / "slides_style.tex"
JOB = "slides"

# 記入形式にある印．ここに無い囲み・印は，警告にして中身をそのまま出す
DIV_CLASSES = {"center", "note", "todo", "columns", "column"}
SPAN_CLASSES = {"red", "blue"}
MAX_LIST_DEPTH = 2          # 箇条書きの階層．これより深い物は警告
OVERFULL_H_MIN = 1.0        # 横の溢れ（pt）．これより小さい物は見ない
MAX_RUNS = 3                # lualatex を回す上限（頁番号の総数が落ち着くまで）
SLIDE_MARK = "@@slide "     # slides_filter.lua が各スライドに足す \typeout の印


class Messages:
    def __init__(self):
        self.errors, self.warnings = [], []

    def error(self, where, text):
        self.errors.append((where, text))

    def warn(self, where, text):
        self.warnings.append((where, text))


# ---------- 下読み ----------

def split_frontmatter(text):
    """(frontmatter の行の並び, 本文) を返す．frontmatter が無い時は ([], 全文)"""
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                return lines[: i + 1], "\n".join(lines[i + 1:])
    return [], text


def cut_preamble(body, msgs):
    """最初の見出しより前を捨てる．コメントの他に文があれば警告にする"""
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"#{1,6}(\s|$)", line):
            dropped = re.sub(r"<!--.*?-->", "", "\n".join(lines[:i]), flags=re.S).strip()
            if dropped:
                msgs.warn("冒頭", f"最初の見出しより前の文を読まなかった：{dropped[:60]}")
            return "\n".join(lines[i:])
    msgs.error("全体", "見出し（`## `）が 1 つも無い")
    return body


def pad_fences(body):
    """`:::` の行の前後に空行を補う．pandoc は，空行で区切られていない `:::` を囲みと読まない"""
    out, in_code = [], False
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"\s*(```|~~~)", line):
            in_code = not in_code
        is_fence = not in_code and re.match(r"\s*:{3,}", line)
        if is_fence and out and out[-1].strip():
            out.append("")
        out.append(line)
        if is_fence and i + 1 < len(lines) and lines[i + 1].strip():
            out.append("")
    return "\n".join(out) + "\n"


def style_variables():
    """slides_style.tex の「%% pandoc-variable: 名前=値」の行を pandoc の -V の並びにする"""
    args = []
    for m in re.finditer(r"^%% pandoc-variable:\s*(\S+?)=(\S+)\s*$", STYLE.read_text(encoding="utf-8"), flags=re.M):
        args += ["-V", f"{m.group(1)}={m.group(2)}"]
    return args


# ---------- pandoc の構文木を読む ----------

def stringify(node):
    """構文木の中の文字だけを繋ぐ"""
    if isinstance(node, list):
        return "".join(stringify(n) for n in node)
    if not isinstance(node, dict):
        return ""
    t, c = node.get("t"), node.get("c")
    if t == "Str":
        return c
    if t in ("Space", "SoftBreak", "LineBreak"):
        return " "
    if t == "Math":
        return f"${c[1]}$"
    if t == "Code":
        return c[1]
    if t in ("RawInline", "RawBlock"):
        return ""
    return stringify(c)


def walk(node, visit, depth=0):
    """構文木を辿る．visit(要素, 箇条書きの階層) を全ての要素に呼ぶ"""
    if isinstance(node, list):
        for n in node:
            walk(n, visit, depth)
    elif isinstance(node, dict) and "t" in node:
        if node["t"] in ("BulletList", "OrderedList"):
            depth += 1
        visit(node, depth)
        walk(node.get("c"), visit, depth)


def split_slides(blocks, msgs):
    """構文木を，見出し 2 ごとのスライドに分ける．[{n, title, blocks}] を返す"""
    slides = []
    for b in blocks:
        if b["t"] == "Header" and b["c"][0] == 2:
            slides.append({"n": len(slides) + 1, "title": stringify(b["c"][2]).strip(), "blocks": []})
        elif b["t"] == "Header" and b["c"][0] < 2:
            msgs.warn("全体", f"見出し 1「{stringify(b['c'][2]).strip()}」がある．スライドは `## ` で書く")
        elif slides:
            slides[-1]["blocks"].append(b)
    return slides


def label(slide):
    """検査結果に出すスライドの呼び名"""
    title = slide["title"]
    if not title:
        text = " ".join(stringify(visible(slide["blocks"])).split())
        title = f"（題なし）{text[:20]}"
    return f"{slide['n']}「{title}」"


def is_div(block, cls):
    return block["t"] == "Div" and cls in block["c"][0][1]


def visible(blocks):
    """紙面に出るブロックだけを返す（todo とコメントを除く）"""
    return [b for b in blocks if not is_div(b, "todo") and not (b["t"] == "RawBlock" and b["c"][0] == "html")]


def check_slide(slide, src_dir, summary_dir, msgs):
    where = label(slide)
    slide["todos"], slide["sources"] = [], []
    seen = set()

    def once(key, text, error=False):
        if key not in seen:
            seen.add(key)
            (msgs.error if error else msgs.warn)(where, text)

    def visit(node, depth):
        t, c = node["t"], node.get("c")
        if t == "Div":
            classes = c[0][1]
            if "todo" in classes:
                slide["todos"].append(" ".join(stringify(c[1]).split()))
            for cls in classes:
                if cls not in DIV_CLASSES:
                    once(("div", cls), f"囲み `::: {cls}` は記入形式に無い．中身をそのまま出した")
        elif t == "Span":
            for cls in c[0][1]:
                if cls not in SPAN_CLASSES:
                    once(("span", cls), f"印 `{{.{cls}}}` は記入形式に無い．文字をそのまま出した")
        elif t in ("BulletList", "OrderedList") and depth > MAX_LIST_DEPTH:
            once("depth", f"箇条書きが階層 {depth} まである．記入形式は階層 {MAX_LIST_DEPTH} まで")
        elif t == "Header":
            once("header", f"見出し {c[0]}「{stringify(c[2]).strip()}」がある．スライドの題は `## ` で書く")
        elif t == "Str" and c.startswith(":::"):
            once("fence", "`:::` を囲みとして読めず，文字として紙面に出た")
        elif t == "Link" and not c[2][0].strip():
            once(("link", stringify(c[1])), f"リンク「{stringify(c[1])}」の宛先が空")
        elif t == "Image":
            path = c[2][0]
            if not re.match(r"[a-z][a-z0-9+.-]*:", path) and not (src_dir / path).is_file():
                once(("image", path), f"画像 `{path}` が無い", error=True)
        elif t == "RawBlock" and c[0] == "html":
            m = re.fullmatch(r"<!--\s*block:\s*(.+?)\s*-->", c[1].strip(), flags=re.S)
            if m:
                name = m.group(1).strip("`")
                slide["sources"].append(name)
                if not (summary_dir / name / f"{name}.md").is_file():
                    once(("block", name), f"元のブロック `{name}` が `{summary_dir.name}/` に無い", error=True)

    walk(slide["blocks"], visit)

    shown = visible(slide["blocks"])
    if any(is_div(b, "center") for b in shown) and len(shown) > 1:
        msgs.warn(where, "`::: center` のスライドに，囲みの外の文がある")
    for todo in slide["todos"]:
        msgs.warn(where, f"未処理の `::: todo`：{todo}")


# ---------- 組版 ----------

def run_pandoc(text, args, cwd):
    return subprocess.run(["pandoc", "-f", "markdown", *args], input=text, capture_output=True, text=True, cwd=cwd)


def state_hash(build):
    h = hashlib.sha256()
    for ext in ("aux", "nav", "toc"):
        p = build / f"{JOB}.{ext}"
        h.update(p.read_bytes() if p.exists() else b"")
    return h.hexdigest()


def run_lualatex(build, cwd):
    """lualatex を，補助ファイルが落ち着くまで回す．(成否, 回した回数) を返す"""
    cmd = ["lualatex", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error",
           f"-output-directory={build}", str(build / f"{JOB}.tex")]
    for run in range(1, MAX_RUNS + 1):
        before = state_hash(build)
        done = subprocess.run(cmd, capture_output=True, cwd=cwd)
        if done.returncode != 0:
            return False, run
        if state_hash(build) == before:
            break
    return True, run


def read_log(build):
    p = build / f"{JOB}.log"
    if not p.exists():
        return ""
    # ログは 79 桁で折られる．折り目を繋いでから読む
    return re.sub(r"(?<=.{79})\n", "", p.read_text(encoding="utf-8", errors="replace"))


def log_errors(log):
    """ログから，誤りの行とその続きを抜き出す"""
    out, lines = [], log.splitlines()
    for i, line in enumerate(lines):
        if "Fatal error occurred" in line:
            continue
        if line.startswith("!") or re.match(r"\S+?:\d+: ", line):
            out.append(" / ".join(s.strip() for s in lines[i:i + 3] if s.strip())[:300])
    return out[:5]


def check_overflow(log, slides, msgs):
    """ログの溢れを，直前の印（@@slide N）のスライドに対応させて警告にする"""
    by_n = {s["n"]: s for s in slides}
    current, worst = None, {}
    for line in log.splitlines():
        if line.startswith(SLIDE_MARK):
            current = int(line[len(SLIDE_MARK):].strip() or 0)
            continue
        m = re.match(r"Overfull \\([vh])box \(([\d.]+)pt too (?:high|wide)\)", line)
        if m and current in by_n:
            kind, size = m.group(1), float(m.group(2))
            if kind == "h" and size < OVERFULL_H_MIN:
                continue
            worst[(current, kind)] = max(size, worst.get((current, kind), 0.0))
    for (n, kind), size in sorted(worst.items()):
        side = "下" if kind == "v" else "右"
        msgs.warn(label(by_n[n]), f"中身がスライドの{side}に {size:.0f} pt 溢れている")


# ---------- 検査結果 ----------

def cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def write_check(path, slides, msgs, pages, made):
    def section(title, items):
        out = [f"## {title}", ""]
        if not items:
            return out + ["無い", ""]
        return out + [f"- {where}：{text}" for where, text in items] + [""]

    todos = sum(len(s.get("todos", [])) for s in slides)
    lines = [
        "# スライドの検査結果", "",
        "`tools/slides.py` が作る．手で編集しない", "",
        f"- スライド {len(slides)} 枚（表紙を除く）．PDF は{'出した' if made else '出せなかった（前に出した slides.pdf があれば，古いまま残る）'}"
        + (f"（{pages} 頁）" if made and pages else ""),
        f"- 誤り {len(msgs.errors)} 件，警告 {len(msgs.warnings)} 件．未処理の `::: todo` {todos} 件", "",
    ]
    lines += section("誤り", msgs.errors) + section("警告", msgs.warnings)
    lines += ["## スライドの一覧", "", "| 番号 | 題 | 元のブロック | 未処理の todo |", "|---|---|---|---|"]
    for s in slides:
        title = s["title"] or label(s).split("「", 1)[1].rstrip("」")
        sources = "，".join(f"`{n}`" for n in s.get("sources", [])) or "無い"
        lines.append(f"| {s['n']} | {cell(title)} | {sources} | {len(s.get('todos', [])) or '無い'} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------- 入口 ----------

def main(argv):
    src = Path(argv[1]).resolve() if len(argv) > 1 else HERE.parent / "slides" / "slides.md"
    out = Path(argv[2]).resolve() if len(argv) > 2 else HERE.parent / "out" / "slides"
    build = out / "build"
    summary_dir = src.parent.parent / "summary"
    msgs = Messages()

    for tool in ("pandoc", "lualatex"):
        if not shutil.which(tool):
            print(f"{tool} が無い", file=sys.stderr)
            return 1
    build.mkdir(parents=True, exist_ok=True)

    # 下読み
    front, body = split_frontmatter(src.read_text(encoding="utf-8"))
    text = "\n".join(front) + "\n\n" + pad_fences(cut_preamble(body, msgs))

    # 検査：pandoc が読んだ構文木を見る（フィルタを通す前）
    slides, made, pages = [], False, 0
    tree = run_pandoc(text, ["-t", "json"], src.parent)
    if tree.returncode != 0:
        msgs.error("全体", f"pandoc が読めなかった：{tree.stderr.strip()[:300]}")
    else:
        doc = json.loads(tree.stdout)
        for key in ("title", "author", "date"):
            if key not in doc["meta"]:
                msgs.warn("表紙", f"frontmatter に `{key}` が無い")
        slides = split_slides(doc["blocks"], msgs)
        for s in slides:
            check_slide(s, src.parent, summary_dir, msgs)

        # 組版
        tex = run_pandoc(text, ["-t", "beamer", "--standalone", "--slide-level=2",
                                f"--lua-filter={FILTER}", f"--include-in-header={STYLE}",
                                *style_variables(), "-o", str(build / f"{JOB}.tex")], src.parent)
        if tex.returncode != 0:
            msgs.error("全体", f"pandoc が TeX を作れなかった：{tex.stderr.strip()[:300]}")
        else:
            ok, runs = run_lualatex(build, src.parent)
            log = read_log(build)
            if ok and (build / f"{JOB}.pdf").exists():
                shutil.copyfile(build / f"{JOB}.pdf", out / f"{JOB}.pdf")
                made = True
                m = re.search(r"Output written on .*?\((\d+) pages?", log)
                pages = int(m.group(1)) if m else 0
                check_overflow(log, slides, msgs)
            else:
                for line in log_errors(log) or ["ログに誤りの行が無い"]:
                    msgs.error("組版", f"lualatex が失敗した：`{line}`（ログは `build/{JOB}.log`）")

    write_check(out / "check.md", slides, msgs, pages, made)
    print(f"スライド {len(slides)} 枚，誤り {len(msgs.errors)} 件，警告 {len(msgs.warnings)} 件")
    print(f"  {out / (JOB + '.pdf')}" if made else "  PDF は出せなかった")
    print(f"  {out / 'check.md'}")
    return 1 if msgs.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
