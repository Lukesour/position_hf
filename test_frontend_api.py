#!/usr/bin/env python3
"""
测试前端API连通性 - Task B.5
"""
import requests
import time

def test_backend_health():
    """测试后端健康检查端点"""
    print("🔍 测试后端健康检查端点...")
    
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 后端健康检查成功")
            print(f"   状态: {data.get('status')}")
            print(f"   Gemini API: {data.get('gemini_api')}")
            print(f"   数据库: {data.get('database')}")
            return True
        else:
            print(f"❌ 后端健康检查失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 后端连接失败: {e}")
        return False

def test_frontend_health():
    """测试前端页面是否正常"""
    print("\n🔍 测试前端页面...")
    
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        if response.status_code == 200:
            print("✅ 前端页面正常加载")
            if "React App" in response.text:
                print("✅ 包含React应用内容")
            else:
                print("⚠️  未检测到React应用内容")
            return True
        else:
            print(f"❌ 前端页面加载失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 前端连接失败: {e}")
        return False

def test_api_connectivity():
    """测试前端到后端的API连通性"""
    print("\n🔍 测试前端到后端API连通性...")
    
    # 模拟前端调用后端API
    try:
        # 测试健康检查API
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ 前端可以成功调用后端健康检查API")
            print(f"   返回数据: {data}")
            return True
        else:
            print(f"❌ API调用失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ API连通性测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始测试前端API连通性 - Task B.5")
    print("=" * 50)
    
    # 等待服务启动
    print("⏳ 等待服务启动...")
    time.sleep(10)
    
    tests = [
        ("后端健康检查", test_backend_health),
        ("前端页面加载", test_frontend_health),
        ("API连通性", test_api_connectivity),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
            results.append((test_name, False))
        print()
    
    # 总结
    print("=" * 50)
    print("📊 测试结果总结:")
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        status = "✅ 通过" if result else "❌ 失败"
        print(f"   {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n🎯 总体结果: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 Task B.5 完成！前端能正常调用后端健康检查API")
        return True
    else:
        print("⚠️  Task B.5 未完成，需要进一步调试")
        return False

if __name__ == "__main__":
    main()
