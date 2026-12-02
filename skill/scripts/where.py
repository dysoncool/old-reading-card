#!/usr/bin/env python3
"""定「旧笔记重读」放哪。不猜安装目录，先看用户自己的库。

用法：
  python3 where.py                 # 只报建议，不写
  python3 where.py --base <路径>   # 指定库根，并保存
  python3 where.py --save          # 采纳探测结果，并保存
  python3 where.py --json          # 给程序读

优先级：--base > 环境变量 OLD_READING_BASE > 已保存配置 > 探测
探测：当前目录或家目录/根下各层里，有 principal/ 的目录＝库
目标：<库>/principal/old-readings（卡片存其下 cards/）
无库或多库一律退出码 2，逼一次确认——不许把家目录当库。
"""
import json
import os
import sys

HOME = os.path.expanduser("~")
CFG = os.path.join(HOME, ".config", "old-reading", "config.json")
SUBDIR = os.path.join("principal", "old-readings")


def load_cfg():
    try:
        return json.load(open(CFG))
    except Exception:
        return {}


def save(base):
    os.makedirs(os.path.dirname(CFG), exist_ok=True)
    cfg = load_cfg()
    cfg["base"] = os.path.abspath(base)
    json.dump(cfg, open(CFG, "w"), ensure_ascii=False, indent=2)
    return cfg["base"]


SKIP = ("ARCHIVED", "DO_NOT_USE", "_ARCHIVED")


def _usable(path):
    """旧库（已改名 ARCHIVED/DO_NOT_USE）与隐藏目录一律不算候选。"""
    up = path.upper()
    return not any(k in up for k in SKIP) and not os.path.basename(path).startswith(".")


def _roots():
    rs = [os.getcwd(), HOME]
    for base in ("/", os.path.join(HOME, "..")):
        try:
            rs += [os.path.join(base, d) for d in sorted(os.listdir(base))
                   if os.path.isdir(os.path.join(base, d)) and _usable(os.path.join(base, d))]
        except OSError:
            pass
    for extra in ("/data", "/workspace", "/srv"):
        rs.append(extra)
    out = []
    for r in rs:
        r = os.path.abspath(r)
        if r not in out and os.path.isdir(r):
            out.append(r)
    return out


def detect():
    cwd = os.getcwd()
    if os.path.isdir(os.path.join(cwd, "principal")):
        return os.path.join(cwd, SUBDIR), f"当前目录 {cwd} 就是库", 1

    hits = []
    for r in [x for x in _roots() if x != cwd and _usable(x)]:
        p = os.path.join(r, "principal")
        if os.path.isdir(p) and r not in [h[0] for h in hits]:
            hits.append((r, os.path.join(p, "old-readings")))

    if not hits:
        return None, "没找到任何库（没有含 principal/ 的目录）", 0
    if len(hits) == 1:
        return hits[0][1], f"{hits[0][0]} 下已有 principal/", 1
    return [h[1] for h in hits], "；".join(h[0] for h in hits[:4]) + " 都有 principal/", len(hits)


def main():
    args = sys.argv[1:]
    explicit = args[args.index("--base") + 1] if "--base" in args else None
    env = os.environ.get("OLD_READING_BASE")
    cfg = load_cfg()

    if explicit:
        base, why, cand = save(explicit), "命令行指定", 1
    elif env:
        base, why, cand = env, "环境变量 OLD_READING_BASE", 1
    elif cfg.get("base"):
        base, why, cand = cfg["base"], "上次保存的配置", 1
    else:
        base, why, cand = detect()
        if "--save" in args and isinstance(base, str):
            base = save(base)

    if isinstance(base, str):
        base = os.path.join(base, SUBDIR) if not base.rstrip("/").endswith("old-readings") else base

    if "--json" in args:
        print(json.dumps({"dir": base, "why": why, "candidates": cand}, ensure_ascii=False))
        return 0 if isinstance(base, str) else 2

    if isinstance(base, list):
        print(f"！有 {cand} 个库都能放，别自己挑，让用户选：")
        for i, c in enumerate(base, 1):
            print(f"  {i}) {c}")
        print("")
        print('选定后：python3 where.py --base "<库根，例如 ~/notes>"')
        return 2

    if base is None:
        print(f"！{why}")
        print("不许用家目录兜底。先问用户：库在哪？")
        return 2

    print(f"卡片放：{os.path.join(base, 'cards')}")
    print(f"依据：{why}")
    if cand == 1 and not (explicit or env or cfg.get("base")):
        print("")
        print("这是探测结果。确认一次后固定：")
        print(f'  python3 where.py --base "{os.path.dirname(os.path.dirname(base))}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
