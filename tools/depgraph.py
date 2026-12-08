#!/usr/bin/env python3
"""人のまとめ（summary/）から，検査結果と依存図を出す．書式は ../README.md

使い方: python3 tools/depgraph.py [<まとめの根>] [<出力フォルダ>]
        省いた時は，この道具の隣の ../summary と ../out
出す物: check.md（検査結果と，読めなかった内容の一覧），graph.html（操作できる図．見た目・配置・操作は graph_template.html），
      vendor/katex/（tools/vendor/katex/ の写し）
要る物: python3（標準ライブラリだけ），pandoc（.md の本文を HTML にする）
      数式は KaTeX で組む．正本は tools/vendor/katex/ で，出力フォルダへ写して graph.html と同じフォルダの下から読む
      （ブラウザによっては，file:// で開いた頁が親フォルダのフォントを読めないため）．添付は複製せず，graph.html から相対パスで引く
読む物: <まとめの根>/<名前>/<名前>.md を持つフォルダを 1 ブロックとする．他のフォルダは読まない
"""
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "graph_template.html"
KATEX = HERE / "vendor" / "katex"
TITLE = "依存図"

# 節．この順に書く．ここに無い見出しは，読まずに check.md に出す
SECTIONS = ["属性", "要約", "前提", "導出", "主張", "検証", "添付"]
OPTIONAL_SECTIONS = {"要約"}  # 無い時は警告にして，ブロック名で代える
NONE_WORDS = {"", "なし", "- なし"}

# 属性と色．図の並び（上から下，同じ段の中では左から右）もこの順．ここに無い属性は警告にして，最後の色で出す
ATTRS = [("共通認識", "#6b7280"), ("定義", "#1b64be"), ("結果", "#00b894"), ("解釈", "#c2408a")]
UNKNOWN_ATTR_COLOR = "#9ca3af"
# ダークモードでの属性の色．地が暗いので，灰と青だけ明るい段に変える（有彩の 3 色は全ての対で見分けられる組）
ATTRS_DARK = {"共通認識": "#9aa3ae", "定義": "#2f7fe0", "結果": "#00b894", "解釈": "#c2408a"}
UNKNOWN_ATTR_COLOR_DARK = "#8b93a0"

# 検証レベル（確度）．低い順．ブロックの確度は，検証の行の中で最も高い段
LEVELS = [
    {"level": 0, "name": "未検証", "color": "#dc3c3d"},
    {"level": 1, "name": "手計算・数値計算", "color": "#fbb315"},
    {"level": 2, "name": "文献・定義との一致，機械検証", "color": "#0aac23"},
]
# 検証の方法 → 段．上から順に当てる．どれにも当たらない方法は警告にして，段 0 とする
METHOD_RULES = [
    (r"機械検証", 2),
    (r"標準的な(文献|定義)との一致", 2),
    (r"手計算", 1),
    (r"数値計算", 1),
]
UNVERIFIED = "未検証"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}


class Messages:
    def __init__(self):
        self.errors, self.warnings, self.infos = [], [], []

    def error(self, where, text):
        self.errors.append((where, text))

    def warn(self, where, text):
        self.warnings.append((where, text))

    def info(self, where, text):
        self.infos.append((where, text))


# ---------- .md を読む ----------

def split_sections(text):
    """(見出し 1, 見出し 1 と最初の節の間の文, [(節の名前, 本文)]) を返す"""
    h1, preamble, sections, cur = None, [], [], None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = [line[3:].strip(), []]
            sections.append(cur)
        elif cur is not None:
            cur[1].append(line)
        elif h1 is None and line.startswith("# "):
            h1 = line[2:].strip()
        else:
            preamble.append(line)
    return h1, "\n".join(preamble).strip(), [(n, "\n".join(b).strip()) for n, b in sections]


def bullets(body):
    """箇条書きを項目の並びにする．(項目, 箇条書きの外の行) を返す．字下げした続きの行は前の項目に足す"""
    items, rest = [], []
    for line in body.splitlines():
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif line.strip() and items and line[:1] in " \t":
            items[-1] += "\n" + line.strip()
        elif line.strip():
            rest.append(line.strip())
    return items, rest


