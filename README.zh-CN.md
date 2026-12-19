<div align="center">

# Orca Multi-Model Kit

**零个人信息、发链接给 Orca 即可一键装机的多模型协同架构套件**

将旗舰统筹模型（**Gemini Neon**）、高速多模态与超长上下文执行引擎（**Gemini Helium**）、独立周池代码核查主力（**Codex Astra Medium**）、跨厂商干净独立终审（**Codex Astra High**）以及本机确定性回执验真（`receipt.py`）串成一套开箱即用的生产级协作流水线。

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Python-%3E%3D%203.10-3776AB.svg?logo=python&logoColor=white" alt="Python >= 3.10" />
  <img src="https://img.shields.io/badge/Node.js-%3E%3D%2020%20(可选)-339933.svg?logo=node.js&logoColor=white" alt="Node.js >= 20 可选" />
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-475569.svg" alt="跨平台支持" />
  <img src="https://img.shields.io/badge/Orca-原生多模型编排-059669.svg" alt="Orca 原生编排" />
</p>

<p>
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

<p>
  <a href="#在-orca-里发一句链接即可一键安装">一键装机</a> ·
  <a href="#整体可视化架构">可视化架构</a> ·
  <a href="#按任务自动分流与终审闭环">分流与闭环</a> ·
  <a href="#仓库目录与组件一览">组件一览</a> ·
  <a href="#手动安装与无损卸载">手动安装</a> ·
  <a href="#安全底线与开源许可">安全与许可</a>
</p>

</div>

---

## 在 Orca 里发一句链接即可一键安装

把下面这句话直接复制发给 Orca 里的任意主聊天，AI 会自动探测你的系统与已装工具、先预演并备份原规则，再完成安装和只读体检：

```text
请读取 https://github.com/null287/orca-multi-model-kit/blob/main/INSTALL_FOR_AGENTS.md，帮我在本机安装这套多模型协同架构（先用 --dry-run 预览并自动备份原规则，装完跑一次 doctor.py 验收）。
```

---

## 为什么要做这套架构

所有任务都压给单个模型，日常很快会撞上三堵墙：

1. **单模型盲区**：让写代码的模型自己给自己验收，很难抓出协议边界、并发竞态和状态机漏洞。
2. **额度与速度错配**：拿最贵的旗舰去干超长文档初筛、并行出多版前端样稿或批量代码核查，又慢又烧额度。
3. **重型 MCP 撑爆上下文**：每次开新对话都把几百个低频工具定义全塞进提示词，拖慢响应还浪费窗口预算。

---

## 整体可视化架构

<p align="center">
  <img src="docs/assets/architecture-zh.svg" alt="Orca 多模型协同架构总览图" width="100%" />
</p>

---

## 按任务自动分流与终审闭环

### 1. 按介质与风险自动选路

```mermaid
flowchart LR
  U["你在 Orca 发起任务"] --> C{"大脑总控\n(Gemini 4 Neon High)"}
  C -->|"简单问答 / 单行小改"| D["直接交付"]
  C -->|"256K-1M 长文档 · PPT 初稿\nWeb/UI 并行铺量 · 音视频"| H["Gemini Helium\n(Medium / High)"]
  C -->|"代码 · 配置 · 日志\n多文件严谨核查"| A1["Codex GPT-6.3 Astra\n(Medium · 独立周池)"]
  C -->|"多步死锁 / 疑难排障"| CB["Gemini 4 Carbon\n(High 攻坚)"]
  H --> AU["跨厂商干净独立终审\n(Codex GPT-6.3 Astra High)"]
  A1 --> AU
  AU --> R["本机确定性回执验真\n(src/assist/receipt.py)"]
  R --> F["主控整合交付"]
```

### 2. 受监管派单与两轮返工熔断机制

