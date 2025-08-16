#!/usr/bin/env python3
"""
测试院校评分系统的准确性
验证新的分级逻辑是否符合需求
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.university_scoring_service import UniversityScoringService

def test_tier_0_universities():
    """测试 Tier 0 院校"""
    print("=== 测试 Tier 0 院校 ===")
    service = UniversityScoringService()
    
    tier_0_universities = ["清华大学", "北京大学"]
    
    for university in tier_0_universities:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == "Tier 0", f"{university} 应该是 Tier 0，但得到 {tier}"
        assert 99 <= score <= 100, f"{university} 分数应该在99-100之间，但得到 {score}"
    
    print("✅ Tier 0 测试通过\n")

def test_tier_1_universities():
    """测试 Tier 1 院校"""
    print("=== 测试 Tier 1 院校 ===")
    service = UniversityScoringService()
    
    tier_1_universities = [
        "北京航空航天大学", "北京理工大学", "中国人民大学", 
        "哈尔滨工业大学", "复旦大学", "南京大学", "浙江大学"
    ]
    
    for university in tier_1_universities:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == "Tier 1", f"{university} 应该是 Tier 1，但得到 {tier}"
        assert 95 <= score <= 98, f"{university} 分数应该在95-98之间，但得到 {score}"
    
    print("✅ Tier 1 测试通过\n")

def test_tier_2_universities():
    """测试 Tier 2 院校（重点测试山东大学）"""
    print("=== 测试 Tier 2 院校 ===")
    service = UniversityScoringService()
    
    tier_2_universities = [
        "山东大学", "武汉大学", "华中科技大学", "中山大学", 
        "四川大学", "厦门大学", "同济大学"
    ]
    
    for university in tier_2_universities:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == "Tier 2", f"{university} 应该是 Tier 2，但得到 {tier}"
        assert 85 <= score <= 94, f"{university} 分数应该在85-94之间，但得到 {score}"
    
    print("✅ Tier 2 测试通过（山东大学正确分级为 Tier 2）\n")

def test_tier_3_universities():
    """测试 Tier 3 院校"""
    print("=== 测试 Tier 3 院校 ===")
    service = UniversityScoringService()
    
    tier_3_universities = [
        "福州大学", "北京交通大学", "北京工业大学", 
        "北京科技大学", "中国传媒大学", "上海外国语大学"
    ]
    
    for university in tier_3_universities:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == "Tier 3", f"{university} 应该是 Tier 3，但得到 {tier}"
        assert 75 <= score <= 84, f"{university} 分数应该在75-84之间，但得到 {score}"
    
    print("✅ Tier 3 测试通过\n")

def test_tier_4_universities():
    """测试 Tier 4 院校（未在列表中的普通本科）"""
    print("=== 测试 Tier 4 院校 ===")
    service = UniversityScoringService()
    
    tier_4_universities = [
        "福建工程学院", "某某理工学院", "不存在的大学", 
        "普通本科院校", "地方学院"
    ]
    
    for university in tier_4_universities:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == "Tier 4", f"{university} 应该是 Tier 4，但得到 {tier}"
        assert 60 <= score <= 74, f"{university} 分数应该在60-74之间，但得到 {score}"
    
    print("✅ Tier 4 测试通过\n")

def test_fuzzy_matching():
    """测试模糊匹配功能"""
    print("=== 测试模糊匹配功能 ===")
    service = UniversityScoringService()
    
    # 测试常见别名
    test_cases = [
        ("北大", "Tier 0"),
        ("清华", "Tier 0"),
        ("复旦", "Tier 1"),
        ("交大", "Tier 1"),
        ("浙大", "Tier 1"),
        ("山大", "Tier 2"),
        ("华科", "Tier 2"),
        ("武大", "Tier 2")
    ]
    
    for university, expected_tier in test_cases:
        score, tier = service.get_university_score_and_tier(university)
        print(f"{university}: {tier} (分数: {score})")
        assert tier == expected_tier, f"{university} 应该是 {expected_tier}，但得到 {tier}"
    
    print("✅ 模糊匹配测试通过\n")

def test_edge_cases():
    """测试边界情况"""
    print("=== 测试边界情况 ===")
    service = UniversityScoringService()
    
    # 测试空字符串和None
    test_cases = [
        ("", "Tier 4"),
        ("   ", "Tier 4"),
        (None, "Tier 4")
    ]
    
    for university, expected_tier in test_cases:
        score, tier = service.get_university_score_and_tier(university)
        print(f"'{university}': {tier} (分数: {score})")
        assert tier == expected_tier, f"'{university}' 应该是 {expected_tier}，但得到 {tier}"
    
    print("✅ 边界情况测试通过\n")

def test_score_consistency():
    """测试分数一致性"""
    print("=== 测试分数一致性 ===")
    service = UniversityScoringService()
    
    # 同一层级的大学应该得到相同的分数
    tier_0_score = None
    for university in ["清华大学", "北京大学"]:
        score, tier = service.get_university_score_and_tier(university)
        if tier_0_score is None:
            tier_0_score = score
        else:
            assert score == tier_0_score, f"Tier 0 院校分数不一致: {score} vs {tier_0_score}"
    
    print(f"Tier 0 统一分数: {tier_0_score}")
    
    # 测试其他层级
    tier_scores = {}
    test_universities = {
        "Tier 1": ["复旦大学", "南京大学"],
        "Tier 2": ["山东大学", "武汉大学"],
        "Tier 3": ["福州大学", "北京交通大学"],
        "Tier 4": ["不存在的大学", "另一个不存在的大学"]
    }
    
    for tier, universities in test_universities.items():
        tier_score = None
        for university in universities:
            score, actual_tier = service.get_university_score_and_tier(university)
            assert actual_tier == tier, f"{university} 层级不匹配"
            if tier_score is None:
                tier_score = score
            else:
                assert score == tier_score, f"{tier} 院校分数不一致: {score} vs {tier_score}"
        tier_scores[tier] = tier_score
        print(f"{tier} 统一分数: {tier_score}")
    
    print("✅ 分数一致性测试通过\n")

def run_all_tests():
    """运行所有测试"""
    print("开始运行院校评分系统测试...\n")
    
    try:
        test_tier_0_universities()
        test_tier_1_universities()
        test_tier_2_universities()
        test_tier_3_universities()
        test_tier_4_universities()
        test_fuzzy_matching()
        test_edge_cases()
        test_score_consistency()
        
        print("🎉 所有测试通过！院校评分系统工作正常。")
        print("\n验收标准检查:")
        print("✅ 山东大学被正确分级为 Tier 2")
        print("✅ 清华大学被正确分级为 Tier 0")
        print("✅ 福州大学被正确分级为 Tier 3")
        print("✅ 未知院校被正确分级为 Tier 4")
        print("✅ 分数范围符合要求")
        
    except AssertionError as e:
        print(f"❌ 测试失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 测试出错: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)