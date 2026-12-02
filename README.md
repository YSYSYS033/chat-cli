# chat-cli

> 命令行调用 DeepSeek 模型：一次性回答 + 流式输出 + token/成本统计。
> W3 练手项目，也是后面所有 Agent 项目的「模型调用底座」。

## 安装与配置

```powershell
cd D:\deepseek\agent-portfolio\chat-cli
uv sync
$env:DEEPSEEK_API_KEY = "sk-你的key"
```

> API Key 在 https://platform.deepseek.com/api_keys 创建。
> 不要把 key 写进代码或提交到 Git；临时用环境变量，长期用 `.env`（已在 `.gitignore` 里）。

## 用法

```powershell
# 一次性回答（带 token 和成本统计）
uv run chat-cli "用一句话解释什么是 RAG"

# 流式输出（逐字打印）
uv run chat-cli "写一首关于程序员的五言绝句" --stream

# 换模型
uv run chat-cli "解释一下什么是向量数据库" --model deepseek-reasoner

# 自定义系统提示词
uv run chat-cli "总结一下这段话" --system "你是一个严谨的技术编辑"

# 看看累计花了多少钱
uv run chat-cli --costs

# 多轮对话：续接上次，带上历史
uv run chat-cli "什么是 RAG"        
uv run chat-cli "那我该从哪开始" --continue

# 查看历史 / 重新开始
uv run chat-cli --history
uv run chat-cli --new "换个话题"
```

## 多轮对话的代价（重要）

第 N 轮调用会把**前面所有消息**一起发给模型，所以：

| 轮次 | 大约发送的 token |
|---|---|
| 第 1 轮 | 只发 1 个问题 |
| 第 5 轮 | 前 4 轮问答 + 新问题 |
| 第 20 轮 | 前 19 轮全部，可能几千 token |

**上下文越长，每轮越贵、越慢**，超过模型上限还会报错。真实 Agent 会用「滑动窗口」「摘要记忆」来解决，那是 W7 的内容。

输出示例：

```
RAG 是「先检索、再生成」：先从知识库找出相关片段，再把片段塞给模型回答。

[tokens] 输入 38 / 输出 56 / 合计 94
[cost] 0.000524 元
```

## 出错时会发生什么

| 情况 | 处理 |
|---|---|
| 401 Key 无效 | 提示「API Key 无效或已过期」，不重试 |
| 402 余额不足 | 提示去充值，不重试 |
| 429 限流 | 自动重试（1s → 2s → 4s 退避），仍失败则提示 |
| 超时 / 网络错误 | 自动重试 |
| 5xx 服务端错误 | 自动重试 |
| 4xx 参数错误 | 直接报错，不重试 |

重试次数用 `--retries N` 调整（默认 2 次）。

## 成本记账

每次非流式调用会追加一行到 `~/.chat-cli-costs.jsonl`：

```json
{"time":"2026-12-02T05:20:11+00:00","model":"deepseek-chat","prompt_tokens":38,"completion_tokens":56,"cost":0.000524}
```

`uv run chat-cli --costs` 汇总累计调用次数、token 和费用。

## 目录结构

```
chat-cli/
├─ src/chat_cli/
│  ├─ cli.py       # 命令行入口（argparse）
│  ├─ client.py    # LLM 客户端封装（chat / stream / 重试）
│  ├─ cost.py      # 价格表与成本估算
│  ├─ costlog.py   # 成本记账（JSONL）
│  ├─ errors.py    # 错误翻译与重试判断
│  └─ session.py   # 会话历史（多轮对话）
├─ tests/
│  ├─ fakes.py     # 假 SDK 对象，测试不联网
│  ├─ conftest.py  # 把状态文件重定向到临时目录
│  ├─ test_client.py
│  ├─ test_cost.py
│  ├─ test_costlog.py
│  ├─ test_errors.py
│  ├─ test_retry.py
│  ├─ test_session.py
│  └─ test_cli.py
└─ pyproject.toml
```

## 设计说明

1. **SDK 只出现在 `build_client()` 里**：其余代码依赖接口而非具体实现，测试时塞一个假客户端即可，不需要联网也不需要 key。
2. **成本单独成模块**：价格表集中一处，换模型/调价只改 `PRICING`。
3. **流式与非流式分开**：流式体验好但拿不到完整 usage；非流式能精确算钱。两种都保留。

## 开发

```powershell
uv run pytest        # 35 个测试（全部离线）
uv run ruff check .
uv run ruff format .
```

## 待办（W3 后续）

- [x] 多轮对话（保存会话历史）
- [x] 重试与超时（429 / 超时 / 5xx）
- [x] 把每次调用的 token 和成本写进日志文件
- [ ] 流式模式也统计 usage（`stream_options={"include_usage": true}`）
