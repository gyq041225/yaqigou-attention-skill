#!/bin/bash
cd "$(dirname "$0")"

echo ""
echo "========================================"
echo "  Attention Skill - Visual Attention Analyzer"
echo "========================================"
echo ""

if [ ! -f "venv/bin/activate" ]; then
    echo "[!] 虚拟环境不存在,首次启动需要先初始化"
    echo ""
    echo "请在终端跑:"
    echo "  python3 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple"
    echo ""
    read -p "按回车键退出..."
    exit 1
fi

echo "[*] 激活虚拟环境..."
source venv/bin/activate

echo "[*] 启动服务..."
echo ""
echo "--------------------------------------------------"
echo "  网页上传  → http://localhost:5005"
echo "  健康检查  → http://localhost:5005/health"
echo "--------------------------------------------------"
echo "  关闭服务  → 按 Ctrl+C 或直接关闭此窗口"
echo "--------------------------------------------------"
echo ""

python server.py

echo ""
echo "[*] 服务已停止"
read -p "按回车键退出..."
