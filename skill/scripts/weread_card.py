#!/usr/bin/env python3
"""旧笔记卡（1080×1440 / 3:4，朋友圈用）— 版式已固化，勿随意改动数值。

用法：
  python3 weread_card.py --title "《书名》· 章节" --quote "...原文..." \
      --mine "我的评论" --when "2024-09-11 19:22" --age "2 年 3 个月前" \
      --tip "诸葛提示" --url "https://..." --out /path/card.png

版式规格（定版，改动前先想清楚）：
  画布 1080×1440，暖纸底 #F7F3EC，外框 28px 内缩，左右版心 96px
  四段：头部 164 / 引文（引号行+3行+引号行，行高76）/ 评论+提示 / 页脚 240
  引文 54px 衬线；评论 40px；提示 34px；二维码 150px；页脚说明一行 22px
  引文断行按「逗号分句、整句成行」，绝不拆词、不让标点起行
  二维码上下留白对称（各 16–22px）
"""
import argparse
import os

import qrcode
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1440
BG = (247, 243, 236)
INK = (43, 39, 35)
SUB = (122, 113, 104)
ACC = (176, 141, 87)
LIGHT = (198, 181, 157)
LINE = (214, 205, 192)
HAIR = (228, 220, 208)
def _find_serif():
    """找一款中文衬线字体：环境变量 > 常见路径 > 任一 Noto/SourceHan 衬线。"""
    import glob
    env = os.environ.get("OLD_READING_FONT")
    if env and os.path.exists(env):
        return env
    cands = [
        os.path.expanduser("~/.local/share/fonts/NotoSerifCJK-Regular.ttc"),
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJKsc-Regular.otf",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/Library/Fonts/Songti.ttc",
        "C:/Windows/Fonts/simsun.ttc",
    ]
    cands += glob.glob(os.path.expanduser("~/.local/share/fonts/*SerifCJK*.[ot]t[cf]"))
    cands += glob.glob("/usr/share/fonts/**/*SerifCJK*.[ot]t[cf]", recursive=True)
    cands += glob.glob("/usr/share/fonts/**/*SourceHanSerif*.[ot]t[cf]", recursive=True)
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit("找不到中文衬线字体：装 NotoSerifCJK，或用 OLD_READING_FONT 指定路径")


SERIF = _find_serif()

SIGNATURE = "每日一条旧笔记"   # 换成你的品牌名
TIP_LABEL = "提示"              # 卡片上的提示小标题
SLOGAN = "把过去的思考，变成今天的输入"

M = 96
RIGHT = W - M
TOP = 100
BOT = H - 96
QM = 92
INDENT = 72
LINE_GAP = 76
MARK_GAP = 24
LBL = 46
HRG = 36
QR_SIDE = 150
CAP_GAP = 12
CAP_H = 24
PUNCT = "，。；：、）」』！？…·”’"


_FONT_INDEX = 2


def F(size: int) -> ImageFont.FreeTypeFont:
    global _FONT_INDEX
    try:
        return ImageFont.truetype(SERIF, size, index=_FONT_INDEX)
    except Exception:
        _FONT_INDEX = 0
        return ImageFont.truetype(SERIF, size)


_d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def split_clauses(text: str):
    """按句读切分，保留标点在句尾。"""
    out, cur = [], ""
    for ch in text:
        cur += ch
        if ch in "，。；：！？…":
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    return out


def split_balanced(clause: str, font: ImageFont.FreeTypeFont, max_w: int):
    """超长句按像素均分，避免出现 3 字短行；标点不落行首。"""
    import math
    total = _d0.textlength(clause, font=font)
    if total <= max_w:
        return [clause]
    n = math.ceil(total / max_w)
    target = total / n
    parts, cur, curw = [], "", 0.0
    for ch in clause:
        cw = _d0.textlength(ch, font=font)
        if cur and curw + cw > target * 1.04 and len(parts) < n - 1:
            parts.append(cur)
            cur, curw = ch, cw
        else:
            cur += ch
            curw += cw
    if cur:
        parts.append(cur)
    # 标点若落在行首，并回上一行
    fixed = []
    for seg in parts:
        if fixed and seg and seg[0] in PUNCT:
            fixed[-1] += seg[0]
            seg = seg[1:]
        if seg:
            fixed.append(seg)
    # 过窄的尾段并回上一段
    while len(fixed) > 1 and len(fixed[-1]) <= 4:
        fixed[-2] += fixed[-1]
        fixed.pop()
    return fixed

