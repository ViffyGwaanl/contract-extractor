#!/bin/bash
# 合同信息提取系统 - Web服务启动脚本

cd "$(dirname "$0")"

# 激活虚拟环境
source venv/bin/activate

# 启动Web服务
echo "🚀 启动合同信息管理系统..."
echo "📍 访问地址: http://localhost:8080"
echo ""

uvicorn backend.main:app --host 0.0.0.0 --port 8080 --reload
