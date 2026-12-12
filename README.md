# A.sync

**A.sync v1.05 — Windows GitHub repository synchronization desktop tool**  
**A.sync v1.05 — Windows GitHub 仓库同步桌面工具**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

A.sync is a standalone, open-source Windows desktop application for managing local-folder and Git repository synchronization. Version 1.05 is the final release of the classic standalone desktop line, and has passed the project owner's functional acceptance. Source code is available here; a downloadable Windows binary is not yet attached to this repository.

A.sync 是独立开源的 Windows 同步桌面程序。v1.05 是经典独立桌面产品线的最终版本，项目所有者确认功能已完成验收。本仓库已提供源码；目前尚未在本仓库上传可下载的 Windows 安装包或 EXE。

## Features / 功能

- Manage multiple repositories / 管理多个仓库
- Pull, push and bidirectional sync / 拉取、推送和双向同步
- Six synchronization presets and custom conflict policies / 六种同步预设及自定义冲突策略
- Preview planned changes before execution / 执行前预览变更
- Scheduled preview or synchronization while the GUI is open / GUI 运行期间定时预览或同步
- Task logs, Chinese/English UI and dark/light themes / 任务日志、中英文界面、深浅主题
- Generate portable Windows double-click synchronization script bundles / 生成独立双击同步脚本包

**Safety / 安全：** Some presets intentionally overwrite same-path files. Preview first, back up important data, and test with a disposable repository. Deletions are not propagated by default. / 部分策略会覆盖同名文件；请先预览、备份，并在隔离测试仓库中验证。默认不传播删除。

## Run from source / 源码运行

Requirements / 环境：Windows, Python 3.12 with tkinter, Git available in PATH.

1. Download or clone this repository. / 下载或克隆本仓库。
2. Open the repository directory. / 进入仓库目录。
3. Double-click `A.sync.bat` to launch the desktop UI. / 双击 `A.sync.bat` 启动桌面界面。
4. Add a local Git repository and remote URL, choose a policy, **preview**, then execute. / 添加仓库、设置远端、选择策略，**先预览再执行**。

Use the system Git credential manager for authentication; **never place a token in a remote URL**. / 使用 Git 凭据管理器认证，不要把 Token 写入远端 URL。

## Tests / 测试

```powershell
py -3 -m unittest discover -p "test_*.py" -v
```

To build an EXE on Windows (requires applicable packaging dependencies):

```powershell
powershell -ExecutionPolicy Bypass -File .\build-windows.ps1
```

The source tree contains the build script, but this public repository does **not** yet contain a published binary. / 仓库包含打包脚本，但尚未发布二进制安装包。

## Screenshots / 功能截图

Three real screenshots are available for publication: repository management, six sync policy presets, and categorized execution logs. Screenshots must be sanitized to remove local paths, repository names and private file paths before publication. / 已收到仓库管理、六种同步策略和分类执行日志三张真实截图；发布前须遮盖本地路径、仓库名称及私有文件路径。

## Roadmap / 后续方向

**v1.05 concludes the classic desktop line.** The standalone Windows version is usable independently. A separate, broader A.sync roadmap is integrating file search, organization, batch management and additional synchronization capabilities into a unified Web-based workspace. **Those future modules are not part of this standalone release.**

**v1.05 是经典桌面版的最终版本。** 当前独立 Windows 版可单独使用。后续统一 Web 工作台计划整合文件检索、整理、批量管理及更多同步能力，**不属于本次独立版已交付范围**。

## Contributing / 参与贡献

See [CONTRIBUTING.md](CONTRIBUTING.md). Report issues via [Issues](https://github.com/Aerastart/A.sycn.open/issues). Do not post credentials or private repository content. / 贡献说明见 CONTRIBUTING.md；问题反馈请使用 Issues，勿公开凭据和私有仓库内容。

## License and attribution / 许可证与署名

Copyright © 2026 A.sync contributors. Licensed under the [Apache License, Version 2.0](LICENSE). Preserve required license and attribution notices. The license does not grant rights to impersonate the official project or use its trademarks as an endorsement.

Copyright © 2026 A.sync contributors。采用 [Apache-2.0](LICENSE) 开源许可。请保留依法要求的许可与署名声明；本许可不授予冒充官方项目或以商标暗示官方背书的权利。

**Official source / 官方源码：** https://github.com/Aerastart/A.sycn.open
