# Social Content Parser — Design Philosophy

## 1. 设计初衷与架构分层

`social-content-parser` 解决的核心问题是：将 20+ 社媒与短视频公开分享链接稳定解析并归档为结构化本地内容包（`raw.json`、`normalized.json`、`report.md`、`media/` 与按需转写稿）。

- **编排与契约层（`SKILL.md`、`references/platform-runtime.md`）**：定义多级回退顺序、输出目录契约、按需视频下载/付费转写开关与各平台运行依赖。
- **解析与归档核心（`scripts/parse_social.mjs`、`scripts/resolve_extra.mjs`）**：Node.js 零第三方包实现，优先平台专用解析，失败时逐级回退至聚合接口、页面直解与 `yt-dlp`，按需调用兄弟 `video-to-text` 完成 ASR。
- **运行时准备层（`scripts/ensure_runtime.mjs`）**：负责各平台独立 `yt-dlp` 二进制探活与下载安装。

## 2. 核心理念与判断基准

- **先轻后重与显式授权**：默认只归档元数据与图片，不下载视频（除非 `--download-video`），不触发付费 ASR（除非 `--transcribe`），且已提交的 ASR 任务不跨模式重复扣费。
- **原始数据可追溯**：始终原样保存 `raw.json`，不编造平台未提供的互动指标。
- **跨平台二进制与解释器隔离**：保留仓库已跟踪的 macOS 预置 `scripts/vendor/yt-dlp` 离线可用，Windows（`yt-dlp.exe`）与 Linux（`yt-dlp_linux*`）使用独立文件名，互不覆盖且不污染工作树；调用 Python 转写脚本时自动探测有效 Python 3 解释器并过滤 Windows Store 占位符。

## 3. 不可放宽的边界

- **职责边界**：负责公开链接解析、归一化与本地归档；视频内容深度讲解与关键帧综合总结归 `prizm-video-analyzer`。
- **仓库与测试安全边界**：严禁删除或覆写已跟踪的 macOS `scripts/vendor/yt-dlp`；单测必须在隔离临时目录与禁网/本地桩环境下运行，严禁向仓库目录写入运行时二进制。
- **反过拟合原则**：不针对单条失效链接或单机安装路径硬编码补丁，兼容扩展通过平台规则与可配置回退完成。

## 4. 迭代准入与维护流程

- **准入标准**：仅纳入稳定可复用的平台解析/回退改进、跨平台运行时适配与离线可重复的自动化测试；修改脚本后必须通过 `tests/` 全部 `node --test` 用例。
- **同步修订时机**：改前/改后通读本文件核对边界；仅当定位、回退架构或安全红线变化时修订 `design.md`。
