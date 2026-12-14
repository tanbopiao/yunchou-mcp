<!-- mcp-name: io.github.tanbopiao/yunchou-mcp -->
# 运筹 yunchou —— 智能体任务计划管理 MCP server

> 铭文：**运筹帷幄之中，决胜千里之外**。出自《史记·高祖本纪》。
> 给智能体一块任务黑板：立计划、拆任务、按依赖流转，一步一步打到底。

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
一个纯标准库、单文件、零第三方依赖的 MCP server：把任务计划与拆解、依赖、状态流转
持久化到一个 JSON 文件，供智能体按序执行。

## 功能

九个工具，覆盖 plan → split → execute/verify → list/query 核心场景：

- `plan_task`：创建任务计划（任务目标与背景）；
- `split_tasks`：把计划拆成子任务列表（含依赖与优先顺序）；
- `list_tasks`：列出任务（可按状态过滤：pending / in_progress / completed）；
- `query_task`：按关键词搜索任务；
- `get_task_detail`：查看单个任务详情；
- `update_task`：更新任务状态或内容；
- `delete_task`：删除单个任务；
- `clear_all_tasks`：清空全部计划与任务；
- `get_next_task`：取下一个可执行任务（依赖已全部完成）。

数据落盘为单个 `tasks.json`，写入走临时文件 + `os.replace` 原子替换。

## 用法

```bash
python3 yunchou.py --data /path/to/tasks-dir
# 默认环境变量 YUNCHOU_DATA，再退到 ./yunchou-tasks
```

### MCP 客户端配置示例

```json
{
  "mcpServers": {
    "yunchou": {
      "command": "python3",
      "args": ["/path/to/yunchou.py", "--data", "/path/to/tasks-dir"]
    }
  }
}
```

## 与上游的取舍

上游 [cjo4m06/mcp-shrimp-task-manager](https://github.com/cjo4m06/mcp-shrimp-task-manager)（MIT）
为 TypeScript 约 6686 行，带 express WebGUI 与 git 版本管理（shell 拼接）。
其 WebGUI 存在 5 个公开安全漏洞（issue [#128](https://github.com/cjo4m06/mcp-shrimp-task-manager/issues/128)–[#133](https://github.com/cjo4m06/mcp-shrimp-task-manager/issues/133)：
存储型 XSS、无鉴权 CORS 任意文件读写并泄露 OpenAI key、绑定 0.0.0.0、路径注入、git commit 注入）。

本算子的取舍：

| 维度 | 上游 | 本算子 |
| --- | --- | --- |
| 规模 | TypeScript 约 6686 行 | 单文件约 220 行 |
| 依赖 | MCP SDK、express 等 | 零依赖，纯标准库 |
| WebGUI / git 版本管理 | 有（漏洞面所在） | 砍掉；漏洞面归零 |
| shell 调用 | git 操作走 shell | 无任何 shell 调用 |
| 核心场景 | 任务计划/拆分/流转 + WebGUI | 保留任务数据模型与计划/拆分/查询/流转核心 |

## 边界（如实声明）

- 数据存单个 `tasks.json`，无并发写保护；多客户端同时写同一数据目录请自行协调；
- 无内置提醒、定时或通知能力，只管任务数据；
- 砍掉 WebGUI，纯工具调用界面。

## 致谢与理念

- 上游项目：[cjo4m06/mcp-shrimp-task-manager](https://github.com/cjo4m06/mcp-shrimp-task-manager)（MIT License），感谢其开源探索；
- 本算子为**独立重写、无代码血缘**：未复制上游任何代码，仅借鉴其公开文档中的功能语义与已知问题；
- 复刻哲学：轻量化——单文件、零依赖、纯标准库，把一个功能做对、做小、可审计；
- 铭文出处：《史记·高祖本纪》。

## License

MIT © tanbopiao


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is yunchou-mcp?**
运筹 yunchou —— 智能体任务计划管理 MCP server (yunchou-mcp) — 一个纯标准库、单文件、零第三方依赖的 MCP server：把任务计划与拆解、依赖、状态流转 持久化到一个 JSON 文件，供智能体按序执行。. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.

<!-- ECOSYSTEM:START -->
---
**生态导航**：本作品属于 [元枢工具货架](https://github.com/tanbopiao)（32 件 MCP，自动聚合）。
同门：[tanze](https://github.com/tanbopiao/tanze)（深研） · [pialuo](https://github.com/tanbopiao/pialuo)（网页提取） · [wengu](https://github.com/tanbopiao/wengu)（跨会话记忆） · [jiwei](https://github.com/tanbopiao/jiwei)（像素特效） · [constraint-runtime](https://github.com/tanbopiao/constraint-runtime)（约束治理） · [agent-eval-engine](https://github.com/tanbopiao/agent-eval-engine)（可验证评测） · [全部作品](https://github.com/tanbopiao)
<!-- ECOSYSTEM:END -->