def pack_lines(text: str, font: ImageFont.FreeTypeFont, max_w: int):
    """整句成行；不切开引号内的句子；单句仍超宽时才均分。"""
    clauses = []
    for piece in split_clauses(text):
        if clauses:
            prev = clauses[-1]
            # 上一段里的引号没配对，说明切在了引文中间 → 并回去
            if prev.count("“") > prev.count("”") or _d0.textlength(prev + piece, font=font) <= max_w:
                clauses[-1] = prev + piece
                continue
        clauses.append(piece)
    merged = clauses
    lines = []
    for clause in merged:
        if _d0.textlength(clause, font=font) <= max_w:
            lines.append(clause)
        else:
            lines.extend(split_balanced(clause, font, max_w))
    while len(lines) > 1 and len(lines[-1]) <= 2:
        lines[-2] += lines[-1]
        lines.pop()
    return lines


def choose_quote_type(text, avail, sizes=(54, 52, 50, 48, 46, 44, 42, 40)):
    """优先保住整句成行：字号从大到小试，直到每句都放得下且不超过 5 行。"""
    for size in sizes:
        f = F(size)
        lines = pack_lines(text, f, avail)
        whole = all(l and l[-1] in PUNCT for l in lines)
        if whole and all(_d0.textlength(l, font=f) <= avail for l in lines) and len(lines) <= 3:
            return f, size, lines
    for size in (38, 36, 34, 32):
        f = F(size)
        lines = pack_lines(text, f, avail)
        if all(l and l[-1] in PUNCT for l in lines):
            return f, size, lines
    f = F(32)
    return f, 32, pack_lines(text, f, avail)


