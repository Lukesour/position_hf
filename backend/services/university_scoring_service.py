import json
import logging
from typing import Dict, Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class UniversityScoringService:
    """
    院校评分服务 - 基于手动维护的分级列表进行院校评分和分级
    """
    
    def __init__(self):
        self.tier_data = self._load_tier_data()
        self.university_to_tier_map = self._build_university_map()
        logger.info("University scoring service initialized with manual tier data")
    
    def _load_tier_data(self) -> Dict:
        """加载院校分级数据"""
        try:
            config_path = Path(__file__).parent.parent / "config" / "university_tiers.json"
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load university tier data: {str(e)}")
            # 返回默认的空数据结构
            return {
                "tier_definitions": {},
                "university_tiers": {}
            }
    
    def _build_university_map(self) -> Dict[str, str]:
        """构建大学名称到层级的映射"""
        university_map = {}
        for tier, universities in self.tier_data.get("university_tiers", {}).items():
            for university in universities:
                university_map[university] = tier
        return university_map
    
    def get_university_score_and_tier(self, university_name: str) -> Tuple[float, str]:
        """
        获取大学的评分和层级
        
        Args:
            university_name: 大学名称
            
        Returns:
            Tuple[float, str]: (评分, 层级)
        """
        if not university_name:
            return self._get_default_score_and_tier()
        
        # 清理大学名称（去除空格等）
        cleaned_name = university_name.strip()
        
        # 查找精确匹配
        tier = self.university_to_tier_map.get(cleaned_name)
        
        if tier:
            score = self.tier_data["tier_definitions"][tier]["fixed_score"]
            logger.debug(f"Found university '{cleaned_name}' in {tier} with score {score}")
            return score, tier
        
        # 如果没有找到，尝试模糊匹配
        tier = self._fuzzy_match_university(cleaned_name)
        if tier:
            score = self.tier_data["tier_definitions"][tier]["fixed_score"]
            logger.debug(f"Fuzzy matched university '{cleaned_name}' to {tier} with score {score}")
            return score, tier
        
        # 如果都没找到，归为Tier 4
        score, tier = self._get_default_score_and_tier()
        logger.debug(f"University '{cleaned_name}' not found, assigned to {tier} with score {score}")
        return score, tier
    
    def _fuzzy_match_university(self, university_name: str) -> Optional[str]:
        """
        模糊匹配大学名称
        处理一些常见的名称变体，如"北京大学"和"北大"
        """
        # 常见的大学名称别名映射
        aliases = {
            "北大": "北京大学",
            "清华": "清华大学",
            "复旦": "复旦大学",
            "交大": "上海交通大学",
            "浙大": "浙江大学",
            "南大": "南京大学",
            "中科大": "中国科学技术大学",
            "哈工大": "哈尔滨工业大学",
            "西交大": "西安交通大学",
            "人大": "中国人民大学",
            "北航": "北京航空航天大学",
            "北理工": "北京理工大学",
            "同济": "同济大学",
            "华科": "华中科技大学",
            "武大": "武汉大学",
            "中大": "中山大学",
            "川大": "四川大学",
            "山大": "山东大学"
        }
        
        # 检查别名
        if university_name in aliases:
            full_name = aliases[university_name]
            return self.university_to_tier_map.get(full_name)
        
        # 检查是否包含关键词
        for full_name, tier in self.university_to_tier_map.items():
            if university_name in full_name or full_name in university_name:
                # 避免过度匹配，只匹配长度相近的
                if abs(len(university_name) - len(full_name)) <= 3:
                    return tier
        
        return None
    
    def _get_default_score_and_tier(self) -> Tuple[float, str]:
        """获取默认的评分和层级（Tier 4）"""
        tier = "Tier 4"
        score = self.tier_data["tier_definitions"][tier]["fixed_score"]
        return score, tier
    
    def get_tier_info(self, tier: str) -> Dict:
        """获取层级信息"""
        return self.tier_data["tier_definitions"].get(tier, {})
    
    def get_all_universities_in_tier(self, tier: str) -> list:
        """获取指定层级的所有大学"""
        return self.tier_data["university_tiers"].get(tier, [])
    
    def convert_old_tier_to_new_tier(self, old_tier: str) -> str:
        """
        将旧的层级系统转换为新的层级系统
        用于兼容现有数据
        """
        # 旧系统到新系统的映射
        tier_mapping = {
            "C9": "Tier 1",  # C9大学大部分在Tier 1，少数在Tier 0
            "985": "Tier 2", # 985大学大部分在Tier 2，少数在Tier 1
            "211": "Tier 3", # 211大学在Tier 3
            "普通本科": "Tier 4",
            "未知": "Tier 4"
        }
        
        return tier_mapping.get(old_tier, "Tier 4")
    
    def get_tier_score_for_similarity(self, tier: str) -> float:
        """
        为相似度计算获取层级分数
        返回0-1之间的分数，用于相似度计算
        """
        tier_scores = {
            "Tier 0": 1.0,
            "Tier 1": 0.8,
            "Tier 2": 0.6,
            "Tier 3": 0.4,
            "Tier 4": 0.2
        }
        return tier_scores.get(tier, 0.2)