# Contributing / 贡献指南

Thanks for helping improve A.sync. / 欢迎参与 A.sync 开源项目。

1. Check existing Issues before opening a new one. / 提交前先检查现有 Issues。
2. Describe the Windows and Python versions, reproducible steps, expected and actual results. / 说明 Windows/Python 版本、复现步骤和预期/实际结果。
3. Keep changes focused on the standalone synchronization application. Do not introduce unrelated Web/file-management modules into this repository. / 修改范围限于独立同步程序，不混入尚未发布的 Web 或文件治理模块。
4. Run `py -3 -m unittest discover -p "test_*.py" -v` before proposing changes, and report the actual outcome. / 提交前运行测试并如实报告结果。
5. Never include access tokens, credentials, local user data, private repository content, or production settings. / 禁止提交密钥、真实数据、私有仓库内容和生产配置。

By contributing, you agree that your contributions are licensed under Apache-2.0. / 提交贡献即同意按 Apache-2.0 许可分发所提交的贡献。

For security issues, see [SECURITY.md](SECURITY.md). / 安全问题请参见 SECURITY.md。