def wrap_words(text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        if _d0.textlength(cur + ch, font=font) <= max_w:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def render(title, quote, mine, when, age, tip, url, out):
    f_top, f_book = F(26), F(36)
    f_label, f_cmt, f_date, f_tip, f_cap = F(25), F(40), F(24), F(34), F(22)
    f_qm = F(QM)
    qm_w = round(_d0.textlength("“", font=f_qm))
    body_x = M + INDENT

    f_quote, qsize, qlines = choose_quote_type(quote, RIGHT - body_x)
    line_gap = round(qsize * 1.4)
    h_head = 52 + 40 + 72
    # 自适应：先保评论 ≤3 行，再逐步压提示字号/行距，直到放得下
    csize, tsize, qm_side, qr_side, lg2 = 40, 34, QM, QR_SIDE, line_gap
    for _ in range(60):
        f_qm = F(qm_side)
        qm_w = round(_d0.textlength("“", font=f_qm))
        mark_h = round(qm_side * 0.61)
        h_quote = mark_h + MARK_GAP + len(qlines) * lg2 + 14 + MARK_GAP + mark_h + 6
        f_cmt = F(csize)
        clines = pack_lines(mine, f_cmt, RIGHT - M)
        f_tip = F(tsize)
        tlines = pack_lines(tip, f_tip, RIGHT - M)
        h_mid = LBL + len(clines) * 60 + 4 + 52 + HRG + LBL + len(tlines) * 54
        block_h = qr_side + CAP_GAP + CAP_H
        h_foot = block_h + 22 + 32
        band_top = BOT - h_foot
        free = (band_top - TOP) - (h_head + h_quote + h_mid)
        if free >= 60:
            break
        if len(clines) > 3 and csize > 32:
            csize -= 2
        elif tsize > 28:
            tsize -= 2
        elif qm_side > 64:
            qm_side -= 8
        elif qr_side > 128:
            qr_side -= 10
        elif lg2 > round(qsize * 1.2):
            lg2 -= 4
        elif csize > 30:
            csize -= 2
        else:
            break
    if free < 40:
        raise SystemExit(f"内容过高，放不下（缺 {-free}px）：请缩短评论或提示")
    band_top = BOT - h_foot
    g1, g2 = int(free * 0.34), int(free * 0.30)

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([28, 28, W - 28, H - 28], outline=LINE, width=2)

    y = TOP
    d.text((M, y), "旧 笔 记 重 读", font=f_top, fill=ACC)
    y += 52
    d.line([M, y, M + 64, y], fill=ACC, width=3)
    y += 40
    t_t = 36
    while t_t > 24 and _d0.textlength(title, font=F(t_t)) > RIGHT - M:
        t_t -= 2
    d.text((M, y), title, font=F(t_t), fill=SUB)
    y += 72 + g1

    d.text((M - 42, y - 6), "“", font=f_qm, fill=LIGHT)
    y += mark_h + MARK_GAP
    for ln in qlines:
        d.text((body_x, y), ln, font=f_quote, fill=INK)
        y += lg2
    y += 14 + MARK_GAP - 2
    d.text((RIGHT - qm_w - 4, y), "”", font=f_qm, fill=LIGHT)
    y += mark_h + 6 + g2

    d.text((M, y), "我的评论", font=f_label, fill=ACC)
    y += LBL
    for ln in clines:
        d.text((M, y), ln, font=f_cmt, fill=INK)
        y += 60
    y += 4
    stamp = f"（{when} · {age}）" if when else ""
    if stamp:
        d.text((M, y), stamp, font=f_date, fill=SUB)
    y += 52
    d.line([M, y, RIGHT, y], fill=LINE, width=2)
    y += HRG

    d.text((M, y), TIP_LABEL, font=f_label, fill=ACC)
    y += LBL
    for ln in tlines:
        d.text((M, y), ln, font=f_tip, fill=(70, 64, 58))
        y += 54

    assert band_top - y >= 16, "正文与页脚间距不足"

    d.line([M, band_top, RIGHT, band_top], fill=HAIR, width=2)
    pad = (h_foot - 22 - block_h) // 2
    qy = band_top + 22 + pad

    qz = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qz.add_data(url)
    qz.make(fit=True)
    n = qz.modules_count
    box = qr_side // n
    qi = qz.make_image(fill_color=(0, 0, 0), back_color=(255, 255, 255)).convert("RGB")
    qi = qi.resize((n * box, n * box), Image.NEAREST)
    canvas = Image.new("RGB", (qr_side, qr_side), (255, 255, 255))
    off = (qr_side - n * box) // 2
    canvas.paste(qi, (off, off))

    qx = RIGHT - qr_side
    img.paste(canvas, (qx, qy))
    d.rectangle([qx - 8, qy - 8, qx + qr_side + 8, qy + qr_side + 8], outline=LINE, width=2)
    cap = "扫码打开 · 微信读书原文"
    cap_w = round(_d0.textlength(cap, font=f_cap))
    cap_x = qx + (qr_side - cap_w) // 2
    cap_x = max(M, min(cap_x, RIGHT - cap_w))
    d.text((cap_x, qy + qr_side + CAP_GAP), cap, font=f_cap, fill=SUB)

    left_w = RIGHT - qr_side - 56 - M
    slog = SLOGAN
    fs = 27
    while _d0.textlength(slog, font=F(fs)) > left_w and fs > 18:
        fs -= 1
    rows = [(SIGNATURE, F(26), SUB, 40), (slog, F(fs), (150, 140, 128), 38)]
    tot = sum(r[3] for r in rows)
    ly = qy + (qr_side + CAP_GAP + CAP_H - tot) / 2
    for txt, fnt, col, h in rows:
        d.text((M, ly), txt, font=fnt, fill=col)
        ly += h

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out, quality=95)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--quote", required=True)
    ap.add_argument("--mine", required=True)
    ap.add_argument("--when", default="")
    ap.add_argument("--age", default="")
    ap.add_argument("--tip", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    print(render(a.title, a.quote, a.mine, a.when, a.age, a.tip, a.url, a.out))


if __name__ == "__main__":
    main()
