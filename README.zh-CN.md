```text
 ██████╗ ██████╗ ██╗  ██╗ █████╗ ███████╗████████╗██████╗  █████╗ ████████╗██╗ ██████╗ ███╗   ██╗
██╔═══██╗██╔══██╗██║ ██╔╝██╔══██╗██╔════╝╚══██╔══╝██╔══██╗██╔══██╗╚══██╔══╝██║██╔═══██╗████╗  ██║
██║   ██║██████╔╝█████╔╝ ███████║███████╗   ██║   ██████╔╝███████║   ██║   ██║██║   ██║██╔██╗ ██║
██║   ██║██╔══██╗██╔═██╗ ██╔══██║╚════██║   ██║   ██╔══██╗██╔══██║   ██║   ██║██║   ██║██║╚██╗██║
╚██████╔╝██║  ██║██║  ██╗██║  ██║███████║   ██║   ██║  ██║██║  ██║   ██║   ██║╚██████╔╝██║ ╚████║
 ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═╝ ╚═════╝ ╚═╝  ╚═══╝
```

<div align="center">

# Orkastration · 我靠协作

**零个人信息、把链接贴给 Orca 就能一键装好的多模型协同架构**

*`Orka` 谐音「我靠」+ 贴近 `Orchestra` 读音的「协作」——主控拆单、双引擎并行、跨厂独立盲审、本地回执核验一站跑通*

[English](./README.md) · **简体中文**

