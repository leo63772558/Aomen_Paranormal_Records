from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT

root = Path(r"D:\Macau_Bus\macau-bus-plan")
doc = Document()
doc.core_properties.title = "8号巴士 澳门末班车 参赛策划案"
doc.core_properties.subject = "前五分钟的玩法、分工与验收"
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin, sec.bottom_margin = Inches(.75), Inches(.65)
sec.left_margin = sec.right_margin = Inches(.78)

def font(obj, size, color="20262C", bold=None):
    obj.font.name = "Microsoft YaHei"
    obj.font.size = Pt(size)
    obj.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        obj.font.bold = bold
    rpr = obj._element.get_or_add_rPr()
    rpr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

for name, size, color, bold in [("Normal", 11, "20262C", False), ("Title", 27, "000000", True), ("Subtitle", 11, "000000", False), ("Heading 1", 21, "000000", True), ("Heading 2", 14, "000000", True)]:
    style = doc.styles[name]
    font(style, size, color, bold)
    fmt = style.paragraph_format
    fmt.space_before = Pt(0 if name in {"Title","Normal","Subtitle","Heading 1"} else 12)
    fmt.space_after = Pt(8 if name in {"Title","Heading 1","Subtitle"} else 6)
    fmt.line_spacing = 1.34
    fmt.widow_control = True

def element(name, **attrs):
    el = OxmlElement("w:" + name)
    for k, v in attrs.items():
        el.set(qn("w:" + k), str(v))
    return el

def hyperlink(p, label, url):
    link = element("hyperlink")
    link.set(qn("r:id"), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
    r = element("r")
    rp = element("rPr")
    rp.append(element("color", val="295370"))
    rp.append(element("u", val="single"))
    r.append(rp)
    t = element("t")
    t.text = label
    r.append(t)
    link.append(r)
    p._p.append(link)

def table(rows):
    headers = rows[0]
    widths = {"原案设计":[1.35,2.25,3.34], "当前线索":[2.06,1.22,1.86,1.8],
              "目标时间":[1.41,2.82,2.71], "模块":[1.53,5.41], "岗位":[1.38,2.48,3.08],
              "评审权重":[1.26,2.27,3.41]}[headers[0]]
    tab = doc.add_table(rows=len(rows), cols=len(headers))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    for col, width in zip(tab.columns, widths):
        col.width = Inches(width)
    pr = tab._tbl.tblPr
    borders = element("tblBorders")
    for side in ("top","left","bottom","right","insideH","insideV"):
        borders.append(element(side, val="single", sz=5, color="D9D9D9"))
    pr.append(borders)
    margins = element("tblCellMar")
    for side, size in [("top",85),("bottom",85),("left",110),("right",110)]:
        margins.append(element(side, w=size, type="dxa"))
    pr.append(margins)
    for idx, (row, data) in enumerate(zip(tab.rows, rows)):
        row._tr.get_or_add_trPr().append(element("cantSplit"))
        if idx == 0:
            row._tr.get_or_add_trPr().append(element("tblHeader"))
        for col, (cell, value, width) in enumerate(zip(row.cells, data, widths)):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if idx == 0 or idx % 2 == 0:
                cell._tc.get_or_add_tcPr().append(element("shd", fill="293944" if idx == 0 else "F2F6F8"))
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.24
            p.paragraph_format.keep_with_next = idx == 0
            font(p.add_run(value), 10.5, "FFFFFF" if idx == 0 else "20262C", idx == 0 or col == 0)
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.line_spacing = 1
    font(gap.add_run(" "), 4)

footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
font(footer.add_run("8号巴士   /   "), 9, "526571")
footer._p.append(element("fldSimple", instr="PAGE"))

rows = []
is_first = True
for raw in (root / "plan.txt").read_text(encoding="utf-8-sig").splitlines():
    line = raw.strip()
    if line.startswith("|"):
        cells = [x.strip() for x in line.strip("|").split("|")]
        if cells[0] == "岗位" and rows:
            table(rows)
            rows = []
        rows.append(cells)
        continue
    if rows:
        table(rows)
        rows = []
    if line == "===":
        doc.add_page_break()
    elif line.startswith("# "):
        doc.add_paragraph(line[2:], "Title" if is_first else "Heading 1")
        is_first = False
    elif line.startswith("## "):
        doc.add_paragraph(line[3:], "Heading 2")
    elif line.startswith("@ "):
        doc.add_paragraph(line[2:], "Subtitle")
    elif " | https://" in line:
        label, url = line.split(" | ", 1)
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        font(p.add_run(label + "  "), 10)
        hyperlink(p, "查看来源", url)
    elif line:
        doc.add_paragraph(line)
doc.save(root / "8号巴士_澳门末班车_参赛策划案V2.docx")

