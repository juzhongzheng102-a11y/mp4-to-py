<div align="center">

# 🎬 MP4 to Py

**把任意长短视频一键转换为单个独立、零依赖、超低内存的 24-bit 真彩纯字母终端动画（`*_hd_ascii.py`）**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#%EF%B8%8F-准备工作)
[![Zero Dependency Player](https://img.shields.io/badge/成品播放-零第三方依赖-2EA043?style=flat-square)](#-核心优势)
[![Streaming Low RAM](https://img.shields.io/badge/架构-流式编解码%20%C2%B7%20长视频不爆内存-0969DA?style=flat-square)](#-为什么能兼顾长视频低内存与小体积)
[![24-bit TrueColor](https://img.shields.io/badge/渲染-纯字母%20%C2%B7%2024--bit%20真彩-8957E5?style=flat-square)](#-核心优势)

[核心优势](#-核心优势) · [效果展示](#-效果展示) · [快速开始](#-快速开始) · [参数怎么调](#%EF%B8%8F-参数怎么调) · [完整参数表](#-完整参数表) · [常见问题](#-常见问题)

</div>

---

> [!TIP]
> - **转码端**需要安装 `opencv-python` 与 `numpy`；生成的成品 **`*_hd_ascii.py` 仅使用 Python 标准库**，发给任何人即可直接播放。
> - **长视频不爆内存**：采用两遍流式编码与流式按帧解压，1080p 长视频转码不囤积全片原画帧，播放端常驻内存仅数 MB。

## ✨ 核心优势

| 特性 | 说明 |
| :--- | :--- |
| 🧠 **流式架构，长视频稳** | 转码端抽样建码本后单帧流式读入与压缩，不再把整部视频原画全塞进内存；12 分半 1080p 视频（2 万+ 帧，全量解压约 116 GB）实测仅约 **259 MB** 内存即可稳稳转完 |
| 🪶 **单帧流式播放，极省内存** | 播放端采用 `FrameStream` + 双路 **512 KB** LZMA2 词典按帧推进解码，内存中只留当前画面 1 帧缓冲（《新宝岛》实测常驻 **2.39 MB**、峰值 **3.67 MB**） |
| 🗜️ **双通道稀疏压缩，体积更小** | 将「1-bit 变化位置位图（`MASK_B85`）」与「仅变化格子的索引（`VALS_B85`）」分离压缩，搭配 RDQ 边缘去抖，体积较早期 4 平面版缩减 **90%+** |
| 🔍 **轮廓锐化 + 纯字母真彩** | 仅用 52 级纯英文字母（可选纯大写/纯小写）+ 纯黑底 + 24-bit TrueColor；内置缩放后网格边缘锐化（`--post-sharpen`）与高梯度边缘保护（`--rd-edge`）防拖影 |
| 📦 **单文件零依赖 + 无痕质检** | 成品只用标准库，支持自适应窗口缩放 / 倍速 / 单次播放；转码后自动内存编译并实测解码渲染（输出 `[QA PASS]`，不生成冗余 `__pycache__`） |

---

## 📊 为什么能兼顾「长视频低内存」与「小体积」

1. **转码不囤原画帧**：第 1 遍只抽样 ≤36 帧判定背景与裁剪框并生成轻量缩略图建码本；第 2 遍逐帧 `grab/retrieve`、缩放锐化、量化后直接喂入 `LZMACompressor`，处理完即丢弃原帧。
2. **只存变化的格子**：相邻帧不变的背景与平坦区域只在位图流中记 1 bit `0`，仅变化像素写入索引流，避免整帧反复存储冗余信息。
3. **实测效果（默认档位：`68` 行 · `96` 色 · `20 FPS`）**：

| 示例视频 | 网格与帧数 | 早期 4 平面版 | **当前流式双通道版** | 播放解码+渲染(120f) |
| :--- | :---: | ---: | ---: | :---: |
| 《新宝岛》｜猛龙舞团 | `136×68` · 493 帧 | 21.21 MB | **1657.4 KB**（1.62 MB） | `0.334s` · `1.14ms/帧` |
| 四小奶鹅 | `102×68` · 200 帧 | 2.35 MB | **210.4 KB** | `0.112s` · `0.58ms/帧` |
| 奶娃太极拳：左右野马分鬃 | `220×63` · 202 帧 | 939.4 KB | **121.3 KB** | `0.150s` · `0.96ms/帧` |
| 奶蛙 战斗！ | `136×68` · 202 帧 | 1.17 MB | **100.4 KB** | `0.126s` · `0.84ms/帧` |

---

## 🎬 效果展示

> 以下示例均可在下方直接播放对比，也可前往 [`examples/`](examples/) 获取原视频与对应 `*_hd_ascii.py` 成品脚本。

### 1. 《新宝岛》｜猛龙舞团
<table>
<tr>
  <th width="50%">原视频（<a href="examples/%E3%80%8A%E6%96%B0%E5%AE%9D%E5%B2%9B%E3%80%8B%EF%BD%9C%E7%8C%9B%E9%BE%99%E8%88%9E%E5%9B%A2.mp4">下载原文件</a>）</th>
  <th width="50%">Python 终端真彩版（<a href="examples/%E3%80%8A%E6%96%B0%E5%AE%9D%E5%B2%9B%E3%80%8B%EF%BD%9C%E7%8C%9B%E9%BE%99%E8%88%9E%E5%9B%A2_hd_ascii.py">查看 .py 脚本</a>）</th>
</tr>
<tr>
<td>

https://github.com/user-attachments/assets/3f4e50e8-2f4c-42be-97b0-efa11e4afb58

</td>
<td>

https://github.com/user-attachments/assets/c7b8677c-b16f-4b88-bed5-96976c741cfb

</td>
</tr>
</table>

### 2. 四小奶鹅
<table>
<tr>
  <th width="50%">原视频（<a href="examples/%E5%9B%9B%E5%B0%8F%E5%A5%B6%E9%B9%85.mp4">下载原文件</a>）</th>
  <th width="50%">Python 终端真彩版（<a href="examples/%E5%9B%9B%E5%B0%8F%E5%A5%B6%E9%B9%85_hd_ascii.py">查看 .py 脚本</a>）</th>
</tr>
<tr>
<td>

https://github.com/user-attachments/assets/3e73a9db-4a74-4ea9-a0e2-1b9c8aa780e9

</td>
<td>

https://github.com/user-attachments/assets/94f43131-3388-4c14-8932-dee23857104a

</td>
</tr>
</table>

### 3. 奶娃太极拳：左右野马分鬃
<table>
<tr>
  <th width="50%">原视频（<a href="examples/%E5%A5%B6%E5%A8%83%E5%A4%AA%E6%9E%81%E6%8B%B3%EF%BC%9A%E5%B7%A6%E5%8F%B3%E9%87%8E%E9%A9%AC%E5%88%86%E9%AC%83.mp4">下载原文件</a>）</th>
  <th width="50%">Python 终端真彩版（<a href="examples/%E5%A5%B6%E5%A8%83%E5%A4%AA%E6%9E%81%E6%8B%B3%EF%BC%9A%E5%B7%A6%E5%8F%B3%E9%87%8E%E9%A9%AC%E5%88%86%E9%AC%83_hd_ascii.py">查看 .py 脚本</a>）</th>
</tr>
<tr>
<td>

https://github.com/user-attachments/assets/46a6a4c3-9775-4b3c-bcb2-2bc740fdff08

</td>
<td>

https://github.com/user-attachments/assets/0e58b672-42b0-4559-b1f3-ac444dc97bff

</td>
</tr>
</table>

### 4. 奶蛙 战斗！
<table>
<tr>
  <th width="50%">原视频（<a href="examples/%E5%A5%B6%E8%9B%99%20%E6%88%98%E6%96%97%EF%BC%81.mp4">下载原文件</a>）</th>
  <th width="50%">Python 终端真彩版（<a href="examples/%E5%A5%B6%E8%9B%99%20%E6%88%98%E6%96%97%EF%BC%81_hd_ascii.py">查看 .py 脚本</a>）</th>
</tr>
<tr>
<td>

https://github.com/user-attachments/assets/e1e878fe-a26d-4b2e-b324-0935669c3dc8

</td>
<td>

https://github.com/user-attachments/assets/d3b3d7e7-498e-45b9-9a36-bd0af0570cd5

</td>
</tr>
</table>

---

## 🛠️ 准备工作

> 仅制作转码的电脑需要安装一次；Windows 推荐使用 **Windows Terminal** 或新版 **PowerShell**。

- **方式 A（推荐 · 双击安装）**：直接双击目录内的 `一键安装依赖.bat`，自动检测 Python、安装 `opencv-python` 与 `numpy` 并完成导入验证。
- **方式 B（终端一行命令安装并验证）**：

```powershell
# PowerShell
python --version; python -m pip install -U opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple; python -c "import cv2, numpy; print('OK:', cv2.__version__, numpy.__version__)"
```

```bash
# CMD / macOS / Linux
python --version && python -m pip install -U opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple && python -c "import cv2, numpy; print('OK:', cv2.__version__, numpy.__version__)"
```

<details>
<summary>Windows 出现黄色提示 <code>Defaulting to user installation...</code> 怎么办？</summary>

这是正常的当前用户目录安装提示，不是报错，等待显示 `Successfully installed` 即可。

</details>

---

## 🚀 快速开始

### 1. 放好文件
把 `一键mp4转py.py` 和要转换的视频（支持 `.mp4` / `.mov` / `.mkv` / `.avi` / `.webm`）放在同一个文件夹，或稍后用 `--dir` 指定视频目录。

### 2. 一键转码
```bash
python "一键mp4转py.py"
```
> **小技巧**：终端输入 `python `（带空格）后，把 `一键mp4转py.py` 直接拖进窗口按回车即可。  
> 看到 `[QA PASS]` 后，同目录会生成对应的 `视频名_hd_ascii.py`。

### 3. 播放动画
```bash
python "视频名_hd_ascii.py"
```

> [!IMPORTANT]
> **高清观影必做**：播放后最大化终端窗口，按住 `Ctrl` + 鼠标滚轮向下（或连按 `Ctrl` + `-`）缩小字号——字号越小，字符网格越密，画面清晰度瞬间拉满。

---

## ⚙️ 参数怎么调

在终端中把参数直接接在脚本路径后面，用**空格**隔开；路径含空格或中文时用英文双引号 `"..."` 包裹：

```bash
python "脚本路径" [视频或目录] [参数1 值1] [参数2 值2] ...
```

### 常用组合方案（直接复制改路径）

```bash
# 1. 默认均衡档（推荐 · 68行 / 96色 / 20FPS，体积最小且长视频稳）
python "一键mp4转py.py" --dir "奶蛙舞蹈系列"

# 2. 色彩与流畅度加强档（128~192色 / 24FPS，适合短片追求更细腻色彩）
python "一键mp4转py.py" "测试.mp4" --height 80 --colors 192 --max-fps 24 --rd-flat 1200

# 3. 超长视频 / 极致小体积档（降低分辨率与帧率，加快转码并控体积）
python "一键mp4转py.py" "长视频.mp4" --height 48 --colors 64 --max-fps 15 --rd-flat 3200

# 4. 去右上角水印 + 自定义输出文件
python "一键mp4转py.py" "测试.mp4" --rm-wm -o "自定义动画.py"
```

---

## 📖 完整参数表

### 转码参数（`一键mp4转py.py`）

| 参数 | 默认值 | 说明 |
| :--- | :---: | :--- |
| `inputs` | 同目录全部视频 | 指定单个或多个视频路径 |
| `--dir <目录>` | 脚本所在目录 | 批量扫描并转换指定文件夹内所有视频 |
| `-o` / `--output <文件>` | 自动命名 | 单文件转码时自定义输出 `.py` 路径 |
| `--out-dir <目录>` | 视频所在目录 | 批量转码时统一指定输出目录 |
| `--height <N>` | `68` | 网格目标行数，越高越清晰、体积越大（推荐 `48~95`） |
| `--max-width <N>` | `220` | 网格最大列数上限 |
| `--colors <N>` | `96` | 自适应码本色数（`16~255`），越高色彩过渡越细腻 |
| `--max-fps <FPS>` | `20` | 帧率上限（填 `0` 保持原视频帧率；流畅党可设 `24`~`30`） |
| `--rd-flat <float>` | `2400` | 平坦区帧间率失真去抖阈值（越大体积越小，填 `0` 关闭） |
| `--rd-edge <float>` | `350` | 高梯度边缘区帧间去抖阈值（数值越低边缘越锐利、越不拖影） |
| `--dict-kb <N>` | `512` | 每通道 LZMA2 词典大小 KB（控制播放端内存占用） |
| `--rm-wm` | 关闭 | 自动去除右上角浅色水印（如 B 站水印） |
| `--charset` | `letters` | 纯字母集：`letters`（52 字母）/ `upper` / `lower` |
| `--bg` | `auto` | 背景抠图模式：`auto` / `none` / `black` / `white` |
| `--lzma-preset <1-9>` | `6` | LZMA 压缩等级，越高压缩略慢但体积略小 |

<details>
<summary>展开高级微调参数（锐化 / 对比度 / 裁切 / 强制尺寸）</summary>

| 参数 | 默认值 | 说明 |
| :--- | :---: | :--- |
| `--width <N>` + `--force-size` | 关闭 | 强制拉伸至指定列数与行数 |
| `--no-trim` | 关闭 | 禁用黑底大片留白自动裁切 |
| `--sharpen <float>` | `0.55` | 缩放前锐化强度 |
| `--post-sharpen <float>` | `0.50` | 缩放后网格边缘锐化强度 |
| `--clahe <float>` | `2.2` | 局部对比度增强强度 |
| `--dither <float>` | `0.0` | 4×4 Bayer 抖动幅度（默认关闭以保持边缘锐利与小体积） |
| `--gamma <float>` | `0.92` | 亮度 Gamma 校正 |

</details>

### 播放参数（`*_hd_ascii.py`）

| 参数 | 默认值 | 说明 | 示例 |
| :--- | :---: | :--- | :--- |
| `--once` | 循环播放 | 只播放一遍后自动退出 | `python 动画_hd_ascii.py --once` |
| `--speed <倍率>` | `1.0` | 调整播放倍速（如 `1.5` 加速 / `0.5` 慢放） | `python 动画_hd_ascii.py --speed 1.5` |
| `--scale <比例>` | `1.0` | 调整画面占终端窗口的缩放比例 | `python 动画_hd_ascii.py --scale 0.8` |
| `--fps <FPS>` | 采样帧率 | 覆盖默认播放帧率 | `python 动画_hd_ascii.py --fps 30` |
| `--no-resize` | 自适应 | 禁用随终端窗口尺寸自动缩放 | `python 动画_hd_ascii.py --no-resize` |

---

## ❓ 常见问题

<details>
<summary><strong>1. 转长视频 / 1080p 视频会爆内存吗？</strong></summary>

不会。`一键mp4转py.py` 采用两遍流式读取，只在抽样阶段保留最多 36 张缩略图，正式编码时逐帧解码并直接送入流式压缩。实测 12 分 36 秒的 1080p 视频（`20,038` 帧）转码过程仅占约 `259 MB` 内存即可完成。

</details>

<details>
<summary><strong>2. 提示 <code>ModuleNotFoundError: No module named 'cv2'</code></strong></summary>

当前 Python 环境尚未安装转码依赖，运行目录内的 `一键安装依赖.bat` 或按「准备工作」执行 `pip install opencv-python numpy` 即可。

</details>

<details>
<summary><strong>3. 播放时颜色异常或出现乱码</strong></summary>

旧版 Windows CMD 对 24-bit TrueColor 支持较差，请改用 **Windows Terminal** 或新版 **PowerShell** 运行。

</details>

<details>
<summary><strong>4. 发给别人播放需要装 OpenCV 吗？</strong></summary>

不需要。仅转码阶段依赖 `opencv-python` 和 `numpy`，成品 `*_hd_ascii.py` 只用 Python 标准库，任何装有 Python 的电脑都能直接播。

</details>

<details>
<summary><strong>5. 如何进一步压小体积，或调高色彩/流畅度？</strong></summary>

- **压小体积**：调低 `--height 48`、`--colors 64`、`--max-fps 15`，或调高 `--rd-flat 3200`。
- **高画质/高流畅度**：调高 `--height 80`、`--colors 192`、`--max-fps 24`，并降低 `--rd-flat 1200`。

</details>