def is_none(body):
    return body.strip() in NONE_WORDS


def method_level(method):
    for pattern, level in METHOD_RULES:
        if re.search(pattern, method):
            return level
    return None


def read_block(folder: Path, msgs: Messages):
    name = folder.name
    path = folder / f"{name}.md"
    h1, preamble, sections = split_sections(path.read_text(encoding="utf-8"))
    if h1 != name:
        msgs.warn(name, f"見出し 1（`{h1}`）がフォルダ名と違う．図にはフォルダ名を出す")
    if preamble:
        msgs.warn(name, f"見出し 1 と最初の節の間の文を読まなかった：{preamble[:60]}")
    sec = {}
    for sname, body in sections:
        if sname not in SECTIONS:
            msgs.warn(name, f"節「{sname}」は書式に無いので読まなかった")
        elif sname in sec:
            msgs.error(name, f"節「{sname}」が 2 つある．後の方を読まなかった")
        else:
            sec[sname] = body
    for sname in SECTIONS:
        if sname not in sec:
            if sname in OPTIONAL_SECTIONS:
                msgs.warn(name, f"節「{sname}」が無い．ブロック名で代える")
            else:
                msgs.error(name, f"節「{sname}」が無い")

    attr = " ".join(sec.get("属性", "").split())
    if attr and attr not in [a for a, _ in ATTRS]:
        msgs.warn(name, f"属性「{attr}」は語彙に無い（{'・'.join(a for a, _ in ATTRS)}）")

    # 前提：バッククォートで囲んだ名前はブロックへの参照．他は地の文
    premises = []
    body = sec.get("前提", "")
    if not is_none(body):
        items, rest = bullets(body)
        for item in items + rest:
            refs = re.findall(r"`([^`]+)`", item)
            if refs:
                premises += [{"ref": r} for r in refs]
                left = re.sub(r"`[^`]+`", "", item).strip(" ，,、")
                if left:
                    msgs.warn(name, f"前提の行のうち，ブロック名の他の文を読まなかった：{left}")
            else:
                premises.append({"text": item})

    # 検証：「検証者, 方法」
    records = []
    body = sec.get("検証", "")
    if not is_none(body) and body.strip() != UNVERIFIED:
        items, rest = bullets(body)
        for line in rest:
            msgs.warn(name, f"検証の節の，箇条書きの外の行を読まなかった：{line}")
        for item in items:
            if item == UNVERIFIED:
                continue
            m = re.match(r"\s*([^,，]+)[,，]\s*(.+)$", item, re.S)
            who, method = (m.group(1).strip(), m.group(2).strip()) if m else ("", item)
            if not m:
                msgs.warn(name, f"検証の行が「検証者, 方法」の形でない：{item}")
            level = method_level(method)
            if level is None:
                msgs.warn(name, f"検証の方法「{method}」は対応表に無い．段 0（{LEVELS[0]['name']}）とした")
                level = 0
            records.append({"who": who, "method": method, "level": level})

    # 添付：「説明 `ファイル名` …」
    attachments = []
    body = sec.get("添付", "")
    if not is_none(body):
        items, rest = bullets(body)
        for line in rest:
            msgs.warn(name, f"添付の節の，箇条書きの外の行を読まなかった：{line}")
        for item in items:
            files = re.findall(r"`([^`]+)`", item)
            label = " ".join(re.sub(r"`[^`]+`", "", item).split())
            if not files:
                msgs.warn(name, f"添付の行にファイル名（バッククォート）が無い：{item}")
            for f in files:
                if not (folder / f).is_file():
                    msgs.error(name, f"添付のファイルが無い：`{f}`")
            attachments.append({"label": label, "files": files})

    listed = {f for a in attachments for f in a["files"]}
    extra = sorted(p.name for p in folder.iterdir()
                   if p.is_file() and p.name != path.name and p.name not in listed and not p.name.startswith("."))
    return {
        "id": name, "attr": attr, "summary": sec.get("要約", "").strip(),
        "premises": premises, "derivation": "" if is_none(sec.get("導出", "")) else sec.get("導出", ""),
        "claim": "" if is_none(sec.get("主張", "")) else sec.get("主張", ""),
        "verification": records, "level": max([r["level"] for r in records], default=0),
        "attachments": attachments, "extra_files": extra, "folder": folder,
    }


