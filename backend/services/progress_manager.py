import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Optional, Any
from fastapi import WebSocket
from enum import Enum

logger = logging.getLogger(__name__)

class ProgressStep(Enum):
    """分析步骤枚举"""
    START = "start"
    FIND_SIMILAR_CASES = "find_similar_cases"
    COMPETITIVENESS_ANALYSIS = "competitiveness_analysis"
    SCHOOL_RECOMMENDATIONS = "school_recommendations"
    CASE_ANALYSIS = "case_analysis"
    BACKGROUND_IMPROVEMENT = "background_improvement"
    RADAR_CALCULATION = "radar_calculation"
    COMPLETE = "complete"

class ProgressEvent:
    """进度事件类"""
    def __init__(
        self,
        step_name: str,
        progress_percentage: int,
        status_message: str,
        extra_data: Optional[Dict[str, Any]] = None
    ):
        self.step_name = step_name
        self.progress_percentage = progress_percentage
        self.status_message = status_message
        self.timestamp = datetime.now().isoformat()
        self.extra_data = extra_data or {}

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "step_name": self.step_name,
            "progress_percentage": self.progress_percentage,
            "status_message": self.status_message,
            "timestamp": self.timestamp,
            "extra_data": self.extra_data
        }

class ProgressManager:
    """进度管理器"""
    
    def __init__(self):
        # 存储每个会话的WebSocket连接
        self.connections: Dict[str, WebSocket] = {}
        # 存储每个会话的当前进度
        self.session_progress: Dict[str, int] = {}
        
        # 定义各步骤的进度权重
        self.step_weights = {
            ProgressStep.START: 0,
            ProgressStep.FIND_SIMILAR_CASES: 5,
            ProgressStep.COMPETITIVENESS_ANALYSIS: 15,
            ProgressStep.SCHOOL_RECOMMENDATIONS: 30,
            ProgressStep.CASE_ANALYSIS: 80,  # 40-80%之间会动态更新
            ProgressStep.BACKGROUND_IMPROVEMENT: 90,
            ProgressStep.RADAR_CALCULATION: 95,
            ProgressStep.COMPLETE: 100
        }
        
        # 步骤对应的中文描述
        self.step_descriptions = {
            ProgressStep.START: "开始分析",
            ProgressStep.FIND_SIMILAR_CASES: "正在查找相似案例...",
            ProgressStep.COMPETITIVENESS_ANALYSIS: "正在分析竞争力...",
            ProgressStep.SCHOOL_RECOMMENDATIONS: "正在生成学校推荐...",
            ProgressStep.CASE_ANALYSIS: "正在分析相似案例...",
            ProgressStep.BACKGROUND_IMPROVEMENT: "正在生成背景改进建议...",
            ProgressStep.RADAR_CALCULATION: "正在计算能力雷达图...",
            ProgressStep.COMPLETE: "分析完成！"
        }

    async def register_session(self, session_id: str, websocket: WebSocket):
        """注册新的会话连接"""
        try:
            await websocket.accept()
            self.connections[session_id] = websocket
            self.session_progress[session_id] = 0
            logger.info(f"WebSocket connection registered for session: {session_id}")
            
            # 发送初始连接确认
            await self.send_progress(
                session_id,
                ProgressStep.START,
                extra_data={"message": "连接已建立，准备开始分析"}
            )
        except Exception as e:
            logger.error(f"Failed to register session {session_id}: {str(e)}")

    async def unregister_session(self, session_id: str):
        """注销会话连接"""
        if session_id in self.connections:
            try:
                await self.connections[session_id].close()
            except:
                pass
            del self.connections[session_id]
            
        if session_id in self.session_progress:
            del self.session_progress[session_id]
            
        logger.info(f"Session {session_id} unregistered")

    async def send_progress(
        self,
        session_id: str,
        step: ProgressStep,
        custom_message: Optional[str] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ):
        """发送进度更新"""
        if session_id not in self.connections:
            logger.warning(f"No WebSocket connection found for session: {session_id}")
            return

        try:
            progress_percentage = self.step_weights[step]
            status_message = custom_message or self.step_descriptions[step]
            
            # 更新会话进度
            self.session_progress[session_id] = progress_percentage
            
            # 创建进度事件
            event = ProgressEvent(
                step_name=step.value,
                progress_percentage=progress_percentage,
                status_message=status_message,
                extra_data=extra_data
            )
            
            # 发送到WebSocket
            websocket = self.connections[session_id]
            await websocket.send_text(json.dumps(event.to_dict()))
            
            logger.info(f"Progress sent to {session_id}: {progress_percentage}% - {status_message}")
            
        except Exception as e:
            logger.error(f"Failed to send progress to {session_id}: {str(e)}")
            # 连接可能已断开，清理连接
            await self.unregister_session(session_id)

    async def send_case_analysis_progress(
        self,
        session_id: str,
        current_case: int,
        total_cases: int
    ):
        """发送案例分析的详细进度"""
        if total_cases == 0:
            return
            
        # 案例分析在50%-80%之间
        base_progress = 50
        case_progress_range = 30
        case_progress = base_progress + (current_case / total_cases) * case_progress_range
        
        custom_message = f"正在分析相似案例 ({current_case}/{total_cases})..."
        extra_data = {
            "current_case": current_case,
            "total_cases": total_cases,
            "case_progress": round(case_progress, 1)
        }
        
        # 创建自定义进度事件
        if session_id not in self.connections:
            return
            
        try:
            event = ProgressEvent(
                step_name=ProgressStep.CASE_ANALYSIS.value,
                progress_percentage=int(case_progress),
                status_message=custom_message,
                extra_data=extra_data
            )
            
            websocket = self.connections[session_id]
            await websocket.send_text(json.dumps(event.to_dict()))
            
            logger.info(f"Case analysis progress sent to {session_id}: {case_progress}% - {custom_message}")
            
        except Exception as e:
            logger.error(f"Failed to send case analysis progress to {session_id}: {str(e)}")
            await self.unregister_session(session_id)

    def get_session_progress(self, session_id: str) -> int:
        """获取会话当前进度"""
        return self.session_progress.get(session_id, 0)

    def is_session_connected(self, session_id: str) -> bool:
        """检查会话是否连接"""
        return session_id in self.connections

# 全局进度管理器实例
progress_manager = ProgressManager()
