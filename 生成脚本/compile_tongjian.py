# -*- coding: utf-8 -*-
"""编译脚本：通鉴纪事本末（宋·袁枢 撰）
纪事本末体：按事件分卷，每卷含上/下两部分。
"""
import re, os, sys, subprocess

CN_NUM = {"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9,"十":10}

def cn2int(s):
    units = {"十": 10, "百": 100, "千": 1000}
    s = s.replace("零", "").replace("〇", "")
    result, pending = 0, 0
    for ch in s:
        if ch in units:
            base = units[ch]
            if pending: result += pending * base; pending = 0
            else: result += base
        elif ch in CN_NUM: pending = CN_NUM[ch]
        else: return None
    return result + pending

def cn_num(n):
    digits = "零一二三四五六七八九"
    if n == 0: return "零"
    if n < 10: return digits[n]
    if n < 20: return "十" + (digits[n % 10] if n % 10 else "")
    if n < 100:
        t, o = n // 10, n % 10
        return digits[t] + "十" + (digits[o] if o else "")
    h, r = n // 100, n % 100
    result = digits[h] + "百"
    if r == 0: return result
    if r < 10: return result + "零" + digits[r]
    if r < 20: return result + "一十" + (digits[r % 10] if r % 10 else "")
    t, o = r // 10, r % 10
    return result + digits[t] + "十" + (digits[o] if o else "")
    if n < 10000:
        th, r = n // 1000, n % 1000
        result = digits[th] + "千"
        if r == 0: return result
        if r < 10: return result + "零" + digits[r]
        if r < 100:
            t, o = r // 10, r % 10
            if t == 0: return result + "零" + digits[o]
            return result + digits[t] + "十" + (digits[o] if o else "")
        h, r2 = r // 100, r % 100
        result += digits[h] + "百"
        if r2 == 0: return result
        if r2 < 10: return result + "零" + digits[r2]
        if r2 < 20: return result + "一十" + (digits[r2 % 10] if r2 % 10 else "")
        t, o = r2 // 10, r2 % 10
        return result + digits[t] + "十" + (digits[o] if o else "")
    return str(n)

def to_judu(s):
    for ch in "\u201c\u201d\u2018\u2019": s = s.replace(ch, "")
    s = s.replace("《", "").replace("》", "")
    s = s.replace("（", "").replace("）", "")
    s = s.replace("(", "").replace(")", "")
    s = s.replace("…", "")
    s = s.replace("；", "、")
    s = s.replace("：", "。")
    s = s.replace("！", "。")
    s = s.replace("？", "。")
    s = s.replace("，", "、")
    # 四库底本 OCR 私有区造字（197 种 / 约 3200 处）字体无字形，统一转 □
    s = re.sub(r"[\ue000-\uf8ff]", "□", s)
    s = re.sub(r"[\u0300-\u036f]", "", s)
    return s

def tex_escape(s):
    s = s.replace("\\", r"\textbackslash{}")
    for ch, rep in (("#", r"\#{}"), ("%", r"\%{}"), ("&", r"\&{}"), ("_", r"\_{}"),
                    ("{", r"\{}"), ("}", r"\}"), ("$", r"\$"),
                    ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(ch, rep)
    return s

SRC = r"C:\git\core-books\杂史\通鉴纪事本末.txt"
OUTDIR = r"C:\Users\Administrator\Desktop\LaTex\通鉴纪事本末"
BOOK_NAME = "通鉴纪事本末"
AUTHOR = "宋·袁枢　撰"
DISPLAY_PREFIX = "通鉴纪事本末"

# 跳过的行（元数据/页眉页脚）
SKIP_PATTERNS = [
    r"^钦定四库全书$",
    r"^<史部.*>$",
    r"^宋　袁枢　撰$",
    r"^宋\s*袁枢\s*撰$",
]

# 卷标记正则（兼容 巻/卷）
VOL_MARKER = re.compile(r"通鉴纪事本末[巻卷]([一二三四五六七八九十百千零〇]+)(上|下)?")

def parse_volumes(text):
    """解析卷标记，返回 {卷号: [段落列表]}"""
    # 统一 巻→卷
    text = text.replace("巻", "卷")
    lines = text.split("\n")

    # 跳过前言（提要/总纂官等，到第一个卷标记为止）
    first_vol_line = None
    for i, ln in enumerate(lines):
        if VOL_MARKER.search(ln.strip()):
            first_vol_line = i
            break
    if first_vol_line is None:
        print("错误：未找到卷标记")
        sys.exit(1)

    vols = {}  # {卷号: [段落]}
    cur_vol = None
    cur_section = None  # "上" or "下" or None
    cur_paras = []

    for i in range(first_vol_line, len(lines)):
        ln = lines[i].strip()
        if not ln:
            continue

        # 检查是否是卷标记
        m = VOL_MARKER.search(ln)
        if m:
            vol_num = cn2int(m.group(1))
            section = m.group(2)  # "上" or "下" or None

            # 如果和当前卷号相同，则是页脚标记，跳过
            if vol_num == cur_vol:
                continue

            # 新卷开始
            if cur_vol is not None:
                vols[cur_vol] = cur_paras
            cur_vol = vol_num
            cur_section = section
            cur_paras = []
            continue

        # 跳过元数据行
        skip = False
        for pat in SKIP_PATTERNS:
            if re.match(pat, ln):
                skip = True
                break
        if skip:
            continue

        # 正文段落
        if cur_vol is not None:
            # 去掉全角空格前缀
            body = ln.lstrip("　").strip()
            if body:
                cur_paras.append(body)

    if cur_vol is not None:
        vols[cur_vol] = cur_paras

    return vols

HEADER_TEMPLATE = r"""\documentclass{zhvt-classic}

\usepackage{xcolor}
\usepackage{tikz}
\usepackage{graphicx}
\definecolor{sealbrown}{HTML}{874434}
\ExplSyntaxOn
\color_set:nnn { sealbrown } { HTML } { 874434 }
\ExplSyntaxOff

\zhvtset{
  grid color       = sealbrown,
  main font        = GenRyuMin2TW-SB,
  main font path   = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  shukou page number chars = 5,
  shukou title chars = 4,
}

\title{__BOOK_NAME__}[__DISPLAY__][2.0]\author{__AUTHOR__}
\maker{闲叟漫記·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
\ExplSyntaxOff

\begin{document}
\xeCJKDeclareCharClass{CJK}{"25A1}
\xeCJKDeclareCharClass{CJK}{"25A0}
\xeCJKDeclareCharClass{CJK}{"25CB}
\xeCJKDeclareCharClass{CJK}{"25CE}
\xeCJKDeclareCharClass{CJK}{"2500}
\xeCJKDeclareCharClass{CJK}{"2506}
\xeCJKDeclareCharClass{CJK}{"3013}
\xeCJKDeclareCharClass{CJK}{"3016,"3017}
\xeCJKDeclareCharClass{CJK}{"3005}
\xeCJKDeclareCharClass{CJK}{"2237}

\ExplSyntaxOn
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
  \setstaticcontents * { title } {
    \vbox_to_ht:nn { \l__zhvt_baseline_skip_dim } {
      \vskip 14.2pt
      \hbox_to_wd:nn { \l__zhvt_shukou_title_height_dim } {
        \hfil
        \rotatebox [ origin = c ] { 90 } { \includegraphics [ width = 7mm , height = 33.8mm ] { yshs.png } }
        \hfil
      }
    }
  }
  \setdynamiccontents * { chapter }
  { \color{sealbrown} \vbox { \vskip 8.2pt \hbox to \l__zhvt_shukou_chapter_title_height_dim
    { \hfil \fontsize{18pt}{18pt}\selectfont \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
  \setdynamiccontents * { page~number } { \color{sealbrown}\vbox{\vskip 9.2pt\hbox to \l__zhvt_shukou_chapter_title_height_dim{\hfil\fontsize{16pt}{16pt}\selectfont \zhnum { page }\hfil}} }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

% ===== 封面 =====
\ExplSyntaxOn
\tl_set:Nn \l__zhvt_chapter_title_tl { __FIRST_VOL__ }
\tl_set:Nn \l__zhvt_title_display_tl { __DISPLAY__ }
\ExplSyntaxOff
\maketitle

% ===== 目录 =====
\gridall
__TOC__
\clearpage
"""

def build_tex(vols, split_size=None, book_name=BOOK_NAME):
    """生成tex文件并编译"""
    vol_nums = sorted(vols.keys())
    n_vols = len(vol_nums)
    lo, hi = vol_nums[0], vol_nums[-1]

    # 生成目录条目
    toc_lines = []
    toc_lines.append("\\par\\hspace{3.5em}%s　凡%s卷" % (book_name, cn_num(n_vols)))
    for n in vol_nums:
        toc_lines.append("\\par\\hspace{3.5em}卷第%s" % cn_num(n))
    toc_lines.append("\\par\\hspace{3.5em}凡%s卷　卷%s至卷%s" % (cn_num(n_vols), cn_num(lo), cn_num(hi)))
    toc_str = "\n".join(toc_lines)

    header = (HEADER_TEMPLATE
              .replace("__BOOK_NAME__", book_name)
              .replace("__AUTHOR__", AUTHOR)
              .replace("__TOC__", toc_str))

    # 自动拆分策略
    if split_size is None:
        total_chars = sum(len(re.findall(r"[\u4e00-\u9fff]", p)) for paras in vols.values() for p in paras)
        if n_vols > 60 or total_chars > 2000000:
            split_size = max(30, n_vols // 3)
        else:
            split_size = n_vols

    parts_list = []
    for i in range(0, n_vols, split_size):
        chunk_nums = vol_nums[i:i+split_size]
        chunk_vols = {n: vols[n] for n in chunk_nums}
        part_idx = i // split_size + 1
        display = "%s　冊%s" % (DISPLAY_PREFIX, cn_num(part_idx))
        first_vol = "卷第%s" % cn_num(chunk_nums[0])
        part_header = (header.replace("__DISPLAY__", display)
                             .replace("__FIRST_VOL__", first_vol))
        parts = [part_header]
        for n in chunk_nums:
            paras = chunk_vols[n]
            title_str = "卷第%s" % cn_num(n)
            parts.append("\\chapter{%s}" % title_str)
            for p in paras:
                p = to_judu(p)
                p = tex_escape(p)
                parts.append("\\hspace*{2em}%s\\\\" % p)
            parts.append("\\par")
        parts.append("\\end{document}")

        jobname = "%s_%d" % (book_name, part_idx)
        tex_path = os.path.join(OUTDIR, "%s.tex" % jobname)
        with open(tex_path, "w", encoding="utf-8") as f:
            f.write("\n".join(parts))

        print("  tex: %s (%d字节)" % (tex_path, os.path.getsize(tex_path)), flush=True)
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                            "-jobname=" + jobname, tex_path], capture_output=True)
        log_path = os.path.join(OUTDIR, "%s.log" % jobname)
        log = open(log_path, encoding="utf-8", errors="ignore").read()
        errs = len(re.findall(r"^! ", log, re.M))
        print("  %s: 错误=%d" % (jobname, errs), flush=True)
        if not errs:
            pdf_path = os.path.join(OUTDIR, "%s.pdf" % jobname)
            if os.path.exists(pdf_path):
                print("  ✓ %s: %d字节" % (jobname, os.path.getsize(pdf_path)), flush=True)
        parts_list.append((jobname, errs, display))

    return parts_list

def merge_pdfs(parts_list, book_name=BOOK_NAME):
    """合并拆分后的PDF"""
    from pypdf import PdfWriter, PdfReader

    pdf_parts = [os.path.join(OUTDIR, "%s.pdf" % jn) for jn, _, _ in parts_list]
    output = os.path.join(OUTDIR, "%s.pdf" % book_name)

    writer = PdfWriter()
    total_pages = 0
    for p in pdf_parts:
        if not os.path.exists(p):
            print("  ⚠ 缺少: %s" % p)
            continue
        reader = PdfReader(p)
        n = len(reader.pages)
        total_pages += n
        print("  %s: %d pages" % (os.path.basename(p), n))
        for page in reader.pages:
            writer.add_page(page)

    try:
        with open(output, "wb") as f:
            writer.write(f)
    except PermissionError:
        output = os.path.join(OUTDIR, "%s_句读新版.pdf" % book_name)
        with open(output, "wb") as f:
            writer.write(f)
        print("  ⚠ 原 PDF 被占用，已改写入: %s" % os.path.basename(output))
    print("  合并: %s (%d pages, %d bytes)" % (os.path.basename(output), total_pages, os.path.getsize(output)))

def make_cover(vols, book_name=BOOK_NAME):
    """生成封面+总目录PDF"""
    vol_nums = sorted(vols.keys())
    n_vols = len(vol_nums)
    lo, hi = vol_nums[0], vol_nums[-1]

    display = "%s　全書" % DISPLAY_PREFIX

    toc_lines = []
    toc_lines.append("\\par\\hspace{3.5em}%s　凡%s卷" % (book_name, cn_num(n_vols)))
    for n in vol_nums:
        toc_lines.append("\\par\\hspace{3.5em}卷第%s" % cn_num(n))
    toc_lines.append("\\par\\hspace{3.5em}凡%s卷　卷%s至卷%s" % (cn_num(n_vols), cn_num(lo), cn_num(hi)))
    toc_str = "\n".join(toc_lines)

    first_vol = "卷第%s" % cn_num(lo)

    header = (HEADER_TEMPLATE
              .replace("__BOOK_NAME__", book_name)
              .replace("__DISPLAY__", display)
              .replace("__AUTHOR__", AUTHOR)
              .replace("__TOC__", toc_str)
              .replace("__FIRST_VOL__", first_vol))

    tex_path = os.path.join(OUTDIR, "%s_封面总目录.tex" % book_name)
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(header + "\n\\end{document}")

    r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                        "-jobname=%s_封面总目录" % book_name, tex_path], capture_output=True)
    log_path = os.path.join(OUTDIR, "%s_封面总目录.log" % book_name)
    log = open(log_path, encoding="utf-8", errors="ignore").read()
    errs = len(re.findall(r"^! ", log, re.M))
    if not errs:
        pdf_path = os.path.join(OUTDIR, "%s_封面总目录.pdf" % book_name)
        if os.path.exists(pdf_path):
            print("  ✓ 封面+目录: %d字节" % os.path.getsize(pdf_path))

