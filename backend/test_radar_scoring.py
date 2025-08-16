#!/usr/bin/env python3
"""
测试雷达图评分功能
验证五大维度评分计算的正确性
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from models.schemas import UserBackground
from services.radar_scoring_service import RadarScoringService
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_radar_scoring():
    """测试雷达图评分功能"""
    
    # 创建评分服务实例
    scoring_service = RadarScoringService()
    
    # 测试用例1: 高分学生
    print("\n=== 测试用例1: 高分学生 ===")
    high_score_user = UserBackground(
        undergraduate_university="清华大学",
        undergraduate_major="计算机科学与技术",
        gpa=3.9,
        gpa_scale="4.0",
        graduation_year=2024,
        language_test_type="TOEFL",
        language_total_score=115,
        gre_total=335,
        target_countries=["美国"],
        target_majors=["计算机科学"],
        target_degree_type="Master",
        research_experiences=[
            {
                "title": "深度学习算法优化研究",
                "description": "在清华大学计算机系参与深度学习算法优化项目，发表SCI论文2篇，获得国家级科研奖项",
                "duration": "2年"
            }
        ],
        internship_experiences=[
            {
                "company": "Google",
                "position": "软件工程师实习生",
                "description": "在Google总部参与核心搜索算法优化，负责机器学习模型开发",
                "duration": "6个月"
            }
        ]
    )
    
    scores1 = scoring_service.calculate_radar_scores(high_score_user)
    print(f"高分学生雷达图得分: {scores1}")
    print(f"[学术能力: {scores1[0]}, 语言能力: {scores1[1]}, 科研背景: {scores1[2]}, 实习背景: {scores1[3]}, 院校背景: {scores1[4]}]")
    
    # 测试用例2: 中等学生
    print("\n=== 测试用例2: 中等学生 ===")
    medium_score_user = UserBackground(
        undergraduate_university="北京理工大学",
        undergraduate_major="电子工程",
        gpa=3.5,
        gpa_scale="4.0",
        graduation_year=2024,
        language_test_type="IELTS",
        language_total_score=7.0,
        target_countries=["英国"],
        target_majors=["电子工程"],
        target_degree_type="Master",
        research_experiences=[
            {
                "title": "电路设计项目",
                "description": "参与学校实验室的电路设计项目，完成毕业设计",
                "duration": "1年"
            }
        ],
        internship_experiences=[
            {
                "company": "华为技术有限公司",
                "position": "硬件工程师实习生",
                "description": "参与5G基站硬件设计和测试工作",
                "duration": "3个月"
            }
        ]
    )
    
    scores2 = scoring_service.calculate_radar_scores(medium_score_user)
    print(f"中等学生雷达图得分: {scores2}")
    print(f"[学术能力: {scores2[0]}, 语言能力: {scores2[1]}, 科研背景: {scores2[2]}, 实习背景: {scores2[3]}, 院校背景: {scores2[4]}]")
    
    # 测试用例3: 普通学生
    print("\n=== 测试用例3: 普通学生 ===")
    low_score_user = UserBackground(
        undergraduate_university="某普通本科院校",
        undergraduate_major="工商管理",
        gpa=3.0,
        gpa_scale="4.0",
        graduation_year=2024,
        target_countries=["澳大利亚"],
        target_majors=["商科"],
        target_degree_type="Master",
        research_experiences=[],
        internship_experiences=[]
    )
    
    scores3 = scoring_service.calculate_radar_scores(low_score_user)
    print(f"普通学生雷达图得分: {scores3}")
    print(f"[学术能力: {scores3[0]}, 语言能力: {scores3[1]}, 科研背景: {scores3[2]}, 实习背景: {scores3[3]}, 院校背景: {scores3[4]}]")
    
    # 验证评分合理性
    print("\n=== 评分合理性验证 ===")
    
    # 验证1: 清华大学学生的院校背景分数应该最高
    assert scores1[4] > scores2[4] > scores3[4], "院校背景评分不符合预期"
    print("✅ 院校背景评分正确")
    
    # 验证2: 高GPA学生的学术能力分数应该最高
    assert scores1[0] > scores2[0] > scores3[0], "学术能力评分不符合预期"
    print("✅ 学术能力评分正确")
    
    # 验证3: 有语言成绩的学生分数应该高于没有的
    assert scores1[1] > scores3[1] and scores2[1] > scores3[1], "语言能力评分不符合预期"
    print("✅ 语言能力评分正确")
    
    # 验证4: 有科研经历的学生分数应该高于没有的
    assert scores1[2] > scores3[2] and scores2[2] > scores3[2], "科研背景评分不符合预期"
    print("✅ 科研背景评分正确")
    
    # 验证5: 有实习经历的学生分数应该高于没有的
    assert scores1[3] > scores3[3] and scores2[3] > scores3[3], "实习背景评分不符合预期"
    print("✅ 实习背景评分正确")
    
    print("\n🎉 所有测试通过！雷达图评分功能正常工作")
    
    return True

def test_individual_scoring_methods():
    """测试各个评分方法的独立功能"""
    
    scoring_service = RadarScoringService()
    
    print("\n=== 测试各个评分方法 ===")
    
    # 测试学术能力评分
    test_user = UserBackground(
        undergraduate_university="测试大学",
        undergraduate_major="测试专业",
        gpa=3.8,
        gpa_scale="4.0",
        graduation_year=2024,
        target_countries=["美国"],
        target_majors=["计算机科学"],
        target_degree_type="Master"
    )
    
    academic_score = scoring_service._calculate_academic_score(test_user)
    print(f"学术能力得分 (GPA 3.8/4.0): {academic_score}")
    assert 90 <= academic_score <= 100, f"学术能力评分异常: {academic_score}"
    
    # 测试语言能力评分
    test_user.language_test_type = "TOEFL"
    test_user.language_total_score = 105
    language_score = scoring_service._calculate_language_score(test_user)
    print(f"语言能力得分 (TOEFL 105): {language_score}")
    assert 80 <= language_score <= 95, f"语言能力评分异常: {language_score}"
    
    # 测试院校背景评分
    test_user.undergraduate_university = "北京大学"
    university_score = scoring_service._calculate_university_score(test_user)
    print(f"院校背景得分 (北京大学): {university_score}")
    assert 99 <= university_score <= 100, f"院校背景评分异常: {university_score}"
    
    print("✅ 各个评分方法测试通过")

if __name__ == "__main__":
    try:
        print("开始测试雷达图评分功能...")
        
        # 测试各个评分方法
        test_individual_scoring_methods()
        
        # 测试完整评分功能
        test_radar_scoring()
        
        print("\n🎉 所有测试完成！雷达图评分功能实现成功")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)