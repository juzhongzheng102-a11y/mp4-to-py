@echo off
chcp 65001 >nul
title MP4 to Py - 一键安装转码依赖

echo ==================================================
echo   MP4 to Py · 一键安装转码依赖 (opencv-python / numpy)
echo ==================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+ 并勾选 "Add Python to PATH"：
    echo        https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

python --version
echo.
echo [1/2] 正在通过清华镜像安装 opencv-python 和 numpy...
python -m pip install -U opencv-python numpy -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo.
    echo [提示] 镜像安装失败，尝试使用官方源重试...
    python -m pip install -U opencv-python numpy
    if errorlevel 1 (
        echo.
        echo [失败] 依赖安装失败，请检查网络或手动执行上述命令。
        pause
        exit /b 1
    )
)

echo.
echo [2/2] 正在验证环境...
python -c "import cv2, numpy; print('验证通过: OpenCV', cv2.__version__, '| NumPy', numpy.__version__)"
if errorlevel 1 (
    echo [失败] 依赖导入失败，请尝试重启终端后重试。
    pause
    exit /b 1
)

echo.
echo [完成] 依赖已就绪，现在可以运行「一键mp4转py.py」了！
pause
