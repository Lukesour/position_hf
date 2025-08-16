import logging
from typing import List, Dict, Optional
from models.schemas import UserBackground, AnalysisReport
from services.similarity_matcher import SimilarityMatcher
from services.gemini_service import GeminiService
from services.radar_scoring_service import RadarScoringService
from services.progress_manager import progress_manager, ProgressStep

logger = logging.getLogger(__name__)

class AnalysisService:
    def __init__(self):
        self.similarity_matcher = SimilarityMatcher()
        self.gemini_service = GeminiService()
        self.radar_scoring_service = RadarScoringService()
        
        logger.info("Initializing Analysis Service with Gemini API")
    

    
    async def generate_analysis_report(self, user_background: UserBackground, session_id: Optional[str] = None) -> Optional[AnalysisReport]:
        """Generate complete analysis report for user with progress tracking"""
        try:
            logger.info("Starting analysis report generation")
            
            # Send start progress
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.START)
            
            # Step 1: Find similar cases
            logger.info("Finding similar cases...")
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.FIND_SIMILAR_CASES)
            
            similar_cases = self.similarity_matcher.find_similar_cases(user_background, top_n=150)
            
            if not similar_cases:
                logger.warning("No similar cases found")
                return None
            
            logger.info(f"Found {len(similar_cases)} similar cases")
            
            # Update progress with found cases count
            if session_id:
                await progress_manager.send_progress(
                    session_id, 
                    ProgressStep.FIND_SIMILAR_CASES,
                    custom_message=f"已找到{len(similar_cases)}个相似案例，正在分析竞争力...",
                    extra_data={"similar_cases_count": len(similar_cases)}
                )
            
            # Step 2: Call Gemini API for analysis
            logger.info("Calling Gemini API for analysis...")
            
            # Task 1: Competitiveness analysis
            logger.info("Analyzing competitiveness...")
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.COMPETITIVENESS_ANALYSIS)
            
            competitiveness = self.gemini_service.analyze_competitiveness(user_background)
            if not competitiveness:
                logger.error("Failed to get competitiveness analysis")
                raise Exception("无法获取竞争力分析，请检查网络连接")
            
            # Task 2: School recommendations
            logger.info("Generating school recommendations...")
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.SCHOOL_RECOMMENDATIONS)
            
            school_recommendations = self.gemini_service.generate_school_recommendations(user_background, similar_cases)
            if not school_recommendations:
                logger.error("Failed to get school recommendations")
                raise Exception("无法获取学校推荐，请检查网络连接")
            
            # Task 3: Case analyses (处理前10个案例)
            logger.info("Analyzing similar cases...")
            case_analyses = []
            total_cases = min(10, len(similar_cases))
            
            for i, case in enumerate(similar_cases[:total_cases]):
                case_data = case.get('case_data', {})
                try:
                    # Send case analysis progress
                    if session_id:
                        await progress_manager.send_case_analysis_progress(session_id, i + 1, total_cases)
                    
                    result = self.gemini_service.analyze_single_case(user_background, case_data)
                    if result:
                        case_analyses.append(result)
                        logger.info(f"Completed case analysis {i+1}")
                except Exception as e:
                    logger.warning(f"Case analysis {i+1} failed: {str(e)}")
                    # 继续处理其他案例，不因单个案例失败而中断
                    continue
            
            # Step 4: Generate background improvement suggestions
            logger.info("Generating background improvement suggestions...")
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.BACKGROUND_IMPROVEMENT)
            
            background_improvement = None
            if competitiveness and competitiveness.weaknesses:
                try:
                    background_improvement = self.gemini_service.generate_background_improvement(
                        user_background, competitiveness.weaknesses
                    )
                except Exception as e:
                    logger.warning(f"Background improvement generation failed: {str(e)}")
                    # 背景改进建议失败不影响整体报告
            
            # Step 5: Calculate radar scores
            logger.info("Calculating radar scores...")
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.RADAR_CALCULATION)
            
            radar_scores = self.radar_scoring_service.calculate_radar_scores(user_background)
            logger.info(f"Radar scores calculated: {radar_scores}")
            
            # Step 6: Assemble final report
            report = AnalysisReport(
                competitiveness=competitiveness,
                school_recommendations=school_recommendations,
                similar_cases=case_analyses,
                background_improvement=background_improvement,
                radar_scores=radar_scores
            )
            
            # Send completion progress
            if session_id:
                await progress_manager.send_progress(session_id, ProgressStep.COMPLETE)
            
            logger.info("Analysis report generation completed successfully")
            return report
            
        except Exception as e:
            logger.error(f"Error generating analysis report: {str(e)}")
            # 重新抛出异常，让上层处理
            raise e
    
    def get_case_details(self, case_ids: List[int]) -> List[Dict]:
        """Get detailed information for specific cases"""
        return self.similarity_matcher.get_case_details(case_ids)
    
    def refresh_similarity_data(self):
        """Refresh similarity matching data"""
        logger.info("Refreshing similarity matching data...")
        self.similarity_matcher._load_cases()
        logger.info("Similarity matching data refreshed")