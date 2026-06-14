"""
将实验报告.md 转换为 实验报告.docx，保留标题、表格、代码块等格式
"""

import re
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

SRC = r"D:\D'sdesk\ai编程\schoolwork\人工智能\大作业\实验报告.md"
DST = r"D:\D'sdesk\ai编程\schoolwork\人工智能\大作业\实验报告.docx"

doc = Document()

# --- 全局默认字体 ---
style = doc.styles['Normal']
font = style.font
font.name = '宋体'
font.size = Pt(12)  # 小四
style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

# --- 页面设置 ---
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.54)
section.bottom_margin = Cm(2.54)
section.left_margin = Cm(3.18)
section.right_margin = Cm(3.18)

# --- 行间距辅助 ---
def set_line_spacing(paragraph, multiple=1.25):
    pf = paragraph.paragraph_format
    pf.line_spacing = multiple

def add_title(text, level=1):
    """添加标题：level 0=封面大标题, 1=一级标题, 2=二级标题"""
    if level == 0:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.size = Pt(22)
        run.font.bold = True
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        set_line_spacing(p, 1.5)
        return p
    elif level == 1:
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(14)  # 四号
        run.font.bold = True
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        set_line_spacing(p, 1.25)
        return p
    else:
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(12)  # 小四
        run.font.bold = True
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        set_line_spacing(p, 1.25)
        return p

def add_para(text, bold=False, size=12, align=None):
    """添加正文段落"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    set_line_spacing(p, 1.25)
    if align is not None:
        p.alignment = align
    return p

def add_code(text):
    """添加代码块（灰色背景，小五号）"""
    for line in text.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        run.font.size = Pt(9)  # 小五
        run.font.name = 'Consolas'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        set_line_spacing(p, 1.0)
        # 灰色底纹
        from docx.oxml import OxmlElement
        shd = OxmlElement('w:shd')
        shd.set(qn('w:fill'), 'F5F5F5')
        shd.set(qn('w:val'), 'clear')
        run._element.rPr.append(shd)

def add_table(headers, rows):
    """添加表格"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers), style='Table Grid')
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # 表头
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ''
        run = cell.paragraphs[0].add_run(h)
        run.font.size = Pt(10)
        run.font.bold = True
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        from docx.oxml import OxmlElement
        shd = OxmlElement('w:shd')
        shd.set(qn('w:fill'), 'D9E2F3')
        shd.set(qn('w:val'), 'clear')
        cell._element.tcPr.append(shd)
    # 数据行
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.rows[i+1].cells[j]
            cell.text = ''
            run = cell.paragraphs[0].add_run(str(val))
            run.font.size = Pt(10)
            run.font.name = '宋体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()  # 表后空行
    return table

# ==================== 开始解析并生成文档 ====================

lines = open(SRC, encoding='utf-8').readlines()

i = 0
in_code = False
code_buffer = []
in_table = False
table_headers = []
table_rows = []

while i < len(lines):
    line = lines[i].rstrip()

    # 代码块
    if line.startswith('```'):
        if in_code:
            add_code('\n'.join(code_buffer))
            code_buffer = []
            in_code = False
        else:
            in_code = True
        i += 1
        continue

    if in_code:
        code_buffer.append(line)
        i += 1
        continue

    # 表格 — 跳过markdown表格分隔行
    if line.startswith('|') and line.endswith('|'):
        if '---' in line:
            i += 1
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]
        if not table_headers:
            table_headers = cells
        else:
            table_rows.append(cells)
        # 看下一行是否还是表格
        if i + 1 < len(lines) and lines[i+1].strip().startswith('|'):
            i += 1
            continue
        else:
            add_table(table_headers, table_rows)
            table_headers = []
            table_rows = []
            i += 1
            continue

    # 标题
    if line.startswith('# ') and not line.startswith('## '):
        # 这是封面标题，跳过（cover page handled separately）
        text = line[2:].strip()
        if text in ['武汉纺织大学', '计算机与人工智能学院', '人工智能及应用', '综合实训报告', '2025~2026学年第二学期']:
            add_title(text, 0)
            doc.add_paragraph()
        else:
            add_title(text, 1)
        i += 1
        continue

    if line.startswith('## '):
        text = line[3:].strip()
        add_title(text, 2)
        i += 1
        continue

    if line.startswith('### '):
        text = line[4:].strip()
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        set_line_spacing(p, 1.25)
        i += 1
        continue

    # 水平线
    if line.startswith('---') or line.startswith('***'):
        doc.add_paragraph('─' * 40)
        i += 1
        continue

    # 空行
    if not line:
        i += 1
        continue

    # 加粗行（如 **text** 开头的行）
    if line.startswith('**') and line.endswith('**'):
        text = line[2:-2].strip()
        if text:
            add_para(text, bold=True, size=12)
        i += 1
        continue

    # 有序/无序列表
    if re.match(r'^[\d]+[\.\、]', line):
        text = re.sub(r'^[\d]+[\.\、]\s*', '', line)
        add_para(text, size=12)
        i += 1
        continue

    if line.startswith('- ') or line.startswith('* '):
        text = line[2:].strip()
        # 处理加粗
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        add_para(text, size=12)
        i += 1
        continue

    # 封面表格行（| key | value |）
    if line.startswith('|') and '---' not in line:
        cells = [c.strip() for c in line.split('|')[1:-1]]
        if len(cells) == 2:
            p = doc.add_paragraph()
            run1 = p.add_run(cells[0] + '：')
            run1.font.size = Pt(14)
            run1.font.name = '宋体'
            run1._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run2 = p.add_run('     ' + cells[1])
            run2.font.size = Pt(14)
            run2.font.name = '宋体'
            run2._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            set_line_spacing(p, 1.5)
        i += 1
        continue

    # 普通段落
    text = line.strip()
    # 去除markdown加粗标记
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    add_para(text, size=12)
    i += 1

# 保存
doc.save(DST)
print(f"[OK] 文档已保存至: {DST}")
