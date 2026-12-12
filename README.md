# A.sync

### 给中国用户做的 GitHub 文件同步工具

**选仓库 → 选策略 → 点同步。就这么简单。**

不需要记 Git 命令，不用反复手动比较文件。A.sync 把 GitHub 仓库同步变成直观的中文界面操作：需要时点一下就同步，也可以为不同仓库设置自动定时同步。

**A.sync v1.05 · Windows 经典桌面版 · 已完成用户验收 · Apache-2.0 开源**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

> A.sync — GitHub file synchronization made simple for Chinese-speaking users. Choose a repository, select a policy, and click Sync. Scheduled synchronization is also supported while the desktop app is running.

## 为什么做 A.sync？

对很多用户来说，真正的需求不是学习 Git 命令，而是**把本地文件和 GitHub 仓库同步好**。

A.sync 优先考虑中文用户的使用习惯：策略用直观的中文名称表示，常用操作集中在一个工作台，支持多个仓库、手动一键同步、定时自动同步，以及生成可以双击运行的独立同步脚本。

它不是完整的 Git 开发客户端，而是**专注文件同步的轻量桌面工具**。

## 三步完成同步

1. **选择仓库**：配置本地目录、GitHub 远端及分支；已有仓库可以直接选择。
2. **选择策略**：按需求选择云端覆盖本地、本地覆盖云端、安全双向同步等预设。
3. **点击同步**：需要时可先预览差异，确认后执行；也可启用该仓库的定时任务。

> 首次使用、切换覆盖策略或同步重要数据时，建议先点击「预览」。部分策略会覆盖同名文件；默认不传播删除。

## 核心功能

| 功能 | 说明 |
| --- | --- |
| **中文优先** | 中文 / English 切换，深色 / 浅色主题 |
| **多仓库管理** | 在同一工作台保存、切换和管理多个 GitHub 仓库 |
| **六种一键策略** | 云端覆盖本地、本地覆盖云端、仅拉取云端独有、仅推送本地独有、安全双向同步、双向保留独有 |
| **自定义同步规则** | 选择 Pull / Push / Both、同名文件覆盖优先级、双方独有文件处理方式 |
| **手动一键同步** | 选好策略后直接执行，也支持预览差异 |
| **定时自动同步** | 每个仓库可单独设置定时执行或定时预览；**仅在桌面程序运行期间生效** |
| **全局操作** | 可预览或同步已保存的多个仓库，各自采用已保存策略 |
| **分类日志** | 已拉取、已上传、未同步、全部，便于查看执行结果 |
| **生成双击脚本** | 导出独立脚本包，双击即可按指定策略同步；需要 Windows Python 和 Git |

## 功能截图

已提供三张真实界面截图：仓库连接、策略与脚本、任务输出。截图涉及本地路径及仓库信息，**脱敏后再上传公开仓库**，不使用虚构界面代替真实产品。

## 下载与使用

**目前公开的是完整独立版源码，尚未在本仓库提供 EXE 下载包。**

运行环境：**Windows、Python 3.12（包含 tkinter）、Git（已加入 PATH）**。

1. 下载或克隆本仓库。
2. 进入源码目录，双击 **`A.sync.bat`**。
3. 配置本地目录、GitHub 远端与分支，保存仓库。
4. 选择策略，建议先预览，再执行同步。

GitHub 认证由本机 Git 凭据管理器处理，**不要把 Token 或密码写进远端 URL**。

### 生成独立双击脚本

打开「策略与脚本」→ 选择策略 → 点击「生成双击脚本」→ 选择空目录保存。生成的脚本包可以脱离原工程目录使用，但运行机器仍需要 Python 和 Git。双击脚本会**真实执行同步**，不是预览。

## 版本定位与后续发展

**v1.05 是已验收的经典桌面版本，不是未完成的演示品。** 经典版会保留，未来也可能继续优化；后续更大规模的产品路线将整合文件检索、文件整理、批量管理及更多同步能力，采用新的统一 Web 工作台形态。**这些新功能不属于当前 v1.05。**

## 开发与测试

```powershell
py -3 -m unittest discover -p "test_*.py" -v
```

Windows 构建脚本：

```powershell
powershell -ExecutionPolicy Bypass -File .\build-windows.ps1
```

## English

**A.sync v1.05** is an open-source Windows desktop tool focused on easy GitHub file synchronization, designed primarily for Chinese-speaking users. Manage multiple repositories, select one of six synchronization policies, preview changes, run manual or scheduled synchronization, and generate standalone double-click script bundles. Scheduled jobs run only while the GUI remains open. The classic desktop release has passed owner acceptance; future Web-based file management features are separate from this release. Source code is available; no prebuilt EXE has been published in this repository yet.

## 参与贡献与许可证

欢迎通过 [Issues](https://github.com/Aerastart/A.sycn.open/issues) 反馈问题，贡献说明见 [CONTRIBUTING.md](CONTRIBUTING.md)，安全报告见 [SECURITY.md](SECURITY.md)。请勿公开令牌、私有仓库内容或敏感日志。

Copyright © 2026 A.sync contributors. Licensed under [Apache-2.0](LICENSE). 保留许可证要求的版权及署名声明；开源许可不意味着可以冒充官方品牌。

**官方开源仓库：** https://github.com/Aerastart/A.sycn.open
