# trending-digest

把 GitHub Trending 榜单变成**中文解读报告**的小工具：抓取日榜 / 周榜 / 月榜，逐个仓库补齐许可证、活跃度、部署信号，给出**落地评级（A–D）**，并附一份 75 秒短视频口播大纲模板。

> Turn GitHub Trending into a Chinese reading report: per-repo license red-lines, activity, deployability signals and a letter grade, plus a short-video script outline. Pure Python stdlib, no third-party dependencies.

## 为什么做这个

看 GitHub 榜单选项目时，真正决定"能不能落地"的往往不是星数，而是三件事：

1. **许可证**——是 MIT 随便用，还是 AGPL 传染、CC-BY-NC 禁商用、甚至压根没许可证；
2. **活跃度**——是上周还在推送，还是已经归档 / 一年没动静；
3. **部署信号**——有没有 Docker、Demo、一键部署，拿回来能不能快速跑起来。

trending-digest 把这三项做成规则初筛，一条命令生成报告，先帮你排掉明显不能用的，剩下的再人工细看。

## 快速开始

环境：Python 3.10+，**零第三方依赖**（只用标准库）。

```bash
# 在项目根目录直接运行
python -m trending_digest --period daily --top 10 --out report.md

# 或者安装成命令
pip install .
trending-digest --period weekly --top 15
```

常用参数：

| 参数 | 说明 |
|------|------|
| `--period daily\|weekly\|monthly` | 日榜 / 周榜 / 月榜，默认 daily |
| `--language python` | 只看某语言榜单，默认全部语言 |
| `--top 10` | 取榜单前 N 个，默认 10 |
| `--out report.md` | 输出到文件，默认打印到终端 |
| `--no-api` | 不调 GitHub API（评级会变粗） |

可选：设置环境变量 `GITHUB_TOKEN` 可提高 API 限额（未登录状态为 60 次/小时，一般够用）。

## 输出示例

报告包含四部分：总览表（排名 / 新增星 / 总星 / 语言 / 许可证 / 评级）、**红线提醒**（禁商用、无许可证、强 Copyleft 的仓库会被单独列出）、逐个解读（数据、许可证、活跃度、初筛备注）、口播大纲模板。完整样例见 [examples/sample-daily.md](examples/sample-daily.md)。

## 评级方法

综合分由三部分组成：

- **许可证（0–40 分）**：宽松许可（MIT / Apache-2.0 / BSD 等）40 分；弱 Copyleft 30 分；GPL 类 15 分；AGPL 类 5 分；禁商用或无许可证 0 分；未识别 10 分。
- **活跃度（0–30 分）**：30 天内有推送 30 分；半年内 20 分；一年内 10 分；超过一年 0 分。仓库已归档直接判 D。
- **部署信号（0–25 分）**：简介 / 主题中出现 Docker、Demo、一键部署、self-host 等关键词计分，有项目主页加 5 分。

总分 ≥75 为 A，≥55 为 B，≥35 为 C，其余为 D。**评级是初筛工具，不是结论**——最终采用前请打开仓库再确认一遍。

## 项目结构

```
trending_digest/
  fetch.py    # Trending 页面解析 + GitHub API
  analyze.py  # 许可证分类 / 活跃度 / 部署信号 / 评级
  report.py   # Markdown 报告渲染
  cli.py      # 命令行入口
tests/        # 单元测试（python -m unittest discover）
examples/     # 样例报告
```

## 开发

```bash
python -m unittest discover -s tests -v
```

## 路线图

- [ ] 抓取 README 摘要，生成更像人话的一句话点评
- [ ] `--language` 多语言榜单一次跑完
- [ ] HTML 输出与往期报告对比（新上榜 / 掉榜提醒）

## 许可证

MIT，见 [LICENSE](LICENSE)。
