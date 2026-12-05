"""落地性分析：许可证红线分类、活跃度、部署信号与综合评级。

评级是规则初筛，帮人快速排掉明显不能用的项目；最终判断仍需人工看一眼仓库。
"""

from __future__ import annotations

from datetime import date

# SPDX 基础标识（去掉 -only / -or-later 后缀后比对）
_PERMISSIVE = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "BSD-3-Clause-Clear",
    "ISC", "Unlicense", "CC0-1.0", "0BSD", "Zlib", "BSL-1.0", "Python-2.0",
}
_WEAK_COPYLEFT = {
    "MPL-2.0", "LGPL-2.1", "LGPL-3.0", "LGPL-2.0", "EPL-1.0", "EPL-2.0", "CDDL-1.0",
}
_COPYLEFT = {"GPL-2.0", "GPL-3.0"}
_STRONG_COPYLEFT = {"AGPL-1.0", "AGPL-3.0"}

_LICENSE_SCORE = {
    "permissive": 40,
    "weak": 30,
    "copyleft": 15,
    "strong": 5,
    "noncommercial": 0,
    "none": 0,
    "unknown": 10,
}

_DEPLOY_KEYWORDS = (
    "docker", "deploy", "vercel", "netlify", "railway", "render.com",
    "quickstart", "quick start", "one-click", "one click", "self-host",
    "self host", "demo", "playground", "install", "getting started",
)


def classify_license(spdx: str | None) -> tuple[str, str]:
    """返回 (类别代码, 中文说明)。类别决定商用红线程度。"""
    if not spdx:
        return "none", "无许可证（默认保留所有权利，不能直接商用）"
    if spdx == "NOASSERTION":
        return "unknown", "许可证未识别（需人工核对仓库 LICENSE 文件）"
    if "NC" in spdx.upper():
        return "noncommercial", f"{spdx}（含非商用条款，禁止商用）"
    base = spdx.replace("-only", "").replace("-or-later", "")
    if base in _PERMISSIVE:
        return "permissive", f"{spdx}（宽松许可，可商用，保留版权声明即可）"
    if base in _WEAK_COPYLEFT:
        return "weak", f"{spdx}（弱 Copyleft，可商用但有义务条款，需注意）"
    if base in _COPYLEFT:
        return "copyleft", f"{spdx}（Copyleft，衍生作品需开源，商用慎重）"
    if base in _STRONG_COPYLEFT:
        return "strong", f"{spdx}（强 Copyleft，网络服务也触发开源义务，商用高风险）"
    return "unknown", f"{spdx}（未收录的许可证，需人工核对）"


def activity_level(pushed_at: str, today: date | None = None) -> tuple[int | None, str]:
    """根据最近推送日期返回 (距今天数, 中文说明)。"""
    if not pushed_at:
        return None, "未知"
    today = today or date.today()
    try:
        y, m, d = (int(x) for x in pushed_at.split("-"))
        pushed = date(y, m, d)
    except (ValueError, TypeError):
        return None, "未知"
    days = (today - pushed).days
    if days <= 30:
        return days, "活跃（30 天内有推送）"
    if days <= 180:
        return days, "近期活跃（半年内有推送）"
    if days <= 365:
        return days, "沉寂（一年内无推送）"
    return days, "长期未更新（超过一年）"


def _activity_score(days: int | None) -> int:
    if days is None:
        return 0
    if days <= 30:
        return 30
    if days <= 180:
        return 20
    if days <= 365:
        return 10
    return 0


def deploy_signals(text: str) -> list[str]:
    """在简介/主题里找部署友好信号（Docker、Demo、一键部署等）。"""
    low = (text or "").lower()
    return [kw for kw in _DEPLOY_KEYWORDS if kw in low]


def grade(repo: dict, meta: dict | None) -> dict:
    """综合评级 A/B/C/D，附评分理由（全部来自可核对的数据）。"""
    reasons: list[str] = []
    if meta and meta.get("archived"):
        return {
            "grade": "D",
            "license_code": classify_license(meta.get("license_spdx"))[0],
            "license_label": classify_license(meta.get("license_spdx"))[1],
            "activity_days": None,
            "activity_label": "仓库已归档",
            "signals": [],
            "reasons": ["仓库已被作者归档，不再维护"],
        }

    spdx = meta.get("license_spdx") if meta else None
    lic_code, lic_label = classify_license(spdx)
    score = _LICENSE_SCORE[lic_code]
    if lic_code in ("noncommercial", "none"):
        reasons.append(f"许可证红线：{lic_label}")
    elif lic_code in ("copyleft", "strong"):
        reasons.append(f"许可证需注意：{lic_label}")
    elif lic_code == "unknown":
        reasons.append("许可证未确认，采用前需人工核对")

    pushed = meta.get("pushed_at", "") if meta else ""
    days, act_label = activity_level(pushed)
    score += _activity_score(days)
    if days is not None and days > 365:
        reasons.append("超过一年没有推送，维护状态存疑")

    text = " ".join(
        [
            repo.get("description", ""),
            " ".join(meta.get("topics", []) if meta else []),
            meta.get("homepage", "") if meta else "",
        ]
    )
    signals = deploy_signals(text)
    score += min(len(signals) * 5, 20)
    if meta and meta.get("homepage"):
        score += 5
    if signals:
        reasons.append(f"发现部署信号：{', '.join(signals[:4])}")
    if meta is None:
        reasons.append("未取到仓库详情（可能触发 GitHub API 限额），评级仅供参考")

    if score >= 75:
        g = "A"
    elif score >= 55:
        g = "B"
    elif score >= 35:
        g = "C"
    else:
        g = "D"
    return {
        "grade": g,
        "license_code": lic_code,
        "license_label": lic_label,
        "activity_days": days,
        "activity_label": act_label,
        "signals": signals,
        "reasons": reasons,
    }
