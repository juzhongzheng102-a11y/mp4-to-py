╔══════════════════════════════════════════════════════════════════╗
║            MP4 to Py · 视频转真彩纯字母终端动画 使用说明            ║
╚══════════════════════════════════════════════════════════════════╝

把任意短视频（.mp4 / .mov / .mkv / .avi / .webm）一键转换为
单个独立、零第三方依赖的 Python 终端真彩字符动画（*_hd_ascii.py）。

┌─ 核心亮点 ───────────────────────────────────────────────────────┐
│  • 成品零依赖   仅用 Python 标准库，发给任何人就能直接播放         │
│  • 纯字母真彩   52 级纯英文字母 + 纯黑底 + 24-bit 真彩色渲染       │
│  • 单平面高压缩 4D 自适应码本(128色) + 帧间去噪 + LZMA，体积省90%  │
│  • 智能抠图增强 自动识别实景/黑底/白底，去黑边、去水印、对比增强    │
│  • 自适应播放   随终端窗口实时缩放，Ctrl+C 退出自动恢复终端        │
└──────────────────────────────────────────────────────────────────┘


[ 1 ] 准备工作（仅转码电脑装一次，看动画不需要）
────────────────────────────────────────────────────────────────────
  方式 A（最省事）：直接双击文件夹里的「一键安装依赖.bat」，自动安装并验证。

  方式 B（终端一行命令，复制回车即可）：

  ▸ PowerShell：
    python --version; python -m pip install -U opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple; python -c "import cv2, numpy; print('OK:', cv2.__version__, numpy.__version__)"

  ▸ CMD：
    python --version && python -m pip install -U opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple && python -c "import cv2, numpy; print('OK:', cv2.__version__, numpy.__version__)"

  * 若出现黄色提示 "Defaulting to user installation..."，属正常提示，
    等待最后打印出 OK: ... 即表示安装成功。


[ 2 ] 快速开始（3 步完成）
────────────────────────────────────────────────────────────────────
  第 1 步  放好文件
           把「一键mp4转py.py」和视频放到同一目录（或用 --dir 指定目录）。

  第 2 步  一键转码
           python "一键mp4转py.py"

           小技巧：终端输入 python 加空格，把脚本拖进窗口按回车即可。
           看到 [QA PASS] 后，同目录会生成「视频名_hd_ascii.py」。

  第 3 步  播放动画
           python "视频名_hd_ascii.py"

  >>> 高清观影必做 <<<
  播放后最大化终端窗口，按住 Ctrl + 鼠标滚轮向下（或连按 Ctrl + -）
  把字体调小——字号越小，字符越密，画面清晰度瞬间提升！


[ 3 ] 参数怎么加（直接照抄改路径）
────────────────────────────────────────────────────────────────────
  格式：python "脚本路径" [视频或目录] [参数1 值1] [参数2 值2] ...
  规则：参数间用空格隔开；路径含空格或中文时必须加英文双引号 "..."。

  ▸ 默认均衡（推荐 · 批量转整个文件夹）
    python "一键mp4转py.py" --dir "奶蛙舞蹈系列"

  ▸ 极致小体积（长视频 / 方便直接发人）
    python "一键mp4转py.py" "测试.mp4" --height 48 --colors 64 --max-fps 20 --temporal-thresh 18

  ▸ 高清高帧率（大屏近看 / 细节更细腻）
    python "一键mp4转py.py" "测试.mp4" --height 80 --colors 255 --max-fps 30 --temporal-thresh 8

  ▸ 去右上角水印 + 自定义输出文件名
    python "一键mp4转py.py" "测试.mp4" --rm-wm -o "自定义动画.py"


[ 4 ] 常用参数速查
────────────────────────────────────────────────────────────────────
  【转码参数 · 运行 一键mp4转py.py 时使用】（完整列表加 -h 查看）

    --dir "目录"          批量转换指定文件夹内视频（默认脚本所在目录）
    -o "输出.py"          单文件转码时自定义输出路径
    --height 64           目标行数，越大越清晰/体积越大（推荐 48~90）
    --max-width 200       最大列数上限
    --colors 128          自适应码本色数 16~255，越高色彩越细腻
    --max-fps 24          最大帧率上限（填 0 保持原视频帧率）
    --temporal-thresh 14  帧间抖动抑制阈值，越大体积越小（填 0 关闭）
    --rm-wm               自动去除右上角浅色水印（如 B 站水印）
    --charset letters     纯字母集：letters(52字母) / upper / lower
    --bg auto             背景抠图：auto / none / black / white

  【播放参数 · 运行 *_hd_ascii.py 时使用】

    --once                仅播放一遍后自动退出（默认循环播放）
    --speed 1.5           调整播放倍速（如 1.5 加速 / 0.5 慢放）
    --scale 0.8           调整画面占终端窗口的缩放比例
    --fps 30              覆盖默认播放帧率
    --no-resize           禁用随终端窗口自动缩放


[ 5 ] 常见问题
────────────────────────────────────────────────────────────────────
  Q1. 提示 ModuleNotFoundError: No module named 'cv2'
      → 未装转码依赖，按第 [1] 步执行 pip install opencv-python numpy。

  Q2. 播放时颜色异常或出现乱码
      → 旧版 CMD 对 24-bit 真彩支持差，改用 Windows Terminal 或新版 PowerShell。

  Q3. 发给别人播放需要装 OpenCV 吗？
      → 不需要。成品 *_hd_ascii.py 仅用 Python 标准库，有 Python 就能播。

  Q4. 想把生成的 .py 体积压得更小怎么办？
      → 调低 --height(如 48)、--colors(如 64)、--max-fps(如 20)，
        或调高 --temporal-thresh(如 18)。
