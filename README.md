# MP4 to Py — 视频转真彩纯字母终端动画

把任意短视频（`.mp4` / `.mov` / `.mkv` / `.avi` / `.webm`）一键转换为**单个独立、零第三方依赖**的 Python 终端真彩字符动画文件（`*_hd_ascii.py`）。

> [!TIP]
> 仅制作转码的电脑需要安装 `opencv-python` 和 `numpy`；生成的成品 `*_hd_ascii.py` 只依赖 Python 标准库，发给任何人即可直接运行播放。

---

## ✨ 核心特点

- **成品零依赖**：输出脚本仅使用 Python 标准库（`argparse`、`base64`、`ctypes`、`lzma`、`os`、`shutil`、`sys`、`time`），开箱即播。
- **纯字母 24-bit 真彩**：仅使用纯英文字母按视觉密度分级（默认大小写 52 级，可选纯大写/纯小写 26 级），搭配纯黑背景与 24-bit TrueColor ANSI 颜色渲染。
- **智能抠图与画质增强**：自动识别实景、纯黑或纯白背景并裁除大片黑边；支持右上角浅色水印去除（`--rm-wm`），内置锐化、CLAHE 局部对比度增强、Gamma 调节与 4×4 Bayer 抖动。
- **高压缩与自动质检**：采用帧间 XOR + LZMA + Base85 打包内嵌数据；转码完成后自动执行 `py_compile` 编译检查与解码/渲染耗时测试（输出 `[QA PASS]`）。
- **自适应窗口播放**：播放时实时适配终端窗口缩放，支持倍速、单次播放与比例缩放；按 `Ctrl+C` 退出后自动恢复终端状态。

---

## 🎬 效果展示（奶蛙舞蹈系列）

以下示例均可在下方直接在线播放对比，也可前往 [`examples/`](examples/) 目录下载原视频（`.mp4`）或直接运行对应的零依赖 `*_hd_ascii.py` 脚本体验终端真彩效果：

### 1. 《新宝岛》｜猛龙舞团（`160×80 · 60 FPS`）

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

https://github.com/user-attachments/assets/20be6fb9-93e0-478d-8e2c-934535dcd031

</td>
</tr>
</table>

### 2. 四小奶鹅（`120×80 · 60 FPS`）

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

https://github.com/user-attachments/assets/aafa2de4-a936-4ad0-97de-f1adb96e596b

</td>
</tr>
</table>

### 3. 奶娃太极拳：左右野马分鬃（`240×69 · 30 FPS`）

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

https://github.com/user-attachments/assets/07dc9221-c7e1-4858-9c59-4c798f829ba4

</td>
</tr>
</table>

### 4. 奶蛙 战斗！（`160×80 · 30 FPS`）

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

https://github.com/user-attachments/assets/f4155bc9-666e-4fb0-9460-fb90ad1f000d

</td>
</tr>
</table>

---

## 🛠️ 准备工作（仅转码端需要）

确保已安装 **Python 3.8+**，在终端（Windows 推荐使用 **Windows Terminal** 或新版 **PowerShell**）安装依赖：

