from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, PageBreak, Paragraph, Spacer, Table, TableStyle

root = Path(r"D:\Macau_Bus\macau-bus-plan")
for name, file in [("Yahei","msyh.ttc"),("YaheiBold","msyhbd.ttc")]:
    pdfmetrics.registerFont(TTFont(name, str(Path(r"C:\Windows\Fonts") / file), subfontIndex=0))

def style(name, size, leading, bold=False, color="#20262C", before=0, after=0):
    return ParagraphStyle(name, fontName="YaheiBold" if bold else "Yahei", fontSize=size,
        leading=leading, textColor=colors.HexColor(color), wordWrap="CJK",
        spaceBefore=before, spaceAfter=after)

styles = {
    "title":style("title",28,35,True,"#000000",after=8),
    "page":style("page",22,29,True,"#000000",after=13),
    "sub":style("sub",11,16,color="#445763",after=13),
    "h2":style("h2",14,20,True,"#000000",before=9,after=6),
    "body":style("body",11,17,after=8),
    "cell":style("cell",10,15),
    "label":style("label",10,15,True),
    "header":style("header",10,15,True,"#FFFFFF"),
    "source":style("source",10,15,after=3),
}
widths = {
    "原案设计":[95,157,248], "当前线索":[148,78,143,131], "目标时间":[99,204,197],
    "模块":[109,391], "岗位":[103,171,226], "评审权重":[88,159,253],
}

def make_table(rows):
    cells = [[Paragraph(escape(v), styles["header" if i==0 else ("label" if j==0 else "cell")])
        for j,v in enumerate(row)] for i,row in enumerate(rows)]
    tab = Table(cells, colWidths=widths[rows[0][0]], repeatRows=1, hAlign="LEFT")
    tab.setStyle(TableStyle([
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("GRID",(0,0),(-1,-1),.5,colors.HexColor("#D9D9D9")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F1F5F7")]),
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#293944")),
        ("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8),
        ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
    ]))
    return [tab, Spacer(1,8)]

parts = []
rows = []
first = True
for raw in (root / "plan.txt").read_text(encoding="utf-8-sig").splitlines():
    line = raw.strip()
    if line.startswith("|"):
        cells = [x.strip() for x in line.strip("|").split("|")]
        if cells[0] == "岗位" and rows:
            parts.extend(make_table(rows))
            rows = []
        rows.append(cells)
        continue
    if rows:
        parts.extend(make_table(rows))
        rows = []
    if line == "===":
        parts.append(PageBreak())
    elif line.startswith("# "):
        parts.append(Paragraph(escape(line[2:]), styles["title" if first else "page"]))
        first = False
    elif line.startswith("## "):
        parts.append(Paragraph(escape(line[3:]), styles["h2"]))
    elif line.startswith("@ "):
        parts.append(Paragraph(escape(line[2:]), styles["sub"]))
    elif " | https://" in line:
        label,url = line.split(" | ",1)
        parts.append(Paragraph(escape(label) + '　<a color="#295370" href="' + escape(url) + '"><u>查看来源</u></a>', styles["source"]))
    elif line:
        parts.append(Paragraph(escape(line), styles["body"]))

def footer(canvas, doc):
    canvas.setFillColor(colors.HexColor("#526571"))
    canvas.setFont("Yahei",9)
    canvas.drawRightString(556,31,f"8号巴士   /   {doc.page}")

out = root / "8号巴士_澳门末班车_参赛策划案V2.pdf"
doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=50,rightMargin=50,
    topMargin=50,bottomMargin=48, title="8号巴士 澳门末班车 参赛策划案")
doc.build(parts,onFirstPage=footer,onLaterPages=footer)