def load(root: Path, msgs: Messages):
    blocks, skipped = [], []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        if (folder / f"{folder.name}.md").is_file():
            blocks.append(read_block(folder, msgs))
        else:
            skipped.append(folder.name)
            if any(folder.glob("*.md")):
                msgs.warn(folder.name, f"`{folder.name}.md` が無いので，ブロックとして読まなかった（.md はある）")
    return blocks, skipped


# ---------- 依存 ----------

def analyse(blocks, msgs: Messages):
    ids = {b["id"] for b in blocks}
    edges = []
    for b in blocks:
        seen = set()
        for p in b["premises"]:
            ref = p.get("ref")
            if ref is None:
                continue
            if ref not in ids:
                p["missing"] = True
                msgs.error(b["id"], f"前提 `{ref}` という名前のブロックが無い．線を引かなかった")
            elif ref == b["id"]:
                p["missing"] = True
                msgs.error(b["id"], "前提に自分自身がある．線を引かなかった")
            elif ref in seen:
                msgs.warn(b["id"], f"前提 `{ref}` が 2 回ある")
            else:
                seen.add(ref)
                edges.append([ref, b["id"]])
    # 循環
    ins = {b["id"]: [s for s, t in edges if t == b["id"]] for b in blocks}
    state = {}

    def visit(v, path):
        state[v] = 1
        for u in ins[v]:
            if state.get(u) == 1:
                cyc = path[path.index(u):] + [u]
                msgs.error(u, "依存が循環している：" + " → ".join(f"`{x}`" for x in reversed(cyc)))
            elif u not in state:
                visit(u, path + [u])
        state[v] = 2

    for b in blocks:
        if b["id"] not in state:
            visit(b["id"], [b["id"]])
    return edges


# ---------- .md → HTML ----------

def pandoc(text, inline=False):
    r = subprocess.run(["pandoc", "-f", "markdown+east_asian_line_breaks", "-t", "html", "--katex", "--wrap=none"],
                       input=text, capture_output=True, text=True, check=True)
    html = r.stdout.strip()
    if inline:
        m = re.fullmatch(r"<p>(.*)</p>", html, re.S)
        if m and "<p>" not in m.group(1):
            html = m.group(1)
    return html


def render(blocks, out: Path):
    """図に渡すデータを作る．本文は pandoc で HTML にする（数式は span.math に TeX のまま残り，ページの側で KaTeX が組む）"""
    jobs = {}

    def want(text, inline=False):
        if text:
            jobs.setdefault((text, inline), None)
        return (text, inline)

    plan = []
    for b in blocks:
        plan.append({
            "summary": want(b["summary"] or f"`{b['id']}`", True),
            "premises": [want(p["text"], True) if "text" in p else None for p in b["premises"]],
            "derivation": want(b["derivation"]), "claim": want(b["claim"]),
            "labels": [want(a["label"], True) for a in b["attachments"]],
        })
    keys = list(jobs)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for key, html in zip(keys, pool.map(lambda k: pandoc(*k), keys)):
            jobs[key] = html

    def got(key):
        return jobs.get(key, "") if key and key[0] else ""

    data = []
    for b, p in zip(blocks, plan):
        premises = []
        for prem, key in zip(b["premises"], p["premises"]):
            if "ref" in prem:
                premises.append({"ref": prem["ref"], "missing": bool(prem.get("missing"))})
            else:
                premises.append({"html": got(key)})
        attachments = []
        for a, key in zip(b["attachments"], p["labels"]):
            files = []
            for f in a["files"]:
                path = b["folder"] / f
                files.append({"name": f, "href": quote(Path(os.path.relpath(path, out)).as_posix()),
                              "image": path.suffix.lower() in IMAGE_EXT, "missing": not path.is_file()})
            attachments.append({"label": got(key), "files": files})
        data.append({
            "id": b["id"], "attr": b["attr"], "summary": got(p["summary"]), "premises": premises,
            "derivation": got(p["derivation"]), "claim": got(p["claim"]),
            "verification": b["verification"], "level": b["level"], "attachments": attachments,
        })
    return data


