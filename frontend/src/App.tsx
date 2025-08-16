import React, { useState } from 'react';
import { ConfigProvider, message } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import UserForm from './components/UserForm';
import AnalysisReport from './components/AnalysisReport';
import ProgressDisplay from './components/ProgressDisplay';
import { apiService, UserBackground, AnalysisReport as AnalysisReportType, WebSocketService } from './services/api';
import './App.css';

function App() {
  const [currentStep, setCurrentStep] = useState<'form' | 'progress' | 'report'>('form');
  const [analysisReport, setAnalysisReport] = useState<AnalysisReportType | null>(null);
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [wsService] = useState(new WebSocketService());

  const handleFormSubmit = async (userBackground: UserBackground) => {
    setLoading(true);
    
    try {
      console.log('Submitting user background:', userBackground);
      
      // 1. 先获取session ID
      const sessionResponse = await apiService.startAnalysis();
      const newSessionId = sessionResponse.session_id;
      console.log('Generated session ID:', newSessionId);
      
      // 2. 设置session ID并切换到进度显示页面
      setSessionId(newSessionId);
      setCurrentStep('progress');
      setLoading(false);
      
      // 3. 等待一小段时间让WebSocket连接建立
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      // 4. 开始分析
      console.log('Starting analysis with session ID:', newSessionId);
      const report = await apiService.analyzeUserBackground(newSessionId, userBackground);
      
      console.log('Analysis report received:', report);
      setAnalysisReport(report);
      
      // 分析完成，但不立即跳转，让进度显示组件处理完成事件
      
    } catch (error: any) {
      console.error('Analysis failed:', error);
      
      let errorMessage = '分析失败，请稍后重试';
      
      // Check for specific network/connection error from backend
      if (error.response?.status === 503) {
        // Use the specific error message from backend for network issues
        errorMessage = error.response.data?.detail || '非常抱歉，因网络问题，大模型无法连接，请联系客服获得免费择校定位与规划';
      } else if (error.response?.data?.detail) {
        errorMessage = error.response.data.detail;
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      message.error(errorMessage);
      setCurrentStep('form'); // 回到表单页面
      setLoading(false);
      setSessionId(null);
    }
  };

  const handleProgressComplete = () => {
    // 进度完成后跳转到结果页面
    setCurrentStep('report');
    message.success('分析完成！');
  };

  const handleProgressError = (error: string) => {
    // 进度显示出错时的处理
    console.warn('Progress display error:', error);
    // 可以选择继续等待或回退到简单模式
  };

  const handleBackToForm = () => {
    setCurrentStep('form');
    setAnalysisReport(null);
    setSessionId(null);
    wsService.disconnect();
  };

  return (
    <ConfigProvider locale={zhCN}>
      <div className="App">
        {currentStep === 'form' && (
          <UserForm onSubmit={handleFormSubmit} loading={loading} />
        )}
        
        {currentStep === 'progress' && (
          <ProgressDisplay 
            sessionId={sessionId}
            onComplete={handleProgressComplete}
            onError={handleProgressError}
          />
        )}
        
        {currentStep === 'report' && analysisReport && (
          <AnalysisReport report={analysisReport} onBack={handleBackToForm} />
        )}
      </div>
    </ConfigProvider>
  );
}

export default App;
