````markdown
# 叉烧 Char Siu — 快速运行指南

本文件说明如何在本地启动后端、移动端（Expo）和浏览器端（Vite）。项目主要文件：
- 后端入口与配置：[charsiu-demo/backend/app/main.py](charsiu-demo/backend/app/main.py#L1-L200)、[charsiu-demo/backend/app/config.py](charsiu-demo/backend/app/config.py#L1-L200)
- 后端依赖：[charsiu-demo/backend/requirements.txt](charsiu-demo/backend/requirements.txt#L1-L200)
- 移动端（Expo）：[charsiu-demo/frontend/package.json](charsiu-demo/frontend/package.json#L1-L200)
- 浏览器端（Vite）：[charsiu-demo/web/package.json](charsiu-demo/web/package.json#L1-L200)

---

## ⚡ 快速启动（推荐）

**先决条件**：已安装 Python 3.10+、Node.js 18+、npm 和 FFmpeg

### 方法 1：使用启动脚本（最简单）

在项目根目录（`charsiu-demo` 文件夹）打开 PowerShell，运行：

```powershell
.\start_all.ps1
```

脚本会自动：
- 清理占用的 8000 和 5173 端口
- 启动后端服务（http://localhost:8000）
- 启动前端应用（http://localhost:5173）

### 方法 2：手动启动（两个终端）

**终端 1 - 启动后端**：
```powershell
cd charsiu-demo\backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**终端 2 - 启动前端**：
```powershell
cd charsiu-demo\web
npm run dev
```

启动后，在浏览器打开 http://localhost:5173

---

## 一、先决条件
- Python 3.10+（推荐）
- Node.js 18+ 与 npm
- FFmpeg（音频处理必需，需添加到系统 PATH）
- 可选：Redis（若需会话持久化或多进程）

Windows PowerShell 下示例命令都已给出。

## 二、后端（FastAPI）

1) 进入后端目录并创建虚拟环境、安装依赖：
```powershell
cd charsiu-demo\\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 安装 pyttsx3 作为本地 TTS 降级方案（可选但推荐）
pip install pyttsx3
```

2) 配置（可选）：在 `charsiu-demo/backend` 下创建 `.env`，示例：
```
# .env 示例
REDIS_URL=redis://localhost:6379/0
MODELSCOPE_API_KEY=
MODELSCOPE_BASE_URL=https://api-inference.modelscope.cn/v1
MODELSCOPE_MODEL=Qwen/Qwen3-8B
TAIWANESE_ASR_API_URL=ws://localhost:5000/ws/v1/transcript
WHISPER_MODEL=small
AUDIO_STORAGE_DIR=./audio_cache
```
（默认值参见 [charsiu-demo/backend/app/config.py](charsiu-demo/backend/app/config.py#L1-L200)）

3) 启动开发服务器（带热重载）：
```powershell
# 直接启动（推荐，避免编码问题）
cd charsiu-demo\backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

4) 验证：访问 `http://localhost:8000` 或使用健康路由（见 `app.api.health`）。

注意：
- 项目会调用本地 Whisper、edge-tts、ModelScope API 与台语 ASR 服务。若不使用某些功能，可先忽略对应配置或确保外部服务可用并填入 API Key。
- Windows 用户需要确保 FFmpeg 已正确安装并配置到环境变量中，Whisper 依赖 FFmpeg 进行音频处理。
- 如果遇到 `[WinError 2] 系统找不到指定的文件` 错误，请检查 FFmpeg 路径是否正确配置。

## 三、移动端（Expo React Native）

1) 安装依赖并启动 Expo：
```powershell
cd charsiu-demo\\frontend
npm install
npm run start
# 或者 npx expo start
```

2) 在真机或模拟器上通过 Expo Go 打开，或按控制台提示运行 Android/iOS/web。

提示：若未安装 `expo-cli`，可使用 `npx expo` 无需全局安装。

## 四、浏览器端（Vite React）

1) 安装并启动开发服务器：
```powershell
cd charsiu-demo\\web
npm install
npm run dev
```

2) 访问 dev 地址（通常 `http://localhost:5173`）。

## 五、可选：启动 Redis（Windows）
- 推荐使用 WSL 或第三方 Redis Windows 发行版。若使用 WSL：
```powershell
#wsl sudo apt update && sudo apt install redis-server
#wsl sudo service redis-server start
```

## 六、运行测试（后端）
在后端虚拟环境中：
```powershell
cd charsiu-demo\\backend
pip install pytest
pytest -q
```

## 八、重要提示

### 路径编码问题已解决
该项目已将中文文件夹名 `鍙夌儳demo` 改为英文 `charsiu-demo`，避免 Windows 路径编码问题。

**为何这样做**：
- Windows PowerShell 在处理中文路径时容易出现编码错误
- 英文路径确保跨平台兼容性
- 使用 `python -m uvicorn` 而不是直接调用 `uvicorn.exe` 更稳定

### 端口占用解决
如果端口已被占用，可以修改 `start_all.ps1` 中的端口号，或手动指定：
```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 9000 --reload
```

---

## 七、常见问题与备注
- 若出现 `redis` 连接错误：检查 `REDIS_URL` 与本地 Redis 是否启动。
- 若要启用更高质量的语音识别/合成，需准备对应模型或 API Key（见 `config.py`）。
- Windows 上若遇音频相关依赖安装问题，建议使用 WSL2 环境运行后端需要的 Python 音频工具。
- **WebSocket 连接失败**：检查 `web/src/constants/config.ts` 中的 `WS_URL` 端口是否与后端一致（默认 8000）。
- **音频播放无声音**：Edge TTS 需要联网，网络不稳定时会自动降级到本地 TTS (pyttsx3)。

---

## 八、重要提示

### 路径编码问题已解决
该项目已将中文文件夹名 `鍙夌儳demo` 改为英文 `charsiu-demo`，避免 Windows 路径编码问题。

**为何这样做**：
- Windows PowerShell 在处理中文路径时容易出现编码错误
- 英文路径确保跨平台兼容性
- 使用 `python -m uvicorn` 而不是直接调用 `uvicorn.exe` 更稳定

### 端口占用解决
如果端口已被占用，可以修改 `start_all.ps1` 中的端口号，或手动指定：
```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 9000 --reload
```

````
