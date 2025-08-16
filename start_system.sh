#!/bin/bash

# 启动实时进度显示系统的脚本

echo "🚀 启动留学定位系统（带实时进度显示）"
echo "=" * 50

# 检查是否在正确的目录
if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
    echo "❌ 请在项目根目录运行此脚本"
    exit 1
fi

# 函数：启动后端
start_backend() {
    echo "🔧 启动后端服务..."
    cd backend
    
    # 检查虚拟环境
    if [ ! -d "venv" ]; then
        echo "❌ 未找到虚拟环境，请先创建虚拟环境"
        exit 1
    fi
    
    # 激活虚拟环境
    source venv/bin/activate
    
    # 安装依赖（如果需要）
    pip install -r requirements.txt
    
    # 启动FastAPI服务器
    echo "🌐 启动FastAPI服务器 (http://localhost:8000)"
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
    BACKEND_PID=$!
    
    cd ..
    echo "✅ 后端服务已启动 (PID: $BACKEND_PID)"
}

# 函数：启动前端
start_frontend() {
    echo "🎨 启动前端服务..."
    cd frontend
    
    # 安装依赖（如果需要）
    if [ ! -d "node_modules" ]; then
        echo "📦 安装前端依赖..."
        npm install
    fi
    
    # 启动React开发服务器
    echo "🌐 启动React开发服务器 (http://localhost:3000)"
    npm start &
    FRONTEND_PID=$!
    
    cd ..
    echo "✅ 前端服务已启动 (PID: $FRONTEND_PID)"
}

# 函数：清理进程
cleanup() {
    echo "🛑 正在停止服务..."
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
        echo "✅ 后端服务已停止"
    fi
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null
        echo "✅ 前端服务已停止"
    fi
    exit 0
}

# 设置信号处理
trap cleanup SIGINT SIGTERM

# 启动服务
start_backend
sleep 3  # 等待后端启动

start_frontend
sleep 3  # 等待前端启动

echo ""
echo "🎉 系统启动完成！"
echo "📱 前端地址: http://localhost:3000"
echo "🔧 后端地址: http://localhost:8000"
echo "📊 API文档: http://localhost:8000/docs"
echo ""
echo "💡 新功能："
echo "   ✨ 实时进度显示"
echo "   🔗 WebSocket连接"
echo "   📈 详细步骤跟踪"
echo "   ⚡ 优雅降级机制"
echo ""
echo "🧪 运行测试: python test_progress_system.py"
echo "🛑 停止服务: Ctrl+C"
echo ""

# 等待用户中断
wait
