# old-reading-card

**把读书时写下的一条想法，做成一张能发朋友圈的 3:4 卡片。**

原文一段、当时的评论、一句提示、指向原书的二维码——四块排在一张 1080×1440 的暖纸上。

中文 ｜ English

![预览](https://raw.githubusercontent.com/dysoncool/old-reading-card/main/docs/preview.png)

<sub>图中文字为示例。</sub>

---

## 它解决什么

读书笔记最大的浪费是：写的时候有想法，写完再也没看过。

这套东西把一条旧笔记重新端到你面前——不是重读整本，是只给你当年那一条原文和你当时的评论，再加一句提示：原文在说什么，你那句话落在哪个点上。

## 版式

- 1080×1440，暖纸底 `#F7F3EC`，衬线中文
- 四段：书名 / 原文（超大开闭引号）／我的评论＋提示 / 署名＋二维码
- 字号随内容自动缩放，二维码随高度回收，不溢出、不压字
- 断行按句读，标点不落行首，不拆词

## 安装

```bash
curl -fsSL https://raw.githubusercontent.com/dysoncool/old-reading-card/main/install.sh | bash
```

手动：

```bash
git clone https://github.com/dysoncool/old-reading-card.git
cp -R old-reading-card/skill <你的技能目录>/content/old-reading-card
```

`install.sh` 只做四件事：找技能目录 → 克隆 → 复制 → 报路径。不写系统文件，不装依赖，不联网上报。

依赖：`pillow`、`qrcode`；字体：Noto Serif CJK（或用 `OLD_READING_FONT` 指定）。

## 用法

```bash
python3 skill/scripts/where.py --json     # 先定库根（找含 principal/ 的目录）
python3 skill/scripts/weread_card.py --help
```

示例：

```bash
python3 skill/scripts/weread_card.py \
  --title "《被讨厌的勇气》· 第五夜" \
  --quote "人生的意义是什么？人为了什么而活？" \
  --mine "更应该想想，在什么情况下会问出这个问题。" \
  --when "2024-09-09 22:20" --age "2 年 3 个月前" \
  --tip "书里答人生意义；你把问题翻过来，问人在什么境况下才会问它。" \
  --url "https://weread.qq.com/web/reader/xxx" \
  --out out/card.png
```

## 换品牌

脚本顶部三个常量：

```python
SIGNATURE = "每日一条旧笔记"   # 卡片左下署名
SLOGAN = "把过去的思考，变成今天的输入"
TIP_LABEL = "提示"              # 「原文在说什么」那一段的小标题
```

## License

MIT
