# -*- coding: utf-8 -*-
"""
信源配置 —— 面向股票 / 期货交易者的每日简报

DOMESTIC  = 国内出口即可访问
OVERSEAS  = 需海外出口（GitHub Actions / 云函数 / VPS），本地跑会自动跳过
weight    = 排序权重，10 = 最高
"""

# ---------------------------------------------------------------- 国内可直连
DOMESTIC = [
    # ---- 宏观与利率 ----
    {"name": "WSJ Markets", "cat": "宏观与利率", "weight": 9,
     "url": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml"},
    {"name": "中新网·财经", "cat": "宏观与利率", "weight": 7,
     "url": "https://www.chinanews.com.cn/rss/finance.xml"},

    # ---- 股市与财报 ----
    {"name": "WSJ Business", "cat": "股市与财报", "weight": 9,
     "url": "https://feeds.a.dj.com/rss/WSJcomUSBusiness.xml"},
    {"name": "CNBC", "cat": "股市与财报", "weight": 8,
     "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html"},

    # ---- 产业与技术 ----
    {"name": "MIT Tech Review", "cat": "产业与技术", "weight": 8,
     "url": "https://www.technologyreview.com/feed/"},
    {"name": "Hacker News", "cat": "产业与技术", "weight": 6, "special": "hn"},
    {"name": "36氪", "cat": "产业与技术", "weight": 8,
     "url": "https://www.36kr.com/feed"},
    {"name": "IT之家", "cat": "产业与技术", "weight": 6,
     "url": "https://www.ithome.com/rss/"},

    # ---- 政策与地缘 ----
    {"name": "中新网·要闻", "cat": "政策与地缘", "weight": 8,
     "url": "https://www.chinanews.com.cn/rss/scroll-news.xml"},
    {"name": "中新网·国际", "cat": "政策与地缘", "weight": 8,
     "url": "https://www.chinanews.com.cn/rss/world.xml"},

    # ---- 存储与显卡 ----
    {"name": "DigiTimes", "cat": "存储与显卡", "weight": 9,
     "url": "https://www.digitimes.com/rss/daily.xml"},
    {"name": "快科技", "cat": "存储与显卡", "weight": 7,
     "url": "https://rss.mydrivers.com/rss.aspx?Tid=1", "gate": "chip_price"},
    {"name": "ServeTheHome", "cat": "存储与显卡", "weight": 7,
     "url": "https://www.servethehome.com/feed/"},
]

# ---------------------------------------------------------------- 需海外出口
OVERSEAS = [
    # ---- 宏观与利率 ----
    {"name": "Federal Reserve", "cat": "宏观与利率", "weight": 10,
     "url": "https://www.federalreserve.gov/feeds/press_all.xml"},
    {"name": "CNBC Economy", "cat": "宏观与利率", "weight": 9,
     "url": "https://www.cnbc.com/id/10000664/device/rss/rss.html"},
    {"name": "Google News·宏观", "cat": "宏观与利率", "weight": 7,
     "url": "https://news.google.com/rss/search?q=inflation+OR+rate+cut+OR+treasury+yield+when:1d&hl=en-US&gl=US&ceid=US:en"},

    # ---- 商品与期货 ----
    {"name": "OilPrice", "cat": "商品与期货", "weight": 9,
     "url": "https://oilprice.com/rss/main"},
    {"name": "Hellenic Shipping", "cat": "商品与期货", "weight": 8,
     "url": "https://www.hellenicshippingnews.com/feed/"},
    {"name": "gCaptain", "cat": "商品与期货", "weight": 7,
     "url": "https://gcaptain.com/feed/"},
    {"name": "Google News·商品", "cat": "商品与期货", "weight": 7,
     "url": "https://news.google.com/rss/search?q=crude+oil+OR+gold+OR+copper+OR+natural+gas+when:1d&hl=en-US&gl=US&ceid=US:en"},

    # ---- 股市与财报 ----
    {"name": "FT", "cat": "股市与财报", "weight": 10,
     "url": "https://www.ft.com/rss/home"},
    {"name": "Seeking Alpha", "cat": "股市与财报", "weight": 8,
     "url": "https://seekingalpha.com/feed.xml"},
    {"name": "MarketWatch", "cat": "股市与财报", "weight": 7,
     "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories"},
    {"name": "Google News·市场", "cat": "股市与财报", "weight": 7,
     "url": "https://news.google.com/rss/search?q=stock+market+OR+earnings+OR+guidance+when:1d&hl=en-US&gl=US&ceid=US:en"},

    # ---- 产业与技术 ----
    {"name": "TechCrunch", "cat": "产业与技术", "weight": 8,
     "url": "https://techcrunch.com/feed/"},
    {"name": "Ars Technica", "cat": "产业与技术", "weight": 8,
     "url": "https://arstechnica.com/feed/"},
    {"name": "OpenAI", "cat": "产业与技术", "weight": 8,
     "url": "https://openai.com/news/rss.xml"},
    {"name": "arXiv cs.AI", "cat": "产业与技术", "weight": 6,
     "url": "https://rss.arxiv.org/rss/cs.AI"},
    {"name": "Tom's Hardware", "cat": "存储与显卡", "weight": 8,
     "url": "https://www.tomshardware.com/feeds/all"},

    # ---- 政策与地缘 ----
    {"name": "BBC World", "cat": "政策与地缘", "weight": 10,
     "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"name": "NYT World", "cat": "政策与地缘", "weight": 9,
     "url": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"},
    {"name": "Al Jazeera", "cat": "政策与地缘", "weight": 7,
     "url": "https://www.aljazeera.com/xml/rss/all.xml"},
    {"name": "Google News·世界", "cat": "政策与地缘", "weight": 7,
     "url": "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en"},

    {"name": "Wccftech", "cat": "存储与显卡", "weight": 8,
     "url": "https://wccftech.com/feed/"},
    {"name": "TechPowerUp", "cat": "存储与显卡", "weight": 8,
     "url": "https://www.techpowerup.com/rss/news"},
    {"name": "Phoronix", "cat": "存储与显卡", "weight": 6,
     "url": "https://www.phoronix.com/rss.php"},
]

ALL_FEEDS = DOMESTIC + OVERSEAS

HN_API = "https://hacker-news.firebaseio.com/v0"
HN_SEARCH = "https://hn.algolia.com/api/v1/search"
GITHUB_SEARCH = "https://api.github.com/search/repositories"

# ---------------------------------------------------------------------------
# 社区雷达：抓「媒体转载之前」的原始信号。
# hx170（CMP 170HX 破解成 80GB A100）这类事件，最早出现在 HN 的低分帖和 GitHub
# 工具仓库里，媒体报道通常晚半天到数天，等媒体出稿价格窗口可能已经关了。
# ---------------------------------------------------------------------------
RADAR_HN_QUERIES = [
    # 显卡解锁 / 魔改
    "170HX", "CMP 170HX", "GA100", "vram mod", "vram unlock",
    "GPU unlock", "bios mod", "e-waste GPU", "RTX 4090 48GB", "mining GPU unlock",
    # 内存 / 显存 供需与价格
    "DRAM price", "NAND price", "HBM shortage", "memory shortage",
    "DRAM contract price", "GDDR price", "memory price hike",
]
RADAR_GITHUB_QUERIES = [
    "cmp 170hx", "ga100", "hbm unlock", "gpu bios mod", "gpu vram unlock",
    "vram expand", "memory mod",
]
# GitHub 里游戏 MOD 也爱写 "vram unlock"，按描述里的游戏词排掉
RADAR_GITHUB_DROP = ("game", "vulkan", "emulator", "bloodborne", "nintendo",
                     "ps1", "retro", "pokemon", "minecraft")
RADAR_HOURS = 72          # 只回看最近 72 小时
RADAR_MIN_POINTS = 0      # 0 分也要，早期信号本来就没人投票

# 本机自有代理时可填，如 "http://127.0.0.1:7890"；留空则直连
PROXY = ""

# 每日总条数的软性区间：重大事件多时放宽，平淡时收窄
TOTAL_MIN, TOTAL_MAX = 14, 24
# 兜底模式（无 LLM）下每板块取几条
FALLBACK_PER = 3
