# -*- coding: utf-8 -*-
"""给《通鉴纪事本末》四库白文本加句读。

主源：本地带标点《资治通鉴》（C:/git/daizhigev20/史藏/编年/资治通鉴.txt），
按汉字序列锚点对齐，移植标点（改为句圈「。」/读点「、」两层句读）。
兜底：未对齐区用文言句末虚词规则保守断句（只加句圈，不硬断专名）。
输出：通鉴纪事本末_句读.txt（仅正文段落加句读，结构行不动）。
"""
import re, pathlib, collections, sys, time

SRC = pathlib.Path(r"C:\git\core-books\杂史\通鉴纪事本末.txt")
ZZ = pathlib.Path(r"C:\git\daizhigev20\史藏\编年\资治通鉴.txt")
OUT = pathlib.Path(r"C:\Users\Administrator\Desktop\LaTex\通鉴纪事本末\通鉴纪事本末_句读.txt")

HAN = re.compile(r"[\u4e00-\u9fff]")
PUNCT_SRC = set("，。、；：！？")
MAP_JU = {"。": "。", "！": "。", "？": "。", "：": "。", "，": "、", "；": "、", "、": "、"}
N, STEP = 14, 3

# 句末虚词（兜底规则）
END_WORDS = ("而已", "也已", "也夫", "矣夫", "乎哉", "也", "矣", "焉", "哉", "乎", "耶", "欤", "耳")
END_SET = set(END_WORDS)


def build_zz_index():
    """返回 (Z, ZP, idx)：Z 纯汉字串，ZP[i] 为 Z[i] 后紧跟的句读串，idx 为 N-gram 索引"""
    raw = ZZ.read_text(encoding="utf-8")
    zhan, zp = [], []
    for ch in raw:
        if HAN.match(ch):
            zhan.append(ch)
            zp.append("")
        elif ch in PUNCT_SRC:
            if zp:
                zp[-1] += MAP_JU[ch]
    Z = "".join(zhan)
    idx = collections.defaultdict(list)
    for i in range(0, len(Z) - N, STEP):
        idx[Z[i:i + N]].append(i)
    return Z, zp, idx


def rule_punct(seg):
    """保守兜底：对未对齐汉字串，仅按句末虚词补句圈"""
    if len(seg) < 8:
        return seg
    out = []
    i = 0
    last = 0
    while i < len(seg):
        hit = None
        for w in END_WORDS:
            if seg.startswith(w, i):
                hit = w
                break
        if hit:
            e = i + len(hit)
            # 避免「也」在「也者」「也是」等句中误断
            if e < len(seg) and seg[e] in "者也是为":
                i += 1
                continue
            out.append(seg[last:e] + "。")
            last = e
            i = e
        else:
            i += 1
    out.append(seg[last:])
    s = "".join(out)
    # 超过 48 字仍无句读，按最近的「者/曰/则/而/于」或 32 字处保守补一处
    if len(seg) > 48 and "。" not in s:
        for k in range(20, min(len(seg) - 8, 44)):
            if seg[k] in "者曰则乃":
                s = seg[:k + 1] + "。" + seg[k + 1:]
                break
        else:
            k = 30
            s = seg[:k] + "。" + seg[k:]
    return s


def punctuate_line(line, Z, zp, idx):
    """返回 (加句读文本, 对齐覆盖汉字数, 总汉字数)"""
    hpos = [m.start() for m in HAN.finditer(line)]
    if not hpos:
        return line, 0, 0
    S = "".join(line[p] for p in hpos)
    ins = {}
    covered = [False] * len(S)
    pos = 0
    while pos + N <= len(S):
        best = None
        for a in (pos, pos + 7, pos + 14):
            if a + N > len(S):
                continue
            cand = idx.get(S[a:a + N])
            if not cand or len(cand) > 4:
                continue
            for z0 in cand[:4]:
                L = N
                while a + L < len(S) and z0 + L < len(Z) and S[a + L] == Z[z0 + L]:
                    L += 1
                if best is None or L > best[0]:
                    best = (L, a, z0)
        if best and best[0] >= N:
            L, a, z0 = best
            left = 0
            while a - left > pos and z0 - left > 0 and S[a - left - 1] == Z[z0 - left - 1]:
                left += 1
            s0 = a - left
            zs = z0 - left
            L2 = L + left
            for k in range(s0, s0 + L2):
                q = zp[zs + (k - s0)]
                if q:
                    ins[hpos[k]] = q
                covered[k] = True
            pos = s0 + L2
        else:
            pos += 1

    # 兜底：对未覆盖连续区补句圈
    k = 0
    while k < len(S):
        if covered[k]:
            k += 1
            continue
        j = k
        while j < len(S) and not covered[j]:
            j += 1
        if j - k >= 12:
            raw = S[k:j]
            # 把兜底标点按汉字位置写回
            p = rule_punct(raw)
            hk = 0
            for m in re.finditer(r"[\u4e00-\u9fff]。?", p):
                if m.group().endswith("。"):
                    ins[hpos[k + hk]] = ins.get(hpos[k + hk], "") + "。"
                hk += 1
        k = j

    # 段尾补句圈
    if hpos and not ins.get(hpos[-1]):
        ins[hpos[-1]] = "。"

    # 组装：按原字符顺序，在汉字后插入标点（若原行已有标点则去重）
    res = []
    for i, ch in enumerate(line):
        res.append(ch)
        if i in ins and HAN.match(ch):
            for p in ins[i]:
                if not res or res[-1] != p:
                    res.append(p)
    return "".join(res), sum(covered), len(S)


def main():
    t0 = time.time()
    Z, zp, idx = build_zz_index()
    print("资治汉字", len(Z), "索引", len(idx), "建索引", round(time.time() - t0, 1), "s", flush=True)
    lines = SRC.read_text(encoding="utf-8").splitlines()
    out_lines = []
    tot_cov = tot_han = 0
    for ln in lines:
        body = ln.strip().lstrip("　").strip()
        if len(HAN.findall(body)) >= 20 and not body.startswith("通鉴纪事本末卷"):
            p, cov, nh = punctuate_line(body, Z, zp, idx)
            tot_cov += cov
            tot_han += nh
            out_lines.append("　　" + p)
        else:
            out_lines.append(ln)
    OUT.write_text("\n".join(out_lines), encoding="utf-8")
    print("段落汉字", tot_han, "对齐覆盖", tot_cov, round(tot_cov / max(tot_han, 1), 3),
          "耗时", round(time.time() - t0, 1), "s", flush=True)
    # 输出样张
    for ln in out_lines:
        if "初命晋大夫" in ln or "臣光曰" in ln:
            print("样张:", ln[:360])
            break


if __name__ == "__main__":
    main()
