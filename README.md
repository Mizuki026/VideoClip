# 课迹

把中文课程视频整理成带时间戳的笔记。想听老师的原话？点击总结里的引用，视频就会跳到对应片段。

## 怎么用

1. 注册并登录，上传一段 **不超过 20 分钟** 的课程视频。上传中断后，刷新页面并重新选择原文件即可续传。
2. 点击「开始分析」。处理完成后，在视频详情页查看分段转写、章节和知识要点。
3. 点击引用回看原视频。复习完想腾出空间，可以选择「删除原视频，保留笔记」。转写、总结和时间戳都会保留，但无法再回放。

课迹只分析声音，读不到画面里的板书、代码和图表。自动总结可能有遗漏，重要内容建议回听原话。

## 本地启动

以下步骤适用于 Windows PowerShell。脚本默认项目放在 `E:\VideoClip`。请先启动 Docker，确保 Docker Compose、Node.js 24+ 和 npm 11+ 可用。

**首次配置**（已有 `data/mvp-stage-2/.env` 可跳过）

分析时会把音频和转写文本发给 SiliconFlow。请只上传有权交给第三方处理的视频。

将[配置模板](probes/stage0/config.example.env)复制到 `data/mvp-stage-0/.env`，填写 API 密钥、模型和上下文长度。确认账户中的语音识别和总结模型都免费后，将三个单价填为 `0`，并设置 `SILICONFLOW_FREE_USE_CONFIRMED=I_CONFIRMED_BOTH_MODELS_ARE_FREE_IN_MY_ACCOUNT`。在项目根目录运行一次：

```powershell
.\scripts\stage2\prepare-stage2.ps1
```

**启动服务**

在项目根目录运行：

```powershell
.\scripts\stage2\run-stage2.ps1
```

另开一个 PowerShell 窗口，从项目根目录启动网页：

```powershell
Set-Location frontend
npm ci
npm run dev
```

打开 [http://127.0.0.1:5174](http://127.0.0.1:5174) 即可使用。

**停止服务**

等分析结束后，在网页服务窗口按 `Ctrl+C`，再回到项目根目录运行：

```powershell
.\scripts\stage2\stop-stage2.ps1
```

更多操作见[本地演示指南](.scratch/final-stage-7/demo-guide.md)。
