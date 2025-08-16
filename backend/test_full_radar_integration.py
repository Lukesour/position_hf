#!/usr/bin/env python3
"""
测试完整的雷达图集成功能
验证从API端点到前端的完整数据流
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import requests
import json
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_api_with_radar_scores():
    """测试API端点是否正确返回雷达图评分"""
    
    # API端点
    api_url = "http://localhost:8000/api/analyze"
    
    # 测试数据
    test_data = {
        "undergraduate_university": "清华大学",
        "undergraduate_major": "计算机科学与技术",
        "gpa": 3.8,
        "gpa_scale": "4.0",
        "graduation_year": 2024,
        "language_test_type": "TOEFL",
        "language_total_score": 110,
        "gre_total": 330,
        "target_countries": ["美国"],
        "target_majors": ["计算机科学"],
        "target_degree_type": "Master",
        "research_experiences": [
            {
                "title": "机器学习研究项目",
                "description": "在清华大学参与深度学习算法研究，发表论文1篇",
                "duration": "1年"
            }
        ],
        "internship_experiences": [
            {
                "company": "腾讯",
                "position": "算法工程师实习生",
                "description": "参与推荐算法优化项目",
                "duration": "3个月"
            }
        ]
    }
    
    try:
        print("=== 测试API端点雷达图功能 ===")
        print(f"发送请求到: {api_url}")
        print(f"测试数据: {json.dumps(test_data, ensure_ascii=False, indent=2)}")
        
        # 发送POST请求
        response = requests.post(
            api_url,
            json=test_data,
            headers={"Content-Type": "application/json"},
            timeout=120  # 增加超时时间，因为需要调用AI模型
        )
        
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            # 检查是否包含雷达图评分
            if "radar_scores" in result:
                radar_scores = result["radar_scores"]
                print(f"✅ 成功获取雷达图评分: {radar_scores}")
                
                # 验证评分格式
                if isinstance(radar_scores, list) and len(radar_scores) == 5:
                    print("✅ 雷达图评分格式正确 (包含5个维度)")
                    
                    # 验证评分范围
                    all_valid = all(isinstance(score, int) and 0 <= score <= 100 for score in radar_scores)
                    if all_valid:
                        print("✅ 雷达图评分数值范围正确 (0-100)")
                        
                        # 打印详细评分
                        dimensions = ['学术能力', '语言能力', '科研背景', '实习背景', '院校背景']
                        print("\n雷达图详细评分:")
                        for i, (dim, score) in enumerate(zip(dimensions, radar_scores)):
                            print(f"  {dim}: {score}分")
                        
                        # 验证其他字段是否仍然存在
                        required_fields = ["competitiveness", "school_recommendations", "similar_cases"]
                        missing_fields = [field for field in required_fields if field not in result]
                        
                        if not missing_fields:
                            print("✅ 所有必需字段都存在")
                            print("\n🎉 API集成测试完全成功！")
                            return True
                        else:
                            print(f"❌ 缺少必需字段: {missing_fields}")
                            return False
                    else:
                        print("❌ 雷达图评分数值范围不正确")
                        return False
                else:
                    print(f"❌ 雷达图评分格式不正确: {radar_scores}")
                    return False
            else:
                print("❌ 响应中缺少雷达图评分字段")
                print(f"响应字段: {list(result.keys())}")
                return False
        else:
            print(f"❌ API请求失败: {response.status_code}")
            print(f"错误信息: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到API服务器，请确保后端服务正在运行")
        print("提示: 运行 'uvicorn app.main:app --reload --host 0.0.0.0 --port 8000' 启动后端服务")
        return False
    except requests.exceptions.Timeout:
        print("❌ API请求超时")
        return False
    except Exception as e:
        print(f"❌ 测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_different_user_profiles():
    """测试不同用户档案的雷达图评分差异"""
    
    api_url = "http://localhost:8000/api/analyze"
    
    # 测试用例1: 高分学生
    high_score_data = {
        "undergraduate_university": "北京大学",
        "undergraduate_major": "计算机科学与技术",
        "gpa": 3.9,
        "gpa_scale": "4.0",
        "graduation_year": 2024,
        "language_test_type": "TOEFL",
        "language_total_score": 115,
        "gre_total": 335,
        "target_countries": ["美国"],
        "target_majors": ["计算机科学"],
        "target_degree_type": "Master",
        "research_experiences": [
            {
                "title": "顶级会议论文发表",
                "description": "在NIPS、ICML等顶级会议发表论文3篇，获得最佳论文奖",
                "duration": "2年"
            }
        ],
        "internship_experiences": [
            {
                "company": "Google",
                "position": "研究科学家实习生",
                "description": "在Google Brain团队参与前沿AI研究",
                "duration": "6个月"
            }
        ]
    }
    
    # 测试用例2: 普通学生
    normal_score_data = {
        "undergraduate_university": "某普通本科院校",
        "undergraduate_major": "工商管理",
        "gpa": 3.2,
        "gpa_scale": "4.0",
        "graduation_year": 2024,
        "target_countries": ["澳大利亚"],
        "target_majors": ["商科"],
        "target_degree_type": "Master",
        "research_experiences": [],
        "internship_experiences": []
    }
    
    print("\n=== 测试不同用户档案的评分差异 ===")
    
    try:
        # 测试高分学生
        print("\n测试高分学生...")
        response1 = requests.post(api_url, json=high_score_data, timeout=120)
        if response1.status_code == 200:
            result1 = response1.json()
            scores1 = result1.get("radar_scores", [])
            print(f"高分学生雷达图评分: {scores1}")
        else:
            print("高分学生测试失败")
            return False
        
        # 测试普通学生
        print("\n测试普通学生...")
        response2 = requests.post(api_url, json=normal_score_data, timeout=120)
        if response2.status_code == 200:
            result2 = response2.json()
            scores2 = result2.get("radar_scores", [])
            print(f"普通学生雷达图评分: {scores2}")
        else:
            print("普通学生测试失败")
            return False
        
        # 验证评分差异
        if len(scores1) == 5 and len(scores2) == 5:
            dimensions = ['学术能力', '语言能力', '科研背景', '实习背景', '院校背景']
            print("\n评分对比:")
            for i, dim in enumerate(dimensions):
                print(f"  {dim}: 高分学生 {scores1[i]} vs 普通学生 {scores2[i]}")
            
            # 验证高分学生在各维度都应该高于或等于普通学生
            all_higher = all(scores1[i] >= scores2[i] for i in range(5))
            if all_higher:
                print("✅ 评分差异符合预期")
                return True
            else:
                print("❌ 评分差异不符合预期")
                return False
        else:
            print("❌ 评分数据格式错误")
            return False
            
    except Exception as e:
        print(f"❌ 差异测试失败: {str(e)}")
        return False

if __name__ == "__main__":
    print("开始测试完整的雷达图集成功能...")
    
    # 基础API测试
    success1 = test_api_with_radar_scores()
    
    if success1:
        # 差异测试
        success2 = test_different_user_profiles()
        
        if success2:
            print("\n🎉 所有集成测试通过！雷达图功能完全正常")
        else:
            print("\n❌ 差异测试失败")
    else:
        print("\n❌ 基础API测试失败")
        print("\n提示: 请确保后端服务正在运行:")
        print("cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")