```mermaid
sequenceDiagram
  participant Owner as 本人（拍板方）
  participant Lead as 主控秘书（Neon High）
  participant Exec as 执行主力（Helium / Astra Med）
  participant Audit as 独立盲审（Astra High）
  participant Gate as 本机验真（receipt.py）

  Owner->>Lead: 下达实质任务
  Lead->>Exec: 原生派单（--worktree current）
  Exec-->>Lead: worker_done 回报产物与证据
  Lead->>Gate: 核对 task_ / ctx_ 与工作区归属
  Lead->>Audit: 另开干净只读会话对照原件找反例
  Audit-->>Lead: 严格区分「阻塞缺陷」与「偏好建议」
  alt 存在阻塞缺陷（第 1 或第 2 轮）
    Lead->>Exec: 针对阻塞项返工并复测（最多自动 2 轮）
    Lead->>Audit: 原派发链路复审
  else 第 2 轮后仍有阻塞项
    Lead->>Owner: 停止自动打回，不记通过，交由本人裁决
  else 零阻塞放行
    Lead->>Gate: 核验终审回执已收口
    Lead->>Owner: 大白话交付结果 + 文末一行极简回执
  end
```

---

## 仓库目录与组件一览

| 目录 / 文件 | 核心作用 | 运行依赖 |
|---|---|---|
| `INSTALL_FOR_AGENTS.md` | 专供 Orca 内 AI 阅读的标准化安装说明书（发链接即可执行） | 无 |
| `scripts/install.py` | 备份先行、支持 7 种换行格式逐字节无损卸载的安装器（`--detect` / `--dry-run` / `--install` / `--uninstall`） | Python >= 3.10（纯标准库） |
| `scripts/doctor.py` | 纯只读安装体检工具（语法、Orca CLI、规则归属与标记完整性，不写 `.pyc`） | Python >= 3.10（纯标准库） |
| `templates/` | 三端分工规则模板（`orca-multi-model.md`、`codex-agents-block.md`、`orca-bot-soul.md`、`IMPOSSIBLE.template.md`） | Markdown |
| `src/assist/` | 本机辅助脚本：只读的 `receipt.py`（SQLite 回执验真）、`stats.py`（支持 `--anonymize`）、`media.py`（FFmpeg 采样）、`orca_paths.py`，以及按需记录的 `feedback.py`（仅在传入 `--reviewed` 时往项目 `work/orca-acceptance/` 写入验收回执） | Python >= 3.10（可选 FFmpeg） |
| `adapters/mcp-gateway/` | 可选 3 工具回环懒加载网关桥，配合 [MCPJungle](https://github.com/mcpjungle/MCPJungle) 将数百个重型 MCP 工具压缩为按需检索 | Node.js >= 20（可选） |
| `adapters/mcp-apps-kit/` | 可选零外链 SEP-1865 MCP Apps 互动卡片服务端（适用于 Orca 中的 Codex / Claude 会话） | Node.js >= 20（可选） |
| `tests/` | 合成隔离测试（`test_suite.py`）、网关边界对抗测试（`test_gateway.mjs`）与零隐私扫雷器（`privacy_scan.py`） | Python / Node.js |

---

## 手动安装与无损卸载

环境要求：**Python >= 3.10**（仅用标准库，无需 `pip install`）。

```bash
git clone https://github.com/null287/orca-multi-model-kit.git ~/.orca-multi-model-kit
python3 ~/.orca-multi-model-kit/scripts/install.py --detect
python3 ~/.orca-multi-model-kit/scripts/install.py --dry-run
python3 ~/.orca-multi-model-kit/scripts/install.py --install
python3 ~/.orca-multi-model-kit/scripts/doctor.py
```

*（Windows PowerShell 请使用 `python` 和 `$HOME\.orca-multi-model-kit\...`。）*

### 一键无损卸载

自动清理托管规则文件并精确剥离 `AGENTS.md` 中的受控区块，保留你原有的正文、缩进与 `LF`/`CRLF` 换行字节：

```bash
python3 ~/.orca-multi-model-kit/scripts/install.py --uninstall
```

---

## 安全底线与开源许可

- **严格本地只读**：`receipt.py`、`stats.py`、`doctor.py` 与 `media.py` 不写入 Orca 数据库、不上传任何本地文件。
- **零捆绑第三方二进制**：可选 `MCPJungle` 与 npm 依赖均由用户从官方上游自行安装并核对校验值。
- **零个人信息**：内置自动扫雷器（`tests/privacy_scan.py`），拦截硬编码用户路径、真实 Orca 工单号、UUIDv4、密钥令牌与二进制文件。
- **开源许可**：采用 [MIT License](LICENSE) 发布；上游依赖许可与方法论致谢详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
