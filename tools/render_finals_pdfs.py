"""Render all Markdown reading docs in finals_pack/01_决赛答辩与游戏展/ into clean print-ready PDFs.

Keeps all .md files untouched for AI Agents & GitHub diffing, while generating
WeChat/mobile-friendly PDFs inside finals_pack/01_决赛答辩与游戏展/PDF阅读版/.
Zero external Python dependencies — uses stdlib + headless Edge/Chrome.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "finals_pack" / "01_决赛答辩与游戏展"
OUT_DIR = SRC_DIR / "PDF阅读版"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]

CSS = """
@page {
  size: A4;
  margin: 14mm 14mm 16mm 14mm;
}
* { box-sizing: border-box; }
body {
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  color: #1c2420;
  background: #ffffff;
  font-size: 9.8pt;
  line-height: 1.66;
  margin: 0;
  word-break: normal;
  overflow-wrap: break-word;
}
.doc-banner {
  background: linear-gradient(145deg, #0d2018 0%, #173628 65%, #0f251b 100%);
  color: #f5edd6;
  border-radius: 6px;
  border-left: 5px solid #c7a65e;
  padding: 16px 20px 14px 20px;
  margin-bottom: 16px;
}
.doc-banner .kicker {
  font-size: 8.2pt;
  letter-spacing: 1.6px;
  color: #e4c986;
  margin-bottom: 4px;
}
.doc-banner h1 {
  font-family: "STZhongsong", "SimSun", "Microsoft YaHei", serif;
  font-size: 17.5pt;
  line-height: 1.32;
  color: #fff8e3;
  margin: 0;
  border: none;
  padding: 0;
}
h2 {
  font-family: "STZhongsong", "SimSun", "Microsoft YaHei", serif;
  font-size: 12.6pt;
  color: #113224;
  border-left: 4px solid #b89448;
  padding-left: 9px;
  margin: 18px 0 8px 0;
  page-break-after: avoid;
}
h3 {
  font-size: 10.6pt;
  color: #1d4a36;
  margin: 13px 0 5px 0;
  page-break-after: avoid;
}
h4 {
  font-size: 9.8pt;
  color: #2b5a44;
  margin: 10px 0 4px 0;
  page-break-after: avoid;
}
p {
  margin: 5px 0 7px 0;
}
blockquote {
  margin: 8px 0 10px 0;
  padding: 8px 12px;
  background: #f5f7f5;
  border-left: 3.5px solid #b89448;
  border-radius: 0 4px 4px 0;
  color: #26332c;
  font-size: 9.3pt;
  page-break-inside: avoid;
}
blockquote p { margin: 3px 0; }
ul, ol {
  margin: 4px 0 8px 0;
  padding-left: 20px;
}
li {
  margin: 2.5px 0;
}
li.task-item {
  list-style: none;
  margin-left: -16px;
}
.task-box {
  display: inline-block;
  width: 11px;
  text-align: center;
  color: #195138;
  font-weight: bold;
  margin-right: 4px;
}
code {
  font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
  font-size: 8.6pt;
  background: #eef2ef;
  color: #15402d;
  padding: 1px 4px;
  border-radius: 3px;
}
pre {
  background: #12211a;
  color: #e9f0ea;
  padding: 10px 12px;
  border-radius: 5px;
  overflow-x: hidden;
  white-space: pre-wrap;
  font-family: Consolas, "Cascadia Mono", "Courier New", monospace;
  font-size: 8.3pt;
  line-height: 1.5;
  margin: 8px 0 10px 0;
  page-break-inside: avoid;
}
pre code {
  background: none;
  color: inherit;
  padding: 0;
  font-size: inherit;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8px 0 12px 0;
  font-size: 8.7pt;
  line-height: 1.52;
}
thead {
  display: table-header-group;
}
tr {
  page-break-inside: avoid;
}
th {
  background: #143627;
  color: #f7eed6;
  font-weight: 600;
  padding: 6px 7px;
  border: 1px solid #264d3b;
  text-align: left;
}
td {
  padding: 5.5px 7px;
  border: 1px solid #d2dcd5;
  vertical-align: top;
}
tbody tr:nth-child(even) td {
  background: #f7f9f7;
}
hr {
  border: none;
  border-top: 1px solid #d5ded7;
  margin: 12px 0;
}
a {
  color: #185c3e;
  text-decoration: none;
  border-bottom: 1px dotted #8cb09c;
}
strong { color: #0e271c; }
del { color: #7a857e; }
.footer-note {
  margin-top: 18px;
  padding-top: 8px;
  border-top: 1px solid #d8e0da;
  font-size: 8pt;
  color: #64736a;
  text-align: right;
}
"""


def find_browser() -> Path:
    for path in BROWSER_CANDIDATES:
        if path.is_file():
            return path
    raise FileNotFoundError("Microsoft Edge or Google Chrome not found for PDF rendering.")


def _soft_break_long_token(escaped_text: str) -> str:
    """Allow long paths and URLs to wrap cleanly at slashes without squashing short table tokens."""
    if len(escaped_text) <= 22:
        return escaped_text
    out = escaped_text.replace("/", "/<wbr>")
    return out


def format_inline(text: str) -> str:
    """Convert inline Markdown syntax safely to HTML while preserving explicit <br>."""
    placeholders: dict[str, str] = {}

    def stash(raw_html: str) -> str:
        key = f"\uE000PH{len(placeholders)}\uE001"
        placeholders[key] = raw_html
        return key

    # Inline code spans first so literal syntax inside backticks is never parsed as links/HTML
    def _code_repl(m: re.Match[str]) -> str:
        escaped = _soft_break_long_token(html.escape(m.group(1)))
        return stash(f"<code>{escaped}</code>")

    text = re.sub(r"`([^`]+)`", _code_repl, text)

    # Preserve <br> / <br/> tags before HTML-escaping
    text = re.sub(r"<br\s*/?>", lambda _: stash("<br>"), text, flags=re.IGNORECASE)

    # Autolinks <https://...>
    def _autolink_repl(m: re.Match[str]) -> str:
        url = m.group(1)
        esc = html.escape(url, quote=True)
        return stash(f'<a href="{esc}">{_soft_break_long_token(esc)}</a>')

    text = re.sub(r"<(https?://[^>]+)>", _autolink_repl, text)

    # Markdown links [label](url) — label may contain already-stashed code placeholders
    def _mdlink_repl(m: re.Match[str]) -> str:
        label = format_inline_no_links(m.group(1))
        url = m.group(2).strip()
        if url.startswith(("http://", "https://")):
            esc_url = html.escape(url, quote=True)
            return stash(f'<a href="{esc_url}">{label}</a>')
        return stash(f"<strong>{label}</strong>")

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _mdlink_repl, text)

    # Escape remaining text
    text = html.escape(text)

    # Bare URLs
    def _bare_url_repl(m: re.Match[str]) -> str:
        esc = m.group(1)
        return f'<a href="{esc}">{_soft_break_long_token(esc)}</a>'

    text = re.sub(r"(https?://[^\s<>&\"'）)，。；！？]+)", _bare_url_repl, text)

    # Strikethrough, bold, italic
    text = re.sub(r"~~(.+?)~~", r"<del>\1</del>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)

    # Restore in reverse insertion order so nested placeholders (e.g. code inside links) fully expand
    for key, val in reversed(list(placeholders.items())):
        text = text.replace(key, val)

    if "\uE000" in text or "\uE001" in text:
        raise RuntimeError(f"Unexpanded placeholder leaked in rendered HTML: {text!r}")
    return text


def format_inline_no_links(text: str) -> str:
    placeholders: dict[str, str] = {}

    def stash(raw_html: str) -> str:
        key = f"\uE000NL{len(placeholders)}\uE001"
        placeholders[key] = raw_html
        return key

    text = re.sub(
        r"`([^`]+)`",
        lambda m: stash(f"<code>{_soft_break_long_token(html.escape(m.group(1)))}</code>"),
        text,
    )
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", text)
    for key, val in reversed(list(placeholders.items())):
        text = text.replace(key, val)
    return text


def split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def is_table_sep(line: str) -> bool:
    s = line.strip()
    if "|" not in s:
        return False
    cells = split_table_row(s)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def parse_table_aligns(line: str) -> list[str]:
    aligns: list[str] = []
    for c in split_table_row(line):
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    return aligns


def render_speech_script_html(md_text: str) -> str:
    """Bespoke large-font, pure P1-P19 print/mobile speech script layout."""
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    cards: list[tuple[str, list[str]]] = []
    cur_title = ""
    cur_lines: list[str] = []

    for raw in lines:
        s = raw.strip()
        if s.startswith("### "):
            if cur_title:
                cards.append((cur_title, cur_lines))
            cur_title = s[4:].strip()
            cur_lines = []
        elif cur_title and s and s != "---":
            if s.startswith(">"):
                s = re.sub(r"^>\s?", "", s)
            if s:
                cur_lines.append(s)
    if cur_title:
        cards.append((cur_title, cur_lines))

    card_html: list[str] = []
    for title, body_lines in cards:
        if "静音放片" in title:
            role_cls = "role-video"
        elif "· 洪鈿琰" in title:
            role_cls = "role-hong"
        else:
            role_cls = "role-li"
        paras_list: list[str] = []
        for ln in body_lines:
            rendered = format_inline(ln)
            rendered = re.sub(
                r"<strong>(【(?:李丞渊|洪鈿琰|静音放片)】)</strong>",
                r'<span class="spk-pill">\1</span>',
                rendered,
            )
            paras_list.append(f"<p>{rendered}</p>")
        paras = "".join(paras_list)
        card_html.append(
            f'<section class="speech-card {role_cls}">'
            f'<div class="card-head">{format_inline(title)}</div>'
            f'<div class="card-body">{paras}</div>'
            "</section>"
        )

    speech_css = """
@page {
  size: A4;
  margin: 10mm 11mm 11mm 11mm;
}
* { box-sizing: border-box; }
body {
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  color: #161f1a;
  background: #ffffff;
  margin: 0;
}
.top-head {
  background: #133124;
  color: #f8f1dc;
  border-left: 6px solid #c7a65e;
  border-radius: 6px;
  padding: 10px 15px;
  margin-bottom: 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
.top-head h1 {
  font-family: "STZhongsong", "SimSun", "Microsoft YaHei", serif;
  font-size: 14.8pt;
  margin: 0;
  color: #fff9e8;
  white-space: nowrap;
}
.top-head .sub {
  font-size: 10pt;
  color: #e4c986;
  font-weight: 600;
  white-space: nowrap;
}
.speech-card {
  border: 1.2px solid #d5ded8;
  border-left-width: 6px;
  border-radius: 7px;
  padding: 9px 13px 10px 13px;
  margin-bottom: 10px;
  background: #fbfcfb;
  page-break-inside: avoid;
}
.role-li { border-left-color: #195c41; }
.role-video { border-left-color: #b88424; background: #fcf9f0; }
.role-hong { border-left-color: #9e2f26; background: #fdf9f8; }
.card-head {
  font-size: 12pt;
  font-weight: 700;
  padding-bottom: 4px;
  margin-bottom: 6px;
  border-bottom: 1px dashed #d3dcd6;
}
.role-li .card-head { color: #134a34; }
.role-video .card-head { color: #8c5f12; }
.role-hong .card-head { color: #8b221a; }
.card-body p {
  font-size: 14.0pt;
  line-height: 1.70;
  margin: 4px 0;
  color: #151d18;
}
.spk-pill {
  display: inline-block;
  font-size: 11.2pt;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
  margin-right: 5px;
  vertical-align: 1px;
}
.role-li .spk-pill { background: #e3efe9; color: #124a33; border: 1px solid #b5d1c3; }
.role-video .spk-pill { background: #f5ebd2; color: #82560c; border: 1px solid #dfc58a; }
.role-hong .spk-pill { background: #f7e4e2; color: #8a2018; border: 1px solid #dfb6b2; }
.card-body strong {
  color: #0b261b;
  background: #fff3c4;
  padding: 0 3px;
  border-radius: 2px;
}
.card-body em {
  font-style: normal;
  font-size: 11.4pt;
  color: #5b6961;
}
"""
    return (
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<title>《澳诡实录》终期答辩双人演讲稿（P1–P19）</title>"
        f"<style>{speech_css}</style></head><body>"
        '<div class="top-head">'
        "<h1>《澳诡实录》终期答辩双人演讲稿（P1–P19）</h1>"
        '<div class="sub">李丞渊 P1–P15 ｜ 洪鈿琰 P16–P19</div>'
        "</div>"
        f"{''.join(card_html)}"
        "</body></html>"
    )


def md_to_html(md_text: str, filename: str) -> str:
    if filename.startswith("09_"):
        return render_speech_script_html(md_text)
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    doc_title = filename
    body_parts: list[str] = []
    i = 0
    n = len(lines)
    first_h1_consumed = False

    def close_lists(stack: list[str]) -> None:
        while stack:
            body_parts.append(f"</{stack.pop()}>")

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            body_parts.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            body_parts.append("<hr>")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            level = len(hm.group(1))
            raw_heading = hm.group(2).strip()
            if level == 1 and not first_h1_consumed:
                first_h1_consumed = True
                doc_title = re.sub(r"[`*_]", "", raw_heading)
                body_parts.append(
                    '<div class="doc-banner">'
                    '<div class="kicker">《澳诡实录》 · 菜農子弟 · 决赛备赛阅读版 PDF</div>'
                    f"<h1>{format_inline(raw_heading)}</h1>"
                    "</div>"
                )
            else:
                tag = f"h{min(level, 4)}"
                body_parts.append(f"<{tag}>{format_inline(raw_heading)}</{tag}>")
            i += 1
            continue

        # Blockquote (collect contiguous '>' lines)
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            # Group paragraphs inside blockquote on blank lines
            q_paras: list[str] = []
            buf: list[str] = []
            for ql in q_lines:
                if not ql.strip():
                    if buf:
                        q_paras.append("<br>".join(format_inline(x) for x in buf))
                        buf = []
                else:
                    buf.append(ql)
            if buf:
                q_paras.append("<br>".join(format_inline(x) for x in buf))
            inner = "".join(f"<p>{p}</p>" for p in q_paras)
            body_parts.append(f"<blockquote>{inner}</blockquote>")
            continue

        # Table (header + separator + rows)
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = split_table_row(line)
            aligns = parse_table_aligns(lines[i + 1])
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1
            thead = "".join(
                f'<th style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">'
                f"{format_inline(h)}</th>"
                for idx, h in enumerate(headers)
            )
            tbody_rows: list[str] = []
            for r in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">'
                    f"{format_inline(r[idx] if idx < len(r) else '')}</td>"
                    for idx in range(len(headers))
                )
                tbody_rows.append(f"<tr>{tds}</tr>")
            body_parts.append(f"<table><thead><tr>{thead}</tr></thead><tbody>{''.join(tbody_rows)}</tbody></table>")
            continue

        # Lists (unordered, ordered, task checkboxes, nested)
        list_match = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if list_match:
            items: list[tuple[int, str, str]] = []
            while i < n:
                cur = lines[i]
                lm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", cur)
                if lm:
                    indent = len(lm.group(1).replace("\t", "  "))
                    kind = "ol" if lm.group(2).endswith(".") else "ul"
                    items.append((indent, kind, lm.group(3)))
                    i += 1
                elif cur.strip() and cur.startswith(("  ", "\t")) and items:
                    # Continuation line of previous list item (including blockquote inside list)
                    prev_indent, prev_kind, prev_text = items[-1]
                    cont = cur.strip()
                    if cont.startswith(">"):
                        cont = re.sub(r"^>\s?", "", cont)
                        items[-1] = (prev_indent, prev_kind, prev_text + "<br>" + cont)
                    else:
                        items[-1] = (prev_indent, prev_kind, prev_text + "<br>" + cont)
                    i += 1
                else:
                    break

            # Emit nested HTML lists
            stack: list[tuple[int, str]] = []
            for indent, kind, raw_text in items:
                while stack and indent < stack[-1][0]:
                    body_parts.append(f"</{stack.pop()[1]}>")
                if not stack or indent > stack[-1][0]:
                    stack.append((indent, kind))
                    body_parts.append(f"<{kind}>")
                elif stack[-1][1] != kind:
                    body_parts.append(f"</{stack.pop()[1]}>")
                    stack.append((indent, kind))
                    body_parts.append(f"<{kind}>")

                tm = re.match(r"^\[([ xX])\]\s+(.*)$", raw_text)
                if tm:
                    mark = "☑" if tm.group(1).lower() == "x" else "☐"
                    body_parts.append(
                        f'<li class="task-item"><span class="task-box">{mark}</span>{format_inline(tm.group(2))}</li>'
                    )
                else:
                    body_parts.append(f"<li>{format_inline(raw_text)}</li>")
            while stack:
                body_parts.append(f"</{stack.pop()[1]}>")
            continue

        # Regular paragraph
        para_lines: list[str] = []
        while i < n:
            cur = lines[i]
            cs = cur.strip()
            if (
                not cs
                or cs.startswith(("```", "#", ">"))
                or re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", cs)
                or re.match(r"^(\s*)([-*]|\d+\.)\s+", cur)
                or ("|" in cs and i + 1 < n and is_table_sep(lines[i + 1]))
            ):
                break
            para_lines.append(cs)
            i += 1
        body_parts.append(f"<p>{'<br>'.join(format_inline(p) for p in para_lines)}</p>")

    body_parts.append(
        f'<div class="footer-note">源文件：{html.escape(filename)} ｜ 与 GitHub 仓库 main 分支 Markdown 源码同步生成</div>'
    )

    return (
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
        f"<title>{html.escape(doc_title)}</title>"
        f"<style>{CSS}</style></head><body>{''.join(body_parts)}</body></html>"
    )


def main() -> None:
    browser = find_browser()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    md_files = sorted(SRC_DIR.glob("*.md"))
    if not md_files:
        raise RuntimeError(f"No markdown files found in {SRC_DIR}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for md_path in md_files:
            md_text = md_path.read_text(encoding="utf-8")
            html_content = md_to_html(md_text, md_path.name)
            html_path = tmp_dir / f"{md_path.stem}.html"
            html_path.write_text(html_content, encoding="utf-8")
            pdf_path = OUT_DIR / f"{md_path.stem}.pdf"
            cmd = [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path.resolve()}",
                html_path.resolve().as_uri(),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
            kb = pdf_path.stat().st_size / 1024.0
            print(f"OK  {pdf_path.name} ({kb:.1f} KB)")


if __name__ == "__main__":
    main()
