import axios from 'axios';

// API基础配置 - 自动推断同源
const getBaseURL = () => {
  if (typeof window !== 'undefined') {
    return `${window.location.origin}`;
  }
  return process.env.REACT_APP_API_URL || 'http://localhost:8000';
};

const API_BASE_URL = getBaseURL();

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000, // 5分钟超时，因为AI分析需要时间
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    console.log('API Request:', config.method?.toUpperCase(), config.url);
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    console.log('API Response:', response.status, response.config.url);
    return response;
  },
  (error) => {
    console.error('API Error:', error.response?.status, error.response?.data);
    return Promise.reject(error);
  }
);

// 用户背景数据类型
export interface UserBackground {
  undergraduate_university: string;
  undergraduate_major: string;
  gpa: number;
  gpa_scale: string;
  graduation_year: number;
  language_test_type?: string;
  language_total_score?: number;
  language_reading?: number;
  language_listening?: number;
  language_speaking?: number;
  language_writing?: number;
  gre_total?: number;
  gre_verbal?: number;
  gre_quantitative?: number;
  gre_writing?: number;
  gmat_total?: number;
  target_countries: string[];
  target_majors: string[];
  target_degree_type: string;
  research_experiences?: Array<{
    name: string;
    role?: string;
    description: string;
  }>;
  internship_experiences?: Array<{
    company: string;
    position: string;
    description: string;
  }>;
  other_experiences?: Array<{
    name: string;
    description: string;
  }>;
}

// 分析报告数据类型
export interface CompetitivenessAnalysis {
  strengths: string;
  weaknesses: string;
  summary: string;
}

export interface SupportingCase {
  case_id: string;
  similarity_score: number;
  key_similarities: string;
}

export interface SchoolRecommendation {
  university: string;
  program: string;
  reason: string;
  supporting_cases: SupportingCase[];
}

export interface SchoolRecommendations {
  recommendations: SchoolRecommendation[];
  analysis_summary: string;
}

export interface CaseComparison {
  gpa: string;
  university: string;
  experience: string;
}

export interface CaseAnalysis {
  case_id: number;
  admitted_university: string;
  admitted_program: string;
  gpa: string;
  language_score: string;
  language_test_type?: string; // 语言考试类型 (TOEFL/IELTS)
  key_experiences?: string; // 主要经历摘要
  undergraduate_info: string;
  comparison: CaseComparison;
  success_factors: string;
  takeaways: string;
}

export interface ActionPlan {
  timeframe: string;
  action: string;
  goal: string;
}

export interface BackgroundImprovement {
  action_plan: ActionPlan[];
  strategy_summary: string;
}

export interface AnalysisReport {
  competitiveness: CompetitivenessAnalysis;
  school_recommendations: SchoolRecommendations;
  similar_cases: CaseAnalysis[];
  background_improvement: BackgroundImprovement | null;
  radar_scores: number[]; // 雷达图五项能力得分: [学术能力, 语言能力, 科研背景, 实习背景, 院校背景]
  session_id?: string; // 会话ID，用于WebSocket连接
}

// 进度事件接口
export interface ProgressEvent {
  step_name: string;
  progress_percentage: number;
  status_message: string;
  timestamp: string;
  extra_data?: {
    [key: string]: any;
  };
}

// WebSocket服务类
export class WebSocketService {
  private ws: WebSocket | null = null;
  private sessionId: string | null = null;
  private onProgressCallback: ((event: ProgressEvent) => void) | null = null;
  private onErrorCallback: ((error: Event) => void) | undefined = undefined;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 3;
  private reconnectDelay = 2000;

  // 动态生成 WebSocket URL
  private getWsUrl(sessionId: string): string {
    if (typeof window !== 'undefined') {
      const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const host = window.location.host; // 同源
      return `${scheme}://${host}/ws/analysis/${sessionId}`;
    }
    return `ws://localhost:8000/ws/analysis/${sessionId}`;
  }

  connect(sessionId: string, onProgress: (event: ProgressEvent) => void, onError?: (error: Event) => void) {
    this.sessionId = sessionId;
    this.onProgressCallback = onProgress;
    this.onErrorCallback = onError;
    
    const wsUrl = this.getWsUrl(sessionId);
    
    try {
      this.ws = new WebSocket(wsUrl);
      
      this.ws.onopen = () => {
        console.log('WebSocket connected for session:', sessionId);
        this.reconnectAttempts = 0;
        
        // 发送心跳
        this.startHeartbeat();
      };
      
      this.ws.onmessage = (event) => {
        try {
          const progressEvent: ProgressEvent = JSON.parse(event.data);
          console.log('Progress received:', progressEvent);
          
          if (this.onProgressCallback) {
            this.onProgressCallback(progressEvent);
          }
        } catch (error) {
          console.error('Failed to parse progress event:', error);
        }
      };
      
      this.ws.onclose = (event) => {
        console.log('WebSocket closed:', event.code, event.reason);
        this.handleReconnect();
      };
      
      this.ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        if (this.onErrorCallback) {
          this.onErrorCallback(error);
        }
      };
      
    } catch (error) {
      console.error('Failed to create WebSocket connection:', error);
      if (this.onErrorCallback) {
        this.onErrorCallback(error as Event);
      }
    }
  }

  private startHeartbeat() {
    // 每30秒发送一次心跳
    const heartbeatInterval = setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send('ping');
      } else {
        clearInterval(heartbeatInterval);
      }
    }, 30000);
  }

  private handleReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts && this.sessionId) {
      this.reconnectAttempts++;
      console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
      
      setTimeout(() => {
        if (this.sessionId && this.onProgressCallback) {
          this.connect(this.sessionId, this.onProgressCallback, this.onErrorCallback || undefined);
        }
      }, this.reconnectDelay);
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.sessionId = null;
    this.onProgressCallback = null;
    this.onErrorCallback = undefined;
    this.reconnectAttempts = 0;
  }

  isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }
}

// API方法
export const apiService = {
  // 健康检查
  async healthCheck() {
    const response = await apiClient.get('/health');
    return response.data;
  },

  // 获取系统统计信息
  async getStats() {
    const response = await apiClient.get('/api/stats');
    return response.data;
  },

  // 获取院校列表
  async getUniversities() {
    const response = await apiClient.get('/api/universities');
    return response.data;
  },

  // 获取专业列表
  async getMajors() {
    const response = await apiClient.get('/api/majors');
    return response.data;
  },

  // 开始分析会话
  async startAnalysis(): Promise<{ session_id: string }> {
    const response = await apiClient.post('/api/start-analysis');
    return response.data as { session_id: string };
  },

  // 分析用户背景
  async analyzeUserBackground(sessionId: string, userBackground: UserBackground): Promise<AnalysisReport> {
    const response = await apiClient.post(`/api/analyze/${sessionId}`, userBackground);
    return response.data as AnalysisReport;
  },

  // 获取案例详情
  async getCaseDetails(caseId: number) {
    const response = await apiClient.get(`/api/cases/${caseId}`);
    return response.data;
  },

  // 刷新数据
  async refreshData() {
    const response = await apiClient.post('/api/refresh-data');
    return response.data;
  },
};

export default apiService;