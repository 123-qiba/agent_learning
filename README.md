# w1-w2-foundation · HN 热门内容并发查询 CLI

> 22 周 AI Agent 学习计划的 **W1–W2 工程地基产物**：一个有工程骨架、有测试、有重试、可配置、能并发的小项目。
> 目标不是功能多，而是把"脚本"做成"别人 clone 下来能跑、报错能定位、改动不炸"的工程代码。

## 功能

- 并发查询一个或多个关键词在 Hacker News 上的热门帖子（数据源：HN Algolia Search API，免 key）
- 每个关键词输出前 N 条：标题、points、链接
- 单个关键词失败不影响其他关键词；失败的打到 stderr，退出码为 1

## 快速开始

```powershell
cd pre
uv sync                                   # 按 uv.lock 建 .venv 并装依赖
Copy-Item .env.example .env               # 本地配置（.env 不入库）
uv run python -m foundation.cli -q RAG vLLM LangGraph -n 3
```

输出示例：

```
# RAG  命中 2281402 条，取前 3 条
   1. GameStop Is Rage Against the Financial Machine       ★ 1078  https://www.bloomberg.com/opinion/...
   2. Production RAG: what I learned from processing 5M+ documents ★  551  https://blog.abdellatif.io/...
   3. RAG Is Simpler Than You Think                        ★  516  https://www.lighthousenewsletter.com/...
# vLLM  命中 32740 条，取前 3 条
   1. vLLM: Easy, Fast, and Cheap LLM Serving with PagedAttention ★  295  https://vllm.ai/
# LangGraph  命中 284 条，取前 3 条
   1. LangManus: An Open-Source Manus Agent with LangChain + LangGraph ★  127  https://github.com/langmanus/...
```

## 命令参数

| 参数 | 说明 |
|---|---|
| `-q / --topic 词...` | 必填，一个或多个关键词 |
| `-n / --top N` | 每个关键词输出前 N 条（默认 5） |
| `-p / --per-page N` | 每个关键词向接口取多少条（默认 20） |
| `-h / --help` | 打印用法 |

## 测试

```powershell
uv run pytest            # 15 passed
uv run pytest -v         # 看每个用例
```

- `tests/` 全部离线：用 `httpx.MockTransport` 造假响应，不访问真实网络
- `retry_base_delay=0.0` 让重试测试不真的等退避
- 覆盖：模型校验 5 个、客户端（200/404/500 重试/重试用尽）4 个、服务层（解析 / 失败隔离 / 并发上限）3 个、CLI 格式化与参数 3 个

## 目录结构（五层职责）

```
pre/
├── pyproject.toml / uv.lock / .env.example / .gitignore
├── foundation/
│   ├── model.py     契约层：Story / SearchResult（Pydantic 校验，objectID→object_id，nbHits→total）
│   ├── config.py    配置层：Settings(BaseSettings) 从 .env / 环境变量读 5 个参数
│   ├── client.py    客户端层：ApiClient（async with、超时、指数退避重试、错误分类）
│   ├── service.py   服务层：search_stories / search_many（Semaphore 限并发 + gather + 失败隔离）
│   └── cli.py       入口层：argparse / 输出格式 / 退出码
└── tests/
    ├── test_model.py / test_client.py / test_service.py / test_cli.py
```

调用链：`cli → service → client → HN API`；`model` 与 `config` 是支撑层，被上层引用。
每层只和下一层打交道——改超时只动 `.env`，改字段只动 `model.py`，换接口只动 `client.py`。

## 配置项（`.env` / 环境变量）

| 变量 | 默认 | 说明 |
|---|---|---|
| `API_BASE_URL` | `https://hn.algolia.com/api/v1/` | 接口地址 |
| `TIMEOUT_SECONDS` | `10` | 单次请求超时 |
| `MAX_RETRIES` | `3` | 最多请求次数（含首次） |
| `CONCURRENCY` | `5` | 同时在飞的请求上限（Semaphore） |
| `RETRY_BASE_DELAY` | `0.5` | 指数退避基数：0.5 → 1.0 → 2.0 秒 |

优先级：构造参数 > 环境变量 > `.env` > 默认值。`.env` 不入库，`.env.example` 入库。

## 错误处理

| 情况 | 行为 |
|---|---|
| 200 | 返回 JSON |
| 404 / 其他 4xx | 立刻 `ApiError`，不重试 |
| 429 / 5xx / 超时 | 退避重试，最多 `MAX_RETRIES` 次 |
| 重试用尽 | `RetryableApiError` |
| 某关键词失败 | 该关键词输出错误文本到 stderr，其余关键词照常输出，退出码 1 |

## 设计决定

- **aliasing 到 Python 风格**：接口的 `objectID` / `nbHits` 通过 `Field(alias=...)` 映射为 `object_id` / `total`
- **可空字段显式标注**：`url` 在 Ask HN 类帖子为 `None` → `str | None`，CLI 兜底成 HN 帖子链接
- **只建模用到的字段**：接口 13 个字段只取 5 个，多出来的 pydantic 自动忽略
- **并发上限可配**：关键词数由用户给，同时在飞数由 `CONCURRENCY` 定；实测 4 个关键词串行 6.95s、并发 5 时 4.02s
- **测试不联网**：`transport=httpx.MockTransport(handler)` 注入假服务器
