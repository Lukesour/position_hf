#!/usr/bin/env python3
"""
演示新的院校评分系统
展示关键院校的分级和评分结果
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.university_scoring_service import UniversityScoringService

def main():
    print("🎓 院校定位产品 - 新评分系统演示")
    print("=" * 50)
    
    service = UniversityScoringService()
    
    # 验收标准中的关键测试案例
    test_cases = [
        ("山东大学", "应该是Tier 2，解决了之前被错误分类为'双非院校'的问题"),
        ("清华大学", "顶尖院校，应该是Tier 0"),
        ("福州大学", "211院校，应该是Tier 3"),
        ("福建工程学院", "普通本科，应该是Tier 4"),
        ("北京大学", "顶尖院校，应该是Tier 0"),
        ("复旦大学", "一流院校，应该是Tier 1"),
        ("武汉大学", "优秀院校，应该是Tier 2"),
        ("北京交通大学", "211院校，应该是Tier 3"),
        ("不存在的大学", "未知院校，应该是Tier 4")
    ]
    
    print("\n📊 院校评分结果:")
    print("-" * 70)
    print(f"{'院校名称':<20} {'层级':<10} {'分数':<8} {'说明'}")
    print("-" * 70)
    
    for university, description in test_cases:
        score, tier = service.get_university_score_and_tier(university)
        tier_info = service.get_tier_info(tier)
        score_range = f"{tier_info.get('score_range', [0, 0])[0]}-{tier_info.get('score_range', [0, 0])[1]}"
        
        print(f"{university:<20} {tier:<10} {score:<8} (范围: {score_range})")
    
    print("-" * 70)
    
    # 展示层级定义
    print("\n📋 层级定义:")
    print("-" * 50)
    
    tier_definitions = service.tier_data.get("tier_definitions", {})
    for tier, info in tier_definitions.items():
        score_range = f"{info['score_range'][0]}-{info['score_range'][1]}"
        description = info.get('description', '')
        print(f"{tier}: {description} (分数范围: {score_range})")
    
    # 展示一些统计信息
    print("\n📈 统计信息:")
    print("-" * 30)
    
    university_tiers = service.tier_data.get("university_tiers", {})
    for tier, universities in university_tiers.items():
        print(f"{tier}: {len(universities)} 所院校")
    
    print(f"\n总计: {sum(len(unis) for unis in university_tiers.values())} 所院校已分级")
    
    print("\n✅ 验收标准检查:")
    print("-" * 30)
    
    # 验证关键需求
    shandong_score, shandong_tier = service.get_university_score_and_tier("山东大学")
    tsinghua_score, tsinghua_tier = service.get_university_score_and_tier("清华大学")
    fuzhou_score, fuzhou_tier = service.get_university_score_and_tier("福州大学")
    unknown_score, unknown_tier = service.get_university_score_and_tier("福建工程学院")
    
    checks = [
        (shandong_tier == "Tier 2" and 85 <= shandong_score <= 94, 
         f"山东大学: {shandong_tier} ({shandong_score}分) - 应为Tier 2, 85-94分"),
        (tsinghua_tier == "Tier 0" and 99 <= tsinghua_score <= 100,
         f"清华大学: {tsinghua_tier} ({tsinghua_score}分) - 应为Tier 0, 99-100分"),
        (fuzhou_tier == "Tier 3" and 75 <= fuzhou_score <= 84,
         f"福州大学: {fuzhou_tier} ({fuzhou_score}分) - 应为Tier 3, 75-84分"),
        (unknown_tier == "Tier 4" and 60 <= unknown_score <= 74,
         f"福建工程学院: {unknown_tier} ({unknown_score}分) - 应为Tier 4, 60-74分")
    ]
    
    all_passed = True
    for passed, message in checks:
        status = "✅" if passed else "❌"
        print(f"{status} {message}")
        if not passed:
            all_passed = False
    
    if all_passed:
        print(f"\n🎉 所有验收标准均已满足！新的院校评分系统已成功实现。")
        print("\n🔧 技术实现总结:")
        print("- 创建了手动维护的院校分级数据文件")
        print("- 实现了新的院校评分服务")
        print("- 更新了相似度匹配器的层级逻辑")
        print("- 更新了ETL处理器的院校映射")
        print("- 保持了API接口的向后兼容性")
        print("- 支持模糊匹配和别名识别")
    else:
        print(f"\n❌ 部分验收标准未满足，需要进一步调整。")

if __name__ == "__main__":
    main()