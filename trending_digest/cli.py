"""命令行入口：抓榜单 → 补详情 → 评级 → 输出中文解读报告。"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .analyze import grade
from .fetch import fetch_repo_meta, fetch_trending
from .report import render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="trending-digest",
        description="把 GitHub Trending 榜单变成中文解读报告（许可证红线 / 活跃度 / 落地评级）",
    )
    parser.add_argument("--period", choices=["daily", "weekly", "monthly"], default="daily",
                        help="榜单周期：daily 日榜 / weekly 周榜 / monthly 月榜（默认 daily）")
    parser.add_argument("--language", default="", help="只看某个语言的榜单，如 python、rust（默认全部语言）")
    parser.add_argument("--top", type=int, default=10, help="取榜单前 N 个（默认 10）")
    parser.add_argument("--out", default="", help="报告输出路径（默认输出到终端）")
    parser.add_argument("--no-api", action="store_true", help="不调 GitHub API 补详情（评级会变粗）")
    parser.add_argument("--version", action="version", version=f"trending-digest {__version__}")
    args = parser.parse_args(argv)

    repos = fetch_trending(period=args.period, language=args.language)
    if not repos:
        print("没有抓到榜单数据，请检查网络后重试。", file=sys.stderr)
        return 1
    repos = repos[: args.top]
    print(f"抓到 {len(repos)} 个仓库，正在补齐详情…", file=sys.stderr)

    items = []
    for repo in repos:
        meta = None if args.no_api else fetch_repo_meta(repo["full_name"])
        if meta:  # API 的计数是权威值，覆盖页面解析结果
            if meta.get("stars_total_api") is not None:
                repo["stars_total"] = meta["stars_total_api"]
            if meta.get("forks_api") is not None:
                repo["forks"] = meta["forks_api"]
        items.append({"repo": repo, "meta": meta, "eval": grade(repo, meta)})

    text = render(items, period=args.period)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"报告已写入 {args.out}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
