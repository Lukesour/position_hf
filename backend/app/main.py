import sys
from pathlib import Path
# Add backend directory to Python path for imports
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import logging
import json
import uuid
from contextlib import asynccontextmanager
from models.schemas import UserBackground, AnalysisReport
from services.analysis_service import AnalysisService
from services.progress_manager import progress_manager
from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global analysis service instance
analysis_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global analysis_service
    logger.info("Starting up application...")
    try:
        analysis_service = AnalysisService()
        logger.info("Analysis service initialized successfully")
    except Exception as e:
        logger.warning(f"Failed to initialize analysis service: {e}")
        analysis_service = None
    logger.info("Application startup completed")
    yield
    # Shutdown
    logger.info("Shutting down application...")

app = FastAPI(
    title="留学定位与选校规划系统",
    description="基于AI和大数据的个性化留学申请分析平台",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files from frontend build
try:
    frontend_build_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "build"
    if frontend_build_path.exists():
        # Mount static files to /static path
        app.mount("/static", StaticFiles(directory=str(frontend_build_path / "static")), name="static")
        logger.info(f"Static files mounted from: {frontend_build_path}")
    else:
        logger.warning(f"Frontend build directory not found: {frontend_build_path}")
except Exception as e:
    logger.error(f"Failed to mount static files: {e}")



@app.websocket("/ws/analysis/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket端点用于实时进度推送"""
    try:
        await progress_manager.register_session(session_id, websocket)
        
        # 保持连接活跃
        while True:
            try:
                # 等待客户端消息（心跳检测）
                await websocket.receive_text()
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error for session {session_id}: {str(e)}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket connection error for session {session_id}: {str(e)}")
    finally:
        await progress_manager.unregister_session(session_id)

# Serve index.html for root path
@app.get("/")
async def serve_index():
    """Serve the main React app"""
    try:
        frontend_build_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "build"
        index_path = frontend_build_path / "index.html"
        if index_path.exists():
            with open(index_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return HTMLResponse(content=content)
        else:
            raise HTTPException(status_code=404, detail="Frontend not built")
    except Exception as e:
        logger.error(f"Failed to serve index.html: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")



@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        # Basic health check without loading data
        return {
            "status": "healthy",
            "database": "configured" if analysis_service else "mock_mode",
            "cases_loaded": "lazy_loading",
            "gemini_api": "configured" if settings.GEMINI_API_KEY else "not_configured"
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.post("/api/start-analysis")
async def start_analysis():
    """
    Start analysis session and return session ID
    """
    try:
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        logger.info(f"Generated session ID for new analysis: {session_id}")
        
        return {"session_id": session_id}
        
    except Exception as e:
        logger.error(f"Error starting analysis session: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="无法创建分析会话"
        )

@app.post("/api/analyze/{session_id}", response_model=AnalysisReport)
async def analyze_user_background(session_id: str, user_background: UserBackground):
    """
    Analyze user background and generate comprehensive report
    """
    try:
        logger.info(f"Received analysis request for session {session_id} from {user_background.undergraduate_university}")
        
        # Validate input
        if not user_background.undergraduate_university or not user_background.undergraduate_major:
            raise HTTPException(
                status_code=400,
                detail="本科院校和专业信息是必填项"
            )
        
        if not user_background.target_countries or not user_background.target_majors:
            raise HTTPException(
                status_code=400,
                detail="目标国家和专业信息是必填项"
            )
        
        # Check if analysis service is available
        if not analysis_service:
            logger.error("Analysis service is not available")
            raise HTTPException(
                status_code=503,
                detail="非常抱歉，因网络问题，大模型无法连接，请联系客服获得免费择校定位与规划"
            )
        
        # Call analysis service with session ID
        logger.info("Calling analysis service...")
        report = await analysis_service.generate_analysis_report(user_background, session_id)
        
        if not report:
            logger.error("Analysis service returned None")
            raise HTTPException(
                status_code=503,
                detail="非常抱歉，因网络问题，大模型无法连接，请联系客服获得免费择校定位与规划"
            )
        
        logger.info(f"Analysis completed successfully, similar_cases count: {len(report.similar_cases)}")
        
        # Add session_id to response for frontend reference
        response_data = report.dict()
        response_data["session_id"] = session_id
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in analyze endpoint: {str(e)}")
        error_msg = str(e).lower()
        
        # Check if it's a network/connection error
        if ("网络" in error_msg or "连接" in error_msg or "network" in error_msg or 
            "connection" in error_msg or "timeout" in error_msg or "quota" in error_msg or
            "rate limit" in error_msg or "429" in error_msg):
            raise HTTPException(
                status_code=503,
                detail="非常抱歉，因网络问题，大模型无法连接，请联系客服获得免费择校定位与规划"
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="分析报告生成失败，请稍后重试"
            )

@app.get("/api/cases/{case_id}")
async def get_case_details(case_id: int):
    """Get detailed information for a specific case"""
    try:
        if analysis_service:
            case_details = analysis_service.get_case_details([case_id])
            if case_details:
                return case_details[0]
        
        # Return mock case details
        return {
            "case_id": case_id,
            "admitted_university": "Stanford University",
            "admitted_program": "Computer Science",
            "gpa": "3.8",
            "language_score": "7.5",
            "language_test_type": "IELTS",
            "undergraduate_info": "清华大学 - 计算机科学与技术"
        }
        
    except Exception as e:
        logger.error(f"Error getting case details: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取案例详情失败: {str(e)}"
        )

@app.post("/api/refresh-data")
async def refresh_similarity_data(background_tasks: BackgroundTasks):
    """Refresh similarity matching data"""
    try:
        if analysis_service:
            background_tasks.add_task(analysis_service.refresh_similarity_data)
        return {"message": "数据刷新任务已启动"}
        
    except Exception as e:
        logger.error(f"Error refreshing data: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"数据刷新失败: {str(e)}"
        )

@app.get("/api/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        if analysis_service and analysis_service.similarity_matcher.cases_df is not None:
            cases_df = analysis_service.similarity_matcher.cases_df
            
            if not cases_df.empty:
                stats = {
                    "total_cases": len(cases_df),
                    "countries": cases_df['admitted_country'].value_counts().head(10).to_dict(),
                    "universities": cases_df['admitted_university'].value_counts().head(10).to_dict(),
                    "majors": cases_df['undergraduate_major_category'].value_counts().to_dict()
                }
                return stats
        
        # Return mock stats
        return {
            "total_cases": 1000,
            "countries": {"美国": 500, "英国": 300, "加拿大": 200},
            "universities": {"Stanford": 50, "MIT": 45, "UC Berkeley": 40},
            "majors": {"CS": 300, "EE": 200, "ME": 150}
        }
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取统计信息失败: {str(e)}"
        )

@app.get("/api/universities")
async def get_universities():
    """Get list of universities"""
    try:
        data_file = Path(__file__).parent.parent.parent / "data" / "frontend_data.json"
        
        if not data_file.exists():
            raise HTTPException(
                status_code=404,
                detail="院校数据文件不存在"
            )
        
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return {
            "universities": data.get("universities", []),
            "count": len(data.get("universities", []))
        }
        
    except Exception as e:
        logger.error(f"Error getting universities: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取院校列表失败: {str(e)}"
        )

@app.get("/api/majors")
async def get_majors():
    """Get list of majors"""
    try:
        data_file = Path(__file__).parent.parent.parent / "data" / "frontend_data.json"
        
        if not data_file.exists():
            raise HTTPException(
                status_code=404,
                detail="专业数据文件不存在"
            )
        
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return {
            "majors": data.get("majors", []),
            "majors_by_category": data.get("majors_by_category", {}),
            "count": len(data.get("majors", []))
        }
        
    except Exception as e:
        logger.error(f"Error getting majors: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取专业列表失败: {str(e)}"
        )

# SPA fallback - serve index.html for any unmatched route (must be last)
@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    """Serve index.html for SPA routing"""
    try:
        frontend_build_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "build"
        index_path = frontend_build_path / "index.html"
        if index_path.exists():
            with open(index_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return HTMLResponse(content=content)
        else:
            raise HTTPException(status_code=404, detail="Frontend not built")
    except Exception as e:
        logger.error(f"Failed to serve SPA fallback: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")