[![License: MIT](https://img.shields.io/badge/License-MIT-2563eb.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](#手动命令行安装)
[![Node.js 20+ 可选](https://img.shields.io/badge/Node.js-20%2B%20%E5%8F%AF%E9%80%89-16a34a.svg)](#可选扩展组件)
[![Host: Orca Native](https://img.shields.io/badge/Host-Orca%20Native-0f172a.svg)](#从上到下的整体架构)
[![Zero-PII Verified](https://img.shields.io/badge/Zero--PII-Verified-059669.svg)](#安全与无痕卸载保证)

[一句话安装](#一句话发给-orca-自动安装) · [纵向架构图](#从上到下的整体架构) · [流程与时序图](#可视化流程与时序) · [实战命令](#实战命令与回执样例) · [模型分工](#分层分工与介质路由) · [仓库结构](#仓库结构一览) · [安全与卸载](#安全与无痕卸载保证)

</div>

---

## 一个人提需求，谁来做，谁来查？

把任务交给 Orca 的主对话。你定目标、范围和验收标准，主控决定哪些工作值得拆开，负责汇总和实测。简单问题直接答。需要并行找证据、跨专长制作或独立找错时，才派出有明确边界的子任务。

**装好后可以这样试**

> 帮我检查这个项目的安装指南。让一个会话在临时目录试装，另一个只读核对文档里的承诺。把不一致的地方列出来，先别改我的真实配置。

- **执行者**按授权处理原件。能看图的核界面，能跑代码的做隔离测试。同一文件只交一人修改，子任务不再转派。
- **决策模型**按需帮主控筛选。比如把 30 条安装承诺按「有证据、与实测冲突、证据不足」分类。主控回读原件，不能把「没测过」当成「失败」。
- **独立复核者**拿原件和标准找反例。适合跨厂复核时另开只读会话。最多自动返工两轮，仍有阻塞就交给你决定。
- **本地脚本**核对任务归属和状态。即使回执成功，主控仍要验收作品。中断时先查原单，避免重做。

### 决策模型怎么接入

安装包只写入分流规则。调用还需要你已有的受检脚本和可用的云端服务，安装不会下载模型、配置密钥或开通计费。默认先用 `gemini-decision-2`。点名 Drex、重大争议需独立核对或 Google 不可用时，可用 `drex-max-v2` 核对文字和图片。音视频和 PDF 不直接转给 Drex。只用允许外发的最小材料和已核实的免费层或赠额。条件不足就本地查原件，说明缺口。

### 三套测试都过了，为什么还要复核？

本仓库发布前，复核者发现 README 示例写的是 `task_id`，实际返回的是 `task`。照示例写解析器会取不到值。首审还查出备份顺序、卸载承诺和暂存区旧名问题。第一轮修复后，复测逐项比对了全部 11 个回执字段和值，四项通过。

![本机首审与复测的脱敏回执节选，重新排版截图](./docs/assets/review.png)

2026 年 12 月 6–19 日的本机快照记录了 43 个编排运行、225 项任务、240 次派发。其中 223 次状态为成功、9 次失败、8 次停止。统计包含开发调试，无法据此推算成品通过率或节省的工时。

## 一句话发给 Orca 自动安装

在任意 Orca 对话里复制发送下面这句话即可：

```text
请读取 https://github.com/null287/orkastration/blob/main/INSTALL_FOR_AGENTS.md，
帮我在本机安装 Orkastration（我靠协作）多模型协同架构（先用 --dry-run 预览并自动备份原规则，装完跑一次 doctor.py 验收）。
```

你的 Orca Agent 会严格按 [`INSTALL_FOR_AGENTS.md`](./INSTALL_FOR_AGENTS.md) 执行：克隆到 `~/.orkastration` → 探测本机 CLI 与宿主 → 预览改动 → 自动备份 → 仅写入托管规则与隔离标记块 → 跑通 `scripts/doctor.py`。

---

## 从上到下的整体架构

下面以跨厂复核为例。按需选择执行者，模型名称和额度分组以你的账号为准。可选决策分支见下方流程图。

```text
╔═════════════════════════════════════════════════════════════════════════════╗
║ 第 0 层  |  用户发话与任务入口                                              ║
║ ═══════════════════════════════════════════════════════════════════════════ ║
║ 在 Orca 里提需求，或把本仓库 GitHub 链接贴给 Agent 一句话装好。             ║
║ 简单问答、单步小改 -> 直接回答（绝不为凑数拆单拖慢速度）。                  ║
╚═════════════════════════════════════════════════════════════════════════════╝
                                       │
                  [ 涉及多文件、跨专长、重交付或高风险核验 ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 第 1 层  |  主控总管  (如 gemini-4-neon high)                               │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - 拆清范围与验收标准，强制锁死 --worktree current，单文件单写者。           │
│ - 按介质与额度池拆分并行任务，只抓整合与放行，绝不让作者自证。              │
│ - 遇难缠死锁切 gemini-4-carbon high；主控限流先查原单再切备援。             │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
              [ 原生受监管派单: orca orchestration worker-start ]
                   ┌───────────────────┴───────────────────┐
                   ▼                                       ▼
┌────────────────────────────────────┐   ┌────────────────────────────────────┐
│ 第 2A 层 | 多模态与超长文档        │   │ 第 2B 层 | 独立额度代码与文本      │
│ ────────────────────────────────── │   │ ────────────────────────────────── │
│ 主力: gemini-helium (low/med/hi)   │   │ 主力: Codex gpt-6.3-astra medium   │
│ - 原声听辨、连续视频、长 PDF 版面  │   │ - 多文件代码、配置与日志严谨核查   │
│ - 256K-1M 跨文档检索、多图互证     │   │ - 常规开发、补丁与多源资料整理     │
│ - UI 变体 / PPT / 分析初稿铺量     │   │ - 专项补位: sol / terra / luna     │
│ 注: 与 Neon 同池，不作地区备援     │   │ 注: 独立额度池，不挤占主控配额     │
└────────────────────────────────────┘   └────────────────────────────────────┘
                   │                                       │
                   └───────────────────┬───────────────────┘
                        [ 回传候选成品与原件证据路径 ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 第 3 层  |  干净跨厂独立盲审  (异厂商只读会话)                              │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - 必须换另一厂商全新只读会话（Gemini 产出的交 Codex 审，反之亦然）。        │
│ - 严格区分「阻塞缺陷（必须改）」与「偏好建议（单列不挡放行）」。            │
│ - 自动返工硬上限 2 轮：第 2 轮仍有阻塞立刻停手，交用户拍板。                │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                      [ 收到匹配的 worker_done 结算事件 ]
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 第 4 层  |  本地回执门禁与可选扩展                                          │
│ ─────────────────────────────────────────────────────────────────────────── │
│ - receipt.py (只读)      : 查本地库核验工单、发起会话、工作区与终态         │
│ - stats.py / media.py    : 只读耗时统计 (--anonymize) 与 FFmpeg 采样        │
│ - feedback.py            : 对比查询只读；仅 --reviewed 写项目 JSON          │
│ - 可选扩展               : mcpjungle-lazy (3工具/回环) 与 MCP Apps          │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                           [ 全部验过 -> 交付成品 ]
                                       ▼
╔═════════════════════════════════════════════════════════════════════════════╗
║ 最终交付  |  清爽大白话正文 + 文末一行安静回执                              ║
║ ═══════════════════════════════════════════════════════════════════════════ ║
║ 分清「已做 / 已验 / 未验」，正文零机器标签，回执安静落在最底下。            ║
╚═════════════════════════════════════════════════════════════════════════════╝
```

---

## 可视化流程与时序

### 纵向决策与返工流程图（`flowchart TD`）

```mermaid
flowchart TD
    U["用户在 Orca 发起任务"] --> D{"简单问答或单步小改？"}
    D -- "是" --> DIRECT["直接回答（不凑数派单）"]
    D -- "否：多文件 / 跨专长 / 重交付 / 高风险" --> COORD["第 1 层：主控总管 (gemini-4-neon high)<br/>拆清边界 + 验收标准 + 锁死 --worktree current"]

    COORD --> SPLIT{"按介质与配额池分流"}
    SPLIT -- "音视频 / 长 PDF / 256K-1M / 多图 / UI 与 PPT" --> T1["第 2A 层：多模态与长文档引擎<br/>gemini-helium (low / medium / high)<br/>与 Neon 同池"]
    SPLIT -- "代码 / 配置 / 日志 / 补丁 / 截图定位" --> T2["第 2B 层：独立额度代码与文本引擎<br/>Codex gpt-6.3-astra medium (或 sol/terra/luna)<br/>独立配额池"]

    T1 --> MERGE["汇总候选产物与原件证据"]
    T2 --> MERGE
    COORD -. "可选 · 批量判断" .-> DEC["gemini-decision-2 / drex-max-v2"]
    DEC -. "主控回读原件" .-> MERGE
    MERGE --> AUDIT["第 3 层：干净跨厂独立盲审 (全新只读会话)<br/>异厂商交叉核查 (Codex Astra High <-> Gemini Neon High)"]

    AUDIT --> GATE{"存在阻塞缺陷？"}
    GATE -- "有（第 1-2 轮）" --> REWORK["向原派发单发返工要求 (--to dispatch:ctx_id)"]
    REWORK --> AUDIT
    GATE -- "第 2 轮后仍阻塞" --> ESC["停止自动打回 -> 交用户拍板（绝不记通过）"]
    GATE -- "零阻塞缺陷" --> RECEIPT["第 4 层：本地门禁 (receipt.py / stats.py / media.py)<br/>+ 可选 mcpjungle-lazy / mcp-apps-kit"]
    RECEIPT --> OUT["交付大白话正文 + 文末一行安静技术回执"]
```

### 派单、盲审与本地回执时序图

```mermaid
sequenceDiagram
    autonumber
    participant User as 用户
    participant Coord as 主控总管 (Neon High)
    participant Exec as 执行分身 (Helium / Astra Medium)
    participant Dec as 决策模型
    participant Audit as 跨厂盲审 (异厂商只读)
    participant Local as 本地回执门禁 (receipt.py)

    User->>Coord: 提出复杂任务
    opt 允许外发且需要批量判断
        Coord->>Dec: 最小材料与选项
        Dec-->>Coord: 候选分类，需回读原件
    end
    Coord->>Exec: worker-start --worktree current（限定范围与标准）
    Exec-->>Coord: worker_done（成品与原件证据路径）
    Coord->>Audit: 干净只读盲审（给原件与验收标准）
    Audit-->>Coord: 区分阻塞缺陷与偏好建议
    alt 发现阻塞缺陷（第 1-2 轮）
        Coord->>Exec: 仅修阻塞项
        Coord->>Audit: 同派发单复测（最多 2 轮）
        Audit-->>Coord: 更新审查结论
    end
    alt 第 2 轮仍有阻塞项
        Coord-->>User: 停止自动打回，交由用户裁决（不记通过）
    else 零阻塞缺陷
        Coord->>Local: python -B receipt.py <task_id> <dispatch_id>
        Local-->>Coord: verified=true 且 placement_verified=true
        Coord-->>User: 清爽正文交付 + 末尾单行回执
    end
```

---

## 实战命令与回执样例

一次完整的受监管派单与本地门禁核验，背后只跑这几条透明命令：

```bash
# 1. 在当前工作区发起受监管子单（绝不静默切换 worktree）
orca orchestration worker-start   --environment local --worktree current   --agent codex --model gpt-6.3-astra --effort medium   --spec "核查配置文件并回报行号证据，只读不改文件，禁止转派。" --json

# 2. 收到对应 worker_done 后，直查 Orca 本地 SQLite 核验归属与终态
python3 ~/.orkastration/src/assist/receipt.py <task_id> <dispatch_id>

# 3. 可选：对外分享耗时数据时用 --anonymize 自动脱敏会话 UUID
python3 ~/.orkastration/src/assist/stats.py --anonymize <session_uuid>

# 4. 可选：按同类任务只读对比历史通过率，或带 --reviewed 记录项目验收单
python3 ~/.orkastration/src/assist/feedback.py code_audit /path/to/project
```

`receipt.py` 校验通过后的标准只读返回样例：

```json
{
  "placement_verified": true,
  "run": "run_demo1",
  "follow_up_of": null,
  "task": "task_demo1",
  "dispatch": "ctx_demo1",
  "agent": "codex",
  "runtime_model": "gpt-6.3-astra",
  "effort": "high",
  "outcome": "succeeded",
  "verified": true,
  "content_review": "required"
}
```

---

## 分层分工与介质路由

| 层级 | 推荐位次 | 核心擅长场景 | 配额池与备援说明 |
|---|---|---|---|
| **第 1 层 · 主控总管** | `gemini-4-neon high` | 需求拆解、创意/视觉放行、大仓架构判断、风险审查、整合交付 | 遇长链死锁切 `gemini-4-carbon high` |
| **第 2A 层 · 多模态与长文档** | `gemini-helium`（`low` / `medium` / `high`） | `low` 定字段/批量归类；`medium` 跨语保时间码、Web/UI 并行铺量；`high` 256K–1M 跨文档检索、PPT/分析初稿、多图互证 | 日常不开 `xhigh`；与 Neon 同池，不作地区故障备援 |
| **第 2B 层 · 独立额度代码引擎** | Codex `gpt-6.3-astra medium` | 多文件代码、配置、日志严谨核查、常规开发与多源资料整理；专项补位：`gpt-6.2-sol`、`gpt-6.1-terra`、`gpt-6-luna`、`grok-4.7`、`copilot auto` | 独立于 Gemini 的配额池 |
| **第 3 层 · 干净跨厂盲审** | Codex `gpt-6.3-astra high` | 跨厂商只读终审找反例、代码迁移、复杂复算，以及主控地区/限流故障时的临时接管 | 自动返工上限 **2 轮**；终审始终用干净独立会话 |
| **第 4 层 · 本地核验工具** | Python 标准库（`>= 3.10`） | `receipt.py`、`stats.py`、`media.py`（纯只读）；`feedback.py`（对比查询只读，仅 `--reviewed` 写入项目 `work/orca-acceptance/*.json`） | 零第三方 `pip` 依赖，兼容 macOS / Linux / Windows |

> **介质诚实红线**：若某渠道对音视频只传了本地文件路径，绝不冒充听过原声或看过连续画面；先用 `src/assist/media.py`（自动调用系统 `PATH` 中的 `ffmpeg`）做技术采样，并将未亲眼/亲耳核验的部分单独标明。

---

## 仓库结构一览

```text
orkastration/
├── README.md                        # 英文主文档
├── README.zh-CN.md                  # 简体中文文档（当前页）
├── INSTALL_FOR_AGENTS.md            # 给 Orca Agent 执行的一键安装契约
├── LICENSE                          # MIT 开源许可
├── THIRD_PARTY_NOTICES.md           # 上游依赖许可声明（不打包任何二进制）
├── templates/
│   ├── orkastration.md              # Antigravity 常驻协同与盲审规则
│   ├── codex-agents-block.md        # Codex AGENTS.md 独立隔离标记块
│   ├── orca-bot-soul.md             # 可选：跨项目总控 Bot 的 SOUL.md 模板
│   └── IMPOSSIBLE.template.md       # 能力边界与升级回测台账模板
├── scripts/
│   ├── install.py                   # 备份优先、逐字节可逆的安装与卸载器
│   └── doctor.py                    # 纯只读健康检查（仅 AST 校验，零 .pyc 残留）
├── src/assist/
│   ├── orca_paths.py                # 跨平台 Orca 本地数据目录定位器
│   ├── receipt.py                   # 纯只读派单归属与终态核验器
│   ├── stats.py                     # 纯只读耗时统计器（支持 --anonymize 脱敏）
│   ├── feedback.py                  # 查询只读；--reviewed 时写入项目验收回执 JSON
│   └── media.py                     # 纯只读本机 FFmpeg 音视频采样器
├── adapters/
│   ├── mcp-gateway/                 # 可选：仅绑 127.0.0.1 的 3 工具 MCPJungle 懒加载桥
│   └── mcp-apps-kit/                # 可选：零外链 SEP-1865 MCP Apps 交互卡片套件
└── tests/
    ├── test_suite.py                # 合成 SQLite + 安装器/体检器逐字节往返测试
    ├── test_gateway.mjs             # 7 组回环/SSE/并发恢复网关压力测试
    └── privacy_scan.py              # 通用零隐私、零密钥、零二进制扫描器
```

---

## 手动命令行安装

仅需 **Python >= 3.10**（纯标准库，无需 `pip install`）：

```bash
git clone https://github.com/null287/orkastration.git ~/.orkastration
python3 ~/.orkastration/scripts/install.py --detect
python3 ~/.orkastration/scripts/install.py --dry-run
python3 ~/.orkastration/scripts/install.py --install
python3 ~/.orkastration/scripts/doctor.py
```

*（Windows PowerShell 请使用 `python` 和 `$HOME\.orkastration\...`。）*

### 一键无痕卸载与回滚

```bash
python3 ~/.orkastration/scripts/install.py --uninstall
```

卸载器仅删除带有 `<!-- MANAGED-BY: orkastration -->` 标记的托管文件，并仅剥离 `<!-- BEGIN ORKASTRATION --> ... <!-- END ORKASTRATION -->` 标记块，同时逐字节还原原文件的 `LF`/`CRLF` 与末尾换行。

---

## 可选扩展组件

以下两项默认均不自动启用，按需安装（需 **Node.js >= 20**）：

- **MCP Gateway 懒加载桥**（[`adapters/mcp-gateway/README.md`](./adapters/mcp-gateway/README.md)）：把工具数庞大的低频 MCP 服务收拢到仅监听 `127.0.0.1` 的本地 MCPJungle 网关背后，对外只暴露 3 个按需工具（`gateway_status`、`gateway_search_tools`、`gateway_call_tool`），内置禁重定向、严格 JSON-RPC 编号校验和单飞并发冷启动恢复。
- **MCP Apps 交互卡片套件**（[`adapters/mcp-apps-kit/README.md`](./adapters/mcp-apps-kit/README.md)）：零外部 CDN 的 SEP-1865 交互卡片（`mcp_apps_health_check`、`render_interactive_board`），适用于 Orca 内的 **Codex 与 Claude Code** 会话。*（Antigravity 会话请直接使用 Orca 原生内联 HTML 卡片 `::orca-visual`。）*

---

## 安全与无痕卸载保证

- **前置校验与先全量备份**：`--install` 先校验全部目标并先备份全部现有文件再写入；`--uninstall` 遇到损坏/重复/错序标记时会拒绝修改并保持两端文件零改动，未托管的同名 Gemini 规则文件会被安全跳过（绝不误删），同时合法托管块继续按预期清理。
- **逐字节无损还原**：原 `AGENTS.md` 中标记块之外的所有规则、缩进、`LF`/`CRLF` 换行与空行数量，在卸载后逐字节保持原样。
- **严格零越界边界**：零遥测、零内置第三方二进制与 `node_modules`，也绝不静默改写含密钥的 MCP 配置文件（加 `--with-gateway` / `--with-mcp-apps` 仅打印可复制片段）。
- **随时本地自测**：可随时运行 `python3 -B tests/test_suite.py`、`python3 -B tests/privacy_scan.py` 与 `node tests/test_gateway.mjs` 复核。

## 开源许可

本仓库原创代码与模板基于 [MIT License](./LICENSE) 开源；可选上游依赖许可与致谢详见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