def main():
    print("=== 通鉴纪事本末 ===", flush=True)
    # 先以带标点《资治通鉴》对齐移植句读，规则兜底，生成句读底本
    import add_judu
    add_judu.main()
    text = open(add_judu.OUT, encoding="utf-8").read()

    # 统一 巻→卷
    text = text.replace("巻", "卷")

    vols = parse_volumes(text)
    print("  解析到卷: %d" % len(vols), flush=True)

    # 打印卷号列表
    vol_nums = sorted(vols.keys())
    print("  卷号: %s" % vol_nums, flush=True)

    # 打印每卷段落数和字符数
    total_chars = 0
    for n in vol_nums:
        paras = vols[n]
        chars = sum(len(re.findall(r"[\u4e00-\u9fff]", p)) for p in paras)
        total_chars += chars
        print("  卷%s: %d段, %d汉字" % (cn_num(n), len(paras), chars), flush=True)
    print("  总汉字: %d" % total_chars, flush=True)

    # 全量编译：42卷，每14卷拆分一次（3部分）
    print("\n=== 全量编译（42卷，分3部分）===", flush=True)
    parts_list = build_tex(vols, split_size=14, book_name=BOOK_NAME)

    # 合并PDF
    if len(parts_list) > 1:
        print("\n=== 合并PDF ===", flush=True)
        merge_pdfs(parts_list, book_name=BOOK_NAME)

    # 生成封面+目录
    print("\n=== 生成封面+目录 ===", flush=True)
    make_cover(vols, book_name=BOOK_NAME)

    print("\n=== 全部完成 ===", flush=True)

if __name__ == "__main__":
    main()
