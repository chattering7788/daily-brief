# 全球日报 · daily-brief

每天 07:30（北京时间）自动抓取全球信源，提炼成中文简报，生成网页并推送到手机。

## 链路

```
collect.py    ~30 个信源并发抓取 → 降噪过滤 → 标题相似度去重 → 48h 新鲜度筛选
    ↓ data/latest.json
summarize.py  大模型精选 + 翻译 + 写摘要（无 key 时降级为按权重直取）
    ↓ data/digest.json
render.py     渲染 output/全球日报_YYYY-MM-DD.html
    ↓
push.py       Server酱（微信）/ Bark（iOS）/ Telegram
```

`python main.py` 一条命令跑全流程，`python main.py --no-push` 只生成不推送。

## 板块

| 板块 | 筛选标准 | 每期条数 |
|---|---|---|
| **套利窗口** | 技术破解/解锁带来的价值重估、区域价差、停产涨价、抢跑发售、监管截止日、时区差造成的可操作窗口 | 4 |
| AI 与前沿技术 | 只留有实质进展的（新模型/新能力/新架构/关键数据） | 4 |
| 财经与投资 | 只留有数字和因果的（价差、资金流向、政策落地） | 4 |
| 政策与地缘 | 只留会改变商业预期的（管制、关税、监管落地、冲突升级） | 4 |

套利窗口板块的每条额外带 `window` 字段，标注窗口状态：`窗口已关闭` / `还剩约 3 天` / `价差仍在扩大` / `国内尚未跟进`。

## 信源分层（重要）

`sources.py` 里分两组：

- **DOMESTIC** — 国内网络可直连：MIT Tech Review、TechCrunch、OpenAI、Google DeepMind、arXiv、Hacker News、WSJ、CNBC、中新网、36氪、IT之家、少数派
- **OVERSEAS** — 需海外出口：BBC、NYT、FT、Al Jazeera、Google News、GDELT

本地跑时不可达的源会自动跳过并记入 `sources_failed`，不会中断。

## 部署到 GitHub Actions（推荐）

海外 runner 直连全部信源，本地零配置。

1. 新建仓库，把本目录推到 GitHub
2. 仓库 Settings → Secrets and variables → Actions
   - **Secrets**: `LLM_API_KEY`（必填）、`SERVERCHAN_KEY` 或 `BARK_KEY`
   - **Variables**: `LLM_BASE_URL`（默认 `https://api.deepseek.com/v1`）、`LLM_MODEL`（默认 `deepseek-chat`）、`PAGES_URL`
3. Settings → Pages → Source 选 `main` 分支根目录，日报就能在线看
4. 工作流见 `.github/workflows/daily.yml`，定时为 UTC 23:30（北京 07:30），刻意避开整点拥堵

手动触发：Actions → daily-brief → Run workflow。

## 本机跑

```bash
pip install -r requirements.txt
set LLM_API_KEY=sk-xxx
set SERVERCHAN_KEY=SCTxxxx
python main.py
```

如果本机已有代理，在 `sources.py` 里填 `PROXY = "http://127.0.0.1:7890"`，海外源立刻可用。

## 已知限制

- Reuters 已在 2020 年关停公开 RSS，没有可订阅源，只能靠抓取或聚合 API
- GDELT DOC API 有频率限制，密集请求会返回 429
- 免费新闻 API（NewsAPI / GNews）普遍有 12–24 小时延迟且禁止商用
- GitHub Actions 的定时任务可能延迟 5–20 分钟触发
