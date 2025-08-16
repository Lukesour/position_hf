#!/usr/bin/env python3
"""
测试实时进度显示系统的脚本
"""

import asyncio
import json
import websockets
import requests
import time
from datetime import datetime

# 配置
BACKEND_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000"

def test_backend_health():
    """测试后端健康状态"""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        print(f"✅ 后端健康检查: {response.status_code}")
        print(f"   响应: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ 后端健康检查失败: {e}")
        return False

async def test_websocket_connection(session_id):
    """测试WebSocket连接"""
    try:
        uri = f"{WS_URL}/ws/analysis/{session_id}"
        print(f"🔗 尝试连接WebSocket: {uri}")
        
        async with websockets.connect(uri) as websocket:
            print("✅ WebSocket连接成功")
            
            # 发送心跳
            await websocket.send("ping")
            print("📤 发送心跳消息")
            
            # 等待一段时间接收消息
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"📥 收到消息: {message}")
                
                # 尝试解析为JSON
                try:
                    data = json.loads(message)
                    print(f"   解析后的数据: {data}")
                except json.JSONDecodeError:
                    print(f"   非JSON消息: {message}")
                    
            except asyncio.TimeoutError:
                print("⏰ 5秒内未收到消息（正常，因为还没有开始分析）")
                
        return True
        
    except Exception as e:
        print(f"❌ WebSocket连接失败: {e}")
        return False

def test_analysis_api():
    """测试分析API"""
    try:
        # 1. 先获取session ID
        print("🧪 测试分析API...")
        print("   步骤1: 获取session ID...")
        
        session_response = requests.post(f"{BACKEND_URL}/api/start-analysis", timeout=10)
        if session_response.status_code != 200:
            print(f"❌ 获取session ID失败: {session_response.status_code}")
            return False, None
            
        session_data = session_response.json()
        session_id = session_data.get('session_id')
        print(f"   ✅ 获取到session ID: {session_id}")
        
        # 2. 构造测试数据
        test_data = {
            "undergraduate_university": "清华大学",
            "undergraduate_major": "计算机科学与技术",
            "gpa": 3.8,
            "gpa_scale": "4.0",
            "graduation_year": 2024,
            "language_test_type": "TOEFL",
            "language_total_score": 105,
            "target_countries": ["美国", "英国"],
            "target_majors": ["计算机科学", "人工智能"],
            "target_degree_type": "硕士"
        }
        
        print("   步骤2: 开始分析...")
        print(f"   请求数据: {json.dumps(test_data, ensure_ascii=False, indent=2)}")
        
        # 3. 发送分析请求（注意：这会触发实际的分析过程）
        response = requests.post(
            f"{BACKEND_URL}/api/analyze/{session_id}",
            json=test_data,
            timeout=300  # 5分钟超时
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ 分析API调用成功")
            print(f"   Session ID: {result.get('session_id', 'N/A')}")
            print(f"   报告包含: {len(result.get('similar_cases', []))} 个相似案例")
            return True, session_id
        else:
            print(f"❌ 分析API调用失败: {response.status_code}")
            print(f"   错误信息: {response.text}")
            return False, None
            
    except Exception as e:
        print(f"❌ 分析API测试失败: {e}")
        return False, None

async def monitor_progress(session_id, duration=60):
    """监控指定会话的进度"""
    try:
        uri = f"{WS_URL}/ws/analysis/{session_id}"
        print(f"📊 开始监控进度 (会话: {session_id})")
        
        async with websockets.connect(uri) as websocket:
            start_time = time.time()
            
            while time.time() - start_time < duration:
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    
                    try:
                        data = json.loads(message)
                        timestamp = datetime.now().strftime("%H:%M:%S")
                        print(f"[{timestamp}] 📈 进度更新:")
                        print(f"   步骤: {data.get('step_name', 'N/A')}")
                        print(f"   进度: {data.get('progress_percentage', 0)}%")
                        print(f"   状态: {data.get('status_message', 'N/A')}")
                        
                        if data.get('extra_data'):
                            print(f"   额外数据: {data['extra_data']}")
                        
                        # 如果完成，退出监控
                        if data.get('progress_percentage', 0) >= 100:
                            print("🎉 分析完成！")
                            break
                            
                    except json.JSONDecodeError:
                        print(f"📥 收到非JSON消息: {message}")
                        
                except asyncio.TimeoutError:
                    # 发送心跳
                    await websocket.send("ping")
                    
            print("⏹️ 进度监控结束")
            
    except Exception as e:
        print(f"❌ 进度监控失败: {e}")

async def main():
    """主测试函数"""
    print("🚀 开始测试实时进度显示系统")
    print("=" * 50)
    
    # 1. 测试后端健康状态
    if not test_backend_health():
        print("❌ 后端服务不可用，请先启动后端服务")
        return
    
    print()
    
    # 2. 测试WebSocket连接
    test_session_id = "test-session-123"
    if not await test_websocket_connection(test_session_id):
        print("❌ WebSocket连接失败")
        return
    
    print()
    
    # 3. 询问是否进行完整测试
    print("⚠️  注意：完整测试将调用实际的分析API，可能需要几分钟时间")
    choice = input("是否继续进行完整测试？(y/N): ").strip().lower()
    
    if choice == 'y':
        print("\n🔄 开始完整测试...")
        
        # 4. 测试分析API并监控进度
        success, session_id = test_analysis_api()
        
        if success and session_id:
            print(f"\n📊 开始监控会话 {session_id} 的进度...")
            await monitor_progress(session_id, duration=300)  # 5分钟监控
        else:
            print("❌ 无法获取有效的会话ID，跳过进度监控")
    else:
        print("✅ 基础连接测试完成")
    
    print("\n🏁 测试完成")

if __name__ == "__main__":
    asyncio.run(main())