```bash
python -m pip install opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> [!NOTE]
> Windows 若提示 `Defaulting to user installation because normal site-packages is not writeable`，属于正常用户目录安装提示，等待显示 `Successfully installed` 即可。

---

## 🚀 快速开始

### 第 1 步：放入视频文件
将 `一键mp4转py.py` 与待转换的视频放在同一文件夹中（支持单个或多个视频）。

### 第 2 步：一键转码
在终端运行脚本（不指定路径时，默认只扫描脚本所在文件夹内的视频）：

```bash
python 一键mp4转py.py
```

- 小技巧：在终端输入 `python `（带空格）后，将 `一键mp4转py.py` 直接拖入终端窗口按回车即可。
- 如视频右上角有浅色水印（如 B 站水印），加上 `--rm-wm`：

```bash
python 一键mp4转py.py --rm-wm
```

看到 `[QA PASS]` 后，同目录会生成对应的 `视频名_hd_ascii.py`。

### 第 3 步：播放动画

```bash
python 视频名_hd_ascii.py
```

> [!IMPORTANT]
> **高清观影建议**：开始播放后最大化终端窗口，然后按住 `Ctrl` + 鼠标滚轮向下滚动（或连续按 `Ctrl` + `-`）缩小终端字号。字号越小，字符网格越密集，画面越清晰。

---

## ⚙️ 参数说明

### 1. 转码参数（`一键mp4转py.py`）

| 参数 | 默认值 | 说明 | 示例 |
| --- | --- | --- | --- |
| `inputs` | 自动扫描同目录 | 指定单个或多个视频路径 | `python 一键mp4转py.py "测试.mp4"` |
| `--dir` | 脚本所在目录 | 手动指定批量扫描目录 | `python 一键mp4转py.py --dir ./videos` |
| `-o` / `--output` | 自动命名 | 单文件转码时指定输出 `.py` 路径 | `python 一键mp4转py.py a.mp4 -o out.py` |
| `--out-dir` | 视频所在目录 | 指定批量输出目录 | `python 一键mp4转py.py --out-dir ./out` |
| `--rm-wm` | 关闭 | 自动去除右上角浅色水印 | `python 一键mp4转py.py --rm-wm` |
| `--height` | `80` | 字符网格目标行数（推荐 `75~95`） | `python 一键mp4转py.py --height 90` |
| `--max-width` | `240` | 最大列数上限 | `python 一键mp4转py.py --max-width 200` |
| `--charset` | `letters` | 字符集：`letters`（52 字母）/ `upper` / `lower` | `python 一键mp4转py.py --charset upper` |
| `--bg` | `auto` | 背景抠图模式：`auto` / `none` / `black` / `white` | `python 一键mp4转py.py --bg black` |
| `--max-fps` | `0`（原帧率） | 限制最大帧率以减小输出体积 | `python 一键mp4转py.py --max-fps 24` |
| `--lzma-preset` | `6` | LZMA 压缩等级（`1~9`） | `python 一键mp4转py.py --lzma-preset 9` |

<details>
<summary>更多微调参数（画质 / 裁切 / 强制尺寸）</summary>

- `--width <N>` + `--force-size`：强制拉伸至指定列数与行数
- `--no-trim`：禁用黑底大片留白自动裁切
- `--sharpen <float>`：缩放前锐化强度（默认 `0.65`）
- `--clahe <float>`：局部对比度增强强度（默认 `2.8`）
- `--dither <float>`：Bayer 抖动幅度（默认 `0.06`）
- `--gamma <float>`：亮度 Gamma（默认 `0.92`）

</details>

### 2. 播放参数（`*_hd_ascii.py`）

| 参数 | 默认值 | 说明 | 示例 |
| --- | --- | --- | --- |
| `--once` | 循环播放 | 仅播放一遍后自动退出 | `python 动画_hd_ascii.py --once` |
| `--fps` | 视频原采样帧率 | 覆盖默认播放帧率 | `python 动画_hd_ascii.py --fps 30` |
| `--speed` | `1.0` | 调整播放倍速 | `python 动画_hd_ascii.py --speed 1.5` |
| `--scale` | `1.0` | 调整画面占终端窗口的缩放比例 | `python 动画_hd_ascii.py --scale 0.8` |
| `--no-resize` | 自适应缩放 | 禁用随终端窗口尺寸自动缩放 | `python 动画_hd_ascii.py --no-resize` |

---

## ❓ 常见问题

1. **提示 `ModuleNotFoundError: No module named 'cv2'`**  
   说明当前 Python 环境未安装转码依赖，按「准备工作」执行 `pip install opencv-python numpy` 即可。
2. **播放时颜色异常或出现乱码**  
   旧版 Windows CMD 对 24-bit 真彩支持较差，建议使用 Windows Terminal 或新版 PowerShell 运行。
3. **发给别人播放需要装 OpenCV 吗？**  
   不需要。只有转码阶段需要 `opencv-python` 与 `numpy`，生成的 `*_hd_ascii.py` 仅使用 Python 标准库。
