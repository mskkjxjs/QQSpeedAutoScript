# QQSpeedAutoScript

《QQ 飞车手游》自动化脚本，由 [MAAQQSpeed](https://github.com/mskkjxjs/MAAQQSpeed) 完整迁移并重构至 **ALAS 下一代框架**（基于 [AzurLaneAutoScript](https://github.com/LmeSzinc/AzurLaneAutoScript) / [StarRailCopilot](https://github.com/LmeSzinc/StarRailCopilot) 的 Python 3.10 现代化核心：原生状态循环、页面图 BFS 寻路、`pponnxcr` ONNX OCR、任务调度器、Dashboard 进度看板与 PyWebIO WebUI），不再依赖 MaaFramework / MFAAvalonia。

## 环境要求

- Windows x64（其他平台未测试）
- Python **3.10**（推荐通过 [uv](https://github.com/astral-sh/uv) 一键创建 `.venv`）
- Android 模拟器（已在 **MuMu Player 12** 实机验证，支持 `nemu_ipc` 4ms 极速截图与 `MaaTouch` 触控）
- 模拟器分辨率设为 **1280×720**（DPI 240）并开启 ADB 调试

## 快速开始

### 1. 克隆并安装依赖

```powershell
git clone https://github.com/mskkjxjs/QQSpeedAutoScript.git
cd QQSpeedAutoScript

# 推荐使用 uv 创建 Python 3.10 虚拟环境并安装依赖
uv venv --python 3.10 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
```

> 如果使用普通 Python 3.10：
> ```powershell
> py -3.10 -m venv .venv
> .\.venv\Scripts\pip.exe install -r requirements.txt
> ```

### 2. 启动 ALAS WebUI

双击 [`start_webui.bat`](start_webui.bat)（首次运行会自动从 `config/deploy.template-cn.yaml` 生成 `config/deploy.yaml`），或命令行运行：

```powershell
.\.venv\Scripts\python.exe gui.py --host 127.0.0.1 --port 22267
```

浏览器打开 `http://127.0.0.1:22267`：
1. 在左侧栏点击 **新增** 创建一个配置实例（例如 `qqspeed`）。
2. 进入 **全局设置 → 模拟器设置**，填写模拟器串号（如 `127.0.0.1:16384`，或保持 `auto` 自动检测）。
3. 勾选需要的日常任务，返回 **总览** 点击 **启动** 即可自动按优先级执行。

### 3. 命令行直接运行（可选）

```powershell
.\.venv\Scripts\python.exe qqspeed.py
```

## 功能模块

任务调度优先级（每日 `05:00` 自动刷新）：`Restart > Race > EsportsLive > Activity > OrangeAssistant`，任务队列清空后默认关闭游戏（可在 **全局设置 → 运行优化** 中切换）。

| 任务 | 游戏实机路径 | 说明与鲁棒性优化 |
| :--- | :--- | :--- |
| **登录与重启 (`Restart`)** | 启动 → `进入游戏` → `7天签到得好礼` / 登录弹窗 → 大厅 | 取消固定盲等，纯状态循环；大厅双锚点色彩校验防止变暗弹窗穿透误判；自动领取 7 天签到（不误点补签）并清理多层弹窗 |
| **个人竞速 (`Race`)** | `对战` → `对战房间` → `创建房间` → `模式选择`（`锁定房间` + `个人竞速`）→ `选择赛道` → 跑图 & 结算`返回` | 锁定房间双态感知开关；赛道支持 **默认短图（全部 → 老街管道 1★）** 或 **全部随机**；单局缓存 HUD 按钮坐标、实时响应 `N2O` 氮气、通过小地图进度 `%` 主动检测卡墙 10 秒即触发复位（连续卡墙辅助左转脱困）；单局超时经设置齿轮安全退局不卡死 |
| **赛事直播 (`EsportsLive`)** | 左侧栏 `赛事` → `直播` | 单一状态循环支持自定义观赛分钟数、Dashboard 进度统计、定时清理弹窗及异常跳出自动重进 |
| **活动中心 (`Activity`)** | 大厅 `活动` → `福利` / `日常`（`活跃有好礼`） / `赛事` | 分类与游戏左栏一一对应；支持在 WebUI 自定义「福利」与「赛事」子活动关键词，内置子标签自动滚动与置灰「领取」防空点保护 |
| **橘子小助手 (`OrangeAssistant`)** | 底栏 `任务` → `橘子小助手` → `一键领取` | 自动切换「橘子小助手」一键领取（覆盖荣耀勋章、极速计划、邮件等），自动处理二次确认与多层「领取成功」弹窗；可选额外检查大厅邮箱 |
| **辅助守护 (`Daemon`) / 性能测试 (`Benchmark`)** | — | 手动游玩时的弹窗/赛道辅助，以及 ALAS 原生截图与触控测速 |

## 开发与素材维护

- **修改任务/选项**：编辑 `module/config/argument/{task,argument,default,override}.yaml` 后运行：
  ```powershell
  .\.venv\Scripts\python.exe -m module.config.config_updater
  ```
- **更新按钮素材**：替换 `assets/cn/<module>/*.png`（1280×720 黑底遮罩图）后运行：
  ```powershell
  .\.venv\Scripts\python.exe -m dev_tools.button_extract
  ```

## 致谢

- [AzurLaneAutoScript](https://github.com/LmeSzinc/AzurLaneAutoScript) & [StarRailCopilot](https://github.com/LmeSzinc/StarRailCopilot)
- [MAAQQSpeed](https://github.com/mskkjxjs/MAAQQSpeed)

## 免责声明

仅供学习与交流使用，请遵守相关游戏用户协议。
