"""数据抓取：GitHub Trending 页面解析 + GitHub REST API 仓库详情。

只用 Python 标准库，不依赖任何第三方包。
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

_UA = {"User-Agent": "trending-digest/0.1 (stdlib fetcher)"}


def _get(url: str, extra_headers: dict | None = None, timeout: int = 25) -> str:
    headers = dict(_UA)
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _strip_tags(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", text).strip()


def _num_after(block: str, href: str) -> int | None:
    """取某个链接锚点文本里的第一个数字（如 stargazers / forks 计数）。"""
    m = re.search(re.escape(f'href="{href}"') + r"[^>]*>(.*?)</a>", block, re.S)
    if not m:
        return None
    text = _strip_tags(m.group(1))  # 锚点内是完整的 svg + 数字文本
    num = re.search(r"([\d,]+)", text)
    return int(num.group(1).replace(",", "")) if num else None


def fetch_trending(period: str = "daily", language: str = "") -> list[dict]:
    """抓取 GitHub Trending 榜单，返回仓库基础信息列表（按榜单顺序）。"""
    if language:
        url = f"https://github.com/trending/{language}?since={period}"
    else:
        url = f"https://github.com/trending?since={period}"
    html = _get(url)
    articles = re.findall(r"<article[^>]*>(.*?)</article>", html, re.S)
    repos: list[dict] = []
    for block in articles:
        m = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"/]+/[^"/]+)"', block)
        if not m:
            continue
        full_name = m.group(1)
        desc_m = re.search(
            r'<p class="col-9 color-fg-muted[^"]*">(.*?)</p>', block, re.S
        )
        lang_m = re.search(r'itemprop="programmingLanguage">([^<]+)', block)
        period_m = re.search(r"([\d,]+) stars (?:today|this week|this month)", block)
        repos.append(
            {
                "full_name": full_name,
                "url": f"https://github.com/{full_name}",
                "description": _strip_tags(desc_m.group(1)) if desc_m else "",
                "language": lang_m.group(1).strip() if lang_m else "",
                "stars_total": _num_after(block, f"/{full_name}/stargazers"),
                "forks": _num_after(block, f"/{full_name}/forks"),
                "stars_period": int(period_m.group(1).replace(",", ""))
                if period_m
                else None,
            }
        )
    return repos


def fetch_repo_meta(full_name: str, token: str | None = None) -> dict | None:
    """通过 GitHub API 取仓库详情；失败（限额/网络）时返回 None，不中断流程。"""
    token = token or os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        raw = _get(f"https://api.github.com/repos/{full_name}", headers)
        data = json.loads(raw)
    except (urllib.error.URLError, json.JSONDecodeError):
        return None
    license_info = data.get("license") or {}
    return {
        "license_spdx": license_info.get("spdx_id"),
        "archived": bool(data.get("archived")),
        "pushed_at": (data.get("pushed_at") or "")[:10],
        "created_at": (data.get("created_at") or "")[:10],
        "topics": data.get("topics") or [],
        "homepage": data.get("homepage") or "",
        "open_issues": data.get("open_issues_count"),
        "stars_total_api": data.get("stargazers_count"),
        "forks_api": data.get("forks_count"),
    }
