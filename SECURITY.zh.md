# 安全政策

[English](SECURITY.md) | 中文

## 报告漏洞

请通过 [GitHub 安全公告](https://github.com/jerrylitech/RTLCodingAgent/security/advisories/new)私密报告。
未修复的漏洞不要开公开 issue。我们争取 7 天内确认。

## 范围说明

- 沙盒按设计会执行不可信的生成代码。务必用提供的 compose 资源限制在容器里跑，
  绝不在存有秘密的主机上跑。
- 受支持版本：`main` 分支（plan-only 仓库，暂无发布 tag）。