# ---------- 出力 ----------

def write_html(blocks, edges, out: Path):
    attrs = [{"name": a, "color": c, "dark": ATTRS_DARK.get(a, c)} for a, c in ATTRS]
    known = {a for a, _ in ATTRS}
    for b in blocks:
        if b["attr"] not in known:
            known.add(b["attr"])
            attrs.append({"name": b["attr"], "color": UNKNOWN_ATTR_COLOR, "dark": UNKNOWN_ATTR_COLOR_DARK})
    data = {"title": TITLE, "attrs": attrs, "levels": LEVELS, "blocks": render(blocks, out), "edges": edges}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    shutil.copytree(KATEX, out / "vendor" / "katex", dirs_exist_ok=True)
    katex = "vendor/katex"
    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__TITLE__", TITLE).replace("__KATEX__", katex).replace("/*__DATA__*/", payload)
    (out / "graph.html").write_text(html, encoding="utf-8")


def write_check(blocks, edges, skipped, msgs: Messages, out: Path):
    used = {b["id"]: sum(1 for s, _ in edges if s == b["id"]) for b in blocks}
    L = ["# 検査結果", "", "`tools/depgraph.py` が作る．手で編集しない", "",
         f"- ブロック {len(blocks)} 個，線 {len(edges)} 本",
         f"- 誤り {len(msgs.errors)} 件，警告 {len(msgs.warnings)} 件", ""]
    for title, rows in (("誤り", msgs.errors), ("警告", msgs.warnings), ("情報", msgs.infos)):
        L += [f"## {title}", ""]
        L += [f"- `{w}`：{t}" for w, t in rows] or ["無い"]
        L.append("")
    L += ["## ブロックの一覧", "", "| ブロック | 属性 | 確度 | 前提（ブロック） | 前提（地の文） | 使うブロックの数 |", "|---|---|---|---|---|---|"]
    for b in blocks:
        refs = "，".join(f"`{p['ref']}`" for p in b["premises"] if "ref" in p) or "無い"
        texts = "，".join(p["text"] for p in b["premises"] if "text" in p) or "無い"
        L.append(f"| `{b['id']}` | {b['attr']} | {LEVELS[b['level']]['name']} | {refs} | {texts} | {used[b['id']]} |")
    L += ["", "## ブロックとして読まなかったフォルダ", ""]
    L += [f"- `{s}/`" for s in skipped] or ["無い"]
    L += ["", "## 添付の節に書かれていないファイル", "", "ブロックのフォルダにあるが，図からは引いていない", ""]
    rows = [f"- `{b['id']}/{f}`" for b in blocks for f in b["extra_files"]]
    L += rows or ["無い"]
    (out / "check.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    args = sys.argv[1:]
    if len(args) > 2 or any(a.startswith("-") for a in args):
        print(__doc__)
        return 2
    root = Path(args[0]).resolve() if args else (HERE.parent / "summary")
    out = Path(args[1]).resolve() if len(args) > 1 else (HERE.parent / "out")
    out.mkdir(parents=True, exist_ok=True)
    msgs = Messages()
    blocks, skipped = load(root, msgs)
    edges = analyse(blocks, msgs)
    write_html(blocks, edges, out)
    write_check(blocks, edges, skipped, msgs, out)
    print(f"ブロック {len(blocks)} 個，線 {len(edges)} 本，誤り {len(msgs.errors)} 件，警告 {len(msgs.warnings)} 件 → {out}")
    return 1 if msgs.errors else 0


if __name__ == "__main__":
    sys.exit(main())
