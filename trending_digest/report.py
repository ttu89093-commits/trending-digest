"""把分析结果渲染成中文 Markdown 解读报告（含短视频口播大纲）。"""

from __future__ import annotations

from datetime import datetime

_PERIOD_LABEL = {"daily": "日榜", "weekly": "周榜", "monthly": "月榜"}
_PERIOD_STARS = {"daily": "今日新增", "weekly": "本周新增", "monthly": "本月新增"}


def _fmt(n: int | None) -> str:
    return f"{n:,}" if isinstance(n, int) else "—"


def _cell(text: str, limit: int = 48) -> str:
    text = (text or "").replace("|", "｜").replace("\n", " ")
    return text[:limit] + ("…" if len(text) > limit else "")


def render(items: list[dict], period: str = "daily") -> str:
    """items: 每项含 repo（榜单数据）、meta（API 详情，可为 None）、eval（评级结果）。"""
    now = datetime.now()
    label = _PERIOD_LABEL.get(period, period)
    stars_label = _PERIOD_STARS.get(period, "新增")
    lines: list[str] = []
    lines.append(f"# GitHub {label}解读 · {now:%Y-%m-%d}")
    lines.append("")
    lines.append(
        f"> 数据来源：GitHub Trending（{label}）+ GitHub API，抓取于 {now:%Y-%m-%d %H:%M}。"
        "落地评级为规则初筛（许可证 / 活跃度 / 部署信号），不替代人工判断。"
    )
    lines.append("")

    # 总览表
    lines.append("## 总览")
    lines.append("")
    lines.append(f"| # | 仓库 | {stars_label} | 总星 | 语言 | 许可证 | 落地评级 |")
    lines.append("|---|------|-----------|------|------|--------|----------|")
    for i, it in enumerate(items, 1):
        repo, ev = it["repo"], it["eval"]
        spdx = (it["meta"] or {}).get("license_spdx") or "—"
        lines.append(
            f"| {i} | [{repo['full_name']}]({repo['url']}) | {_fmt(repo.get('stars_period'))} "
            f"| {_fmt(repo.get('stars_total'))} | {repo.get('language') or '—'} "
            f"| {spdx} | **{ev['grade']}** |"
        )
    lines.append("")

    # 红线提醒
    alerts = [
        it for it in items if it["eval"]["license_code"] in ("noncommercial", "none", "strong")
    ]
    if alerts:
        lines.append("## ⚠️ 先看红线")
        lines.append("")
        for it in alerts:
            lines.append(
                f"- **{it['repo']['full_name']}**：{it['eval']['license_label']}"
            )
        lines.append("")

    # 逐仓解读
    lines.append("## 逐个解读")
    lines.append("")
    for i, it in enumerate(items, 1):
        repo, meta, ev = it["repo"], it["meta"] or {}, it["eval"]
        lines.append(f"### {i}. {repo['full_name']}（评级 {ev['grade']}）")
        lines.append("")
        if repo.get("description"):
            lines.append(f"- 简介（原文）：{repo['description']}")
        lines.append(
            f"- 数据：总星 {_fmt(repo.get('stars_total'))}，{stars_label} {_fmt(repo.get('stars_period'))}，"
            f"Fork {_fmt(repo.get('forks'))}，主要语言 {repo.get('language') or '—'}"
        )
        lines.append(f"- 许可证：{ev['license_label']}")
        pushed = meta.get("pushed_at")
        lines.append(
            f"- 活跃度：{ev['activity_label']}" + (f"（最近推送 {pushed}）" if pushed else "")
        )
        if meta.get("topics"):
            lines.append(f"- 主题标签：{', '.join(meta['topics'][:6])}")
        if meta.get("homepage"):
            lines.append(f"- 主页：{meta['homepage']}")
        if ev["reasons"]:
            lines.append(f"- 初筛备注：{'；'.join(ev['reasons'])}")
        lines.append("")

    # 口播大纲
    lines.append("## 附：75 秒口播大纲（模板）")
    lines.append("")
    if items:
        top = items[0]
        lines.append(
            f"- 开场钩子（0–5 秒）：今天 GitHub {label}第一名是 {top['repo']['full_name']}，"
            f"{stars_label} {_fmt(top['repo'].get('stars_period'))} 星，先说它为什么火。"
        )
        lines.append("- 逐个过（5–60 秒），每个项目一句：名字 + 一句话定位 + 落地评级：")
        for i, it in enumerate(items, 1):
            repo, ev = it["repo"], it["eval"]
            hook = _cell(repo.get("description", ""), 40) or "看仓库简介提炼一句"
            lines.append(f"  {i}. {repo['full_name']}：{hook}（评级 {ev['grade']}）")
        if alerts:
            names = "、".join(it["repo"]["full_name"] for it in alerts[:3])
            lines.append(f"- 红线提醒（60–70 秒）：{names} 的许可证有坑，想商用先绕开。")
        lines.append("- 收尾（70–75 秒）：今天的榜就到这，明天同一时间继续拆。")
    lines.append("")
    lines.append("---")
    lines.append("由 trending-digest 生成 · 评级为规则初筛，引用数据请以仓库页面为准")
    return "\n".join(lines) + "\n"
