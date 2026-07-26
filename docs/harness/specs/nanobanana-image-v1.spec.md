# NanoBanana AI Image v1 Feature Spec

## Rules

1. `NANO-NAV-01`：实用工具卡进入卡片式二级页，NanoBanana 卡进入生图页。
2. `NANO-PROMPT-01`：提示词去除首尾空白后不能为空。
3. `NANO-HISTORY-01`：每次生成请求在网络调用前新增独立历史记录；从历史载入并编辑后也不得覆盖原记录。
4. `NANO-API-01`：提交固定携带 `mediaType=image`、`model=nanobanana-2`、`scene=text-to-image` 与 `options.aspectRatio=1:1`。
5. `NANO-POLL-01`：`queuing`、`pending`、`processing` 每 3 秒轮询；`success`、`failed` 停止。
6. `NANO-ERROR-01`：HTTP、协议、配置、超时与服务失败映射为可重试错误，不向 UI 泄漏异常。
7. `NANO-RESULT-01`：成功态至少包含一张 `outputImages` 图片并可预览。
8. `NANO-SAVE-01`：图片下载并写入 MediaStore；保存成功和失败均提供反馈。
9. `NANO-SECRET-01`：API Key 仅从未提交的本地属性或环境变量注入，不写入源码、资源或 Manifest。

## Boundary Cases

空白提示词、无 API Key、非 2xx、`code=-1`、未知状态、成功但无图片、轮询超时、图片下载失败、历史 JSON 损坏。
