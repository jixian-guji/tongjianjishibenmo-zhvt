# -*- coding: utf-8 -*-
"""通鉴纪事本末 全量核实：底本→tex→PDF 三层守恒、空白页、书口、相位"""
import re, pathlib, sys
import pymupdf

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import compile_tongjian as C
import add_judu

def han(s):
    return sum(1 for c in s if "\u4e00" <= c <= "\u9fff")

# 1) 底本解析
src = pathlib.Path(add_judu.OUT).read_text(encoding="utf-8").replace("巻", "卷")
vols = C.parse_volumes(src)
print("底本卷数:", len(vols), "卷号:", sorted(vols.keys())[:5], "...", sorted(vols.keys())[-5:])
base_han = sum(han(p) for paras in vols.values() for p in paras)
print("底本正文汉字:", base_han)
print("底本总段落:", sum(len(paras) for paras in vols.values()))

# 2) tex 正文层
tex_han = 0
tex_paras = 0
chap_list = []
for i in (1, 2, 3):
    t = (BASE / ("通鉴纪事本末_%d.tex" % i)).read_text(encoding="utf-8")
    lines = t.splitlines()
    body = [l for l in lines if l.startswith("\\hspace*{2em}")]
    chaps = [l for l in lines if l.startswith("\\chapter{")]
    tex_han += sum(han(l[13:]) for l in body)
    tex_paras += len(body)
    chap_list += [re.match(r"\\chapter\{(.+)\}", l).group(1) for l in chaps]
    print("  tex_%d: 正文段 %d, 汉字 %d, 卷 %d" % (i, len(body), sum(han(l[13:]) for l in body), len(chaps)))
print("tex 合计: 正文段 %d, 汉字 %d, 卷 %d" % (tex_paras, tex_han, len(chap_list)))
print("底本→tex 汉字差:", tex_han - base_han)

# 3) 核对 tex 与 compile_tongjian.py 重新生成是否一致
regen = []
vol_nums = sorted(vols.keys())
toc_lines = ["\\par\\hspace{3.5em}%s　凡%s卷" % (C.BOOK_NAME, C.cn_num(len(vols)))]
toc_lines += ["\\par\\hspace{3.5em}卷第%s" % C.cn_num(n) for n in vol_nums]
toc_lines.append("\\par\\hspace{3.5em}凡%s卷　卷%s至卷%s" % (C.cn_num(len(vols)), C.cn_num(vol_nums[0]), C.cn_num(vol_nums[-1])))
base_header = (C.HEADER_TEMPLATE
               .replace("__BOOK_NAME__", C.BOOK_NAME)
               .replace("__AUTHOR__", C.AUTHOR)
               .replace("__TOC__", "\n".join(toc_lines)))
for i in range(0, len(vol_nums), 14):
    chunk_nums = vol_nums[i:i+14]
    chunk = {n: vols[n] for n in chunk_nums}
    part_idx = i // 14 + 1
    display = "%s　冊%s" % (C.DISPLAY_PREFIX, C.cn_num(part_idx))
    header = (base_header.replace("__DISPLAY__", display)
                         .replace("__FIRST_VOL__", "卷第%s" % C.cn_num(chunk_nums[0])))
    parts = [header]
    for n in chunk_nums:
        parts.append("\\chapter{卷第%s}" % C.cn_num(n))
        for p in chunk[n]:
            parts.append("\\hspace*{2em}%s\\\\" % C.tex_escape(C.to_judu(p)))
        parts.append("\\par")
    parts.append("\\end{document}")
    regen.append("\n".join(parts))
for i, r in enumerate(regen, 1):
    cur = (BASE / ("通鉴纪事本末_%d.tex" % i)).read_text(encoding="utf-8")
    same = r.replace("\r\n", "\n") == cur.replace("\r\n", "\n")
    print("  tex_%d 与生成脚本重生成一致: %s" % (i, same))

# 4) PDF 核查
cands = [p for p in (BASE / "通鉴纪事本末.pdf", BASE / "通鉴纪事本末_句读新版.pdf") if p.exists()]
pdf_path = max(cands, key=lambda p: p.stat().st_mtime)
print("验收 PDF:", pdf_path.name)
d = pymupdf.open(str(pdf_path))
print("\n正文 PDF: %d 页, 尺寸 %.0fx%.0f, rotation=%d" % (len(d), d[0].rect.width, d[0].rect.height, d[0].rotation))
blanks = [i+1 for i in range(len(d)) if not d[i].get_text().strip()]
print("空白页:", blanks if blanks else "零")
pdf_han = 0
for p in d:
    pdf_han += han(p.get_text())
print("PDF 文字层汉字(含卷题/目录/书口):", pdf_han, "与tex正文差:", pdf_han - tex_han)

c = pymupdf.open(str(BASE / "通鉴纪事本末_封面总目录.pdf"))
print("封面总目录 PDF: %d 页, 空白页 %s" % (len(c), [i+1 for i in range(len(c)) if not c[i].get_text().strip()] or "零"))
print("封面总目录首页文字前80:", repr(c[0].get_text()[:80]))

# 5) 书口页码字号检查（正文页）
from collections import Counter
sz = Counter()
for pg in [10, 500, 2000, 4000]:
    for b in d[pg].get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                sz[round(s["size"], 1)] += 1
print("正文抽样字号分布:", sz.most_common(8))
