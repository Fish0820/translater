# 本地划词翻译软件 — 设计文档

## 概述

Windows 桌面翻译工具，用户在任何应用中选中文本，按快捷键即可在选中位置附近弹出翻译结果。翻译引擎优先使用本地部署的腾讯混元 Hy-MT1.5-1.8B GGUF 模型，同时支持切换至混元云 API 或其他后端。

## 技术栈

| 组件 | 选型 | 说明 |
|------|------|------|
| 语言 | Python 3.10+ | Windows 生态成熟 |
| UI 框架 | PySide6 | Qt for Python，系统托盘/弹窗/设置面板 |
| 本地推理 | llama-cpp-python | 加载 GGUF 模型推理 |
| 全局热键 | keyboard 库 | 注册/注销热键，冲突检测 |
| 剪贴板 | pyperclip | 读取选中文本 |
| 配置 | YAML | 可读性好，存于 `%APPDATA%/translater/` |
| 云 API | tencentcloud-sdk-python | 混元 API 后备 |

## 视觉风格

- 毛玻璃 Mica 效果（半透明 + backdrop blur）
- 深色底 + 胶囊圆角标签
- 弹窗紧凑无边框，设置窗口为标准对话框

## 架构

```
UI 层 (PySide6)
├── PopupWindow      翻译弹窗（毛玻璃，自动定位，自动消失）
├── SettingsWindow   设置界面
└── TrayIcon        系统托盘 + 右键菜单

业务层
├── CaptureManager   全局热键注册、剪贴板读取、鼠标位置获取
├── ConfigManager    配置读写、默认值、热键冲突检测
└── TranslatorRouter 引擎路由（根据配置选择后端）

引擎层（可插拔抽象接口）
├── BaseTranslator   抽象基类
├── HunyuanMTLocal   本地 GGUF 模型（llama-cpp-python）
├── HunyuanAPI       混元云 API
└── (扩展点)         Ollama / OpenAI 兼容接口
```

### 文件结构

```
translater/
├── src/
│   ├── app.py              # 入口：QApplication + 系统托盘 + 开机自启注册表
│   ├── capture.py           # CaptureManager：热键 + 剪贴板 + 光标位置
│   ├── translator.py        # BaseTranslator + HunyuanMTLocal + HunyuanAPI
│   ├── ui/
│   │   ├── popup.py         # 翻译弹窗（毛玻璃，边界检测）
│   │   ├── settings.py      # 设置窗口
│   │   └── tray.py          # 系统托盘图标与菜单
│   └── config.py            # ConfigManager：YAML 读写 + 热键冲突检测
├── models/                  # GGUF 模型文件存放（.gitignore）
├── requirements.txt
├── run.bat                  # 一键启动
└── .gitignore
```

## 翻译流程

```
用户选中文本 → 按下全局热键
  → 保存当前鼠标位置（GetCursorPos）
  → 模拟 Ctrl+C
  → 等待 50ms
  → 读取剪贴板
  → 文本为空？→ 弹窗提示"未检测到文本"
  → 文本有效：
      → 语言检测（基于 Unicode range 启发式判断中/英/日等）
      → 确定目标语言（配置优先；若源语言==目标语言则取反向）
      → 调用 TranslatorRouter.translate(text, src, tgt)
      → 在记录的鼠标位置弹出 PopupWindow
      → 15 秒无操作或点击外部或 Esc → 关闭
```

## 弹窗定位逻辑

1. 获取鼠标位置 `(mx, my)`
2. 默认弹窗左上角 = `(mx, my + 20)`
3. 检测右边界：`mx + popup_width > screen_width` → 向右偏移
4. 检测下边界：`my + 20 + popup_height > screen_height` → 弹窗翻到鼠标上方 `(mx, my - popup_height - 20)`
5. 同时触发时优先保证左右不越界，然后处理上下

## 模型加载策略

- 程序启动时在后台线程异步加载 GGUF 模型
- 加载期间触发翻译 → 弹窗显示"模型加载中..."（含进度提示）
- 加载失败 → 弹窗提示错误，引导切换至 API 模式
- 加载成功后缓存 translator 实例，后续翻译直接使用
- 切换引擎时卸载旧模型释放内存，加载新模型

## 配置项

```yaml
# %APPDATA%/translater/config.yaml
hotkey: "ctrl+shift+q"
target_lang: "zh"             # 目标语言
engine: "local"               # local | api | ollama
auto_start: true
popup_timeout: 15             # 弹窗自动消失秒数

# API 密钥（仅 engine=api 时需要，也支持环境变量 TENCENT_SECRET_ID/KEY）
tencent_secret_id: ""
tencent_secret_key: ""

# 本地模型配置
model_path: ""                # GGUF 文件路径，空则使用默认 models/ 目录
```

## 错误处理

| 场景 | 行为 |
|------|------|
| 剪贴板为空/非文本 | 弹窗提示「未检测到文本内容」 |
| 模型文件缺失 | 弹窗引导下载，提供 HuggingFace 链接 |
| 模型加载失败 | 显示错误详情，建议切换引擎 |
| 翻译超时 (>15s) | 弹窗提示「翻译超时」 |
| API 调用失败 | 显示具体错误信息，不崩溃 |
| 快捷键冲突 | 设置界面标红提示，拒绝保存 |
| 快捷键注册失败 | 托盘通知，提示修改快捷键 |

## 开机自启

通过 Windows 注册表实现：
- 路径：`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`
- 键名：`Translater`
- 值：`pythonw.exe src/app.py` 的完整路径
- 关闭自启时删除该注册表项

## 后续扩展点

- Ollama 后端（通过 HTTP API 调用任意 Ollama 模型）
- OpenAI 兼容后端（兼容 OpenAI API 格式的翻译服务）
- 剪贴板监听模式（可选开启）
- 翻译历史记录
- 朗读功能（TTS）
