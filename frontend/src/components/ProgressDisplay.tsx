import React, { useState, useEffect, useCallback } from 'react';
import { Progress, Card, List, Typography, Space, Alert } from 'antd';
import { CheckCircleOutlined, LoadingOutlined, ClockCircleOutlined } from '@ant-design/icons';
import { WebSocketService, ProgressEvent } from '../services/api';

const { Title, Text } = Typography;

interface ProgressDisplayProps {
  sessionId: string | null;
  onComplete?: () => void;
  onError?: (error: string) => void;
}

interface StepInfo {
  key: string;
  title: string;
  status: 'pending' | 'in_progress' | 'completed';
  message?: string;
  extraData?: any;
}

const ProgressDisplay: React.FC<ProgressDisplayProps> = ({ sessionId, onComplete, onError }) => {
  const [progress, setProgress] = useState(0);
  const [currentMessage, setCurrentMessage] = useState('准备开始分析...');
  const [steps, setSteps] = useState<StepInfo[]>([
    { key: 'start', title: '开始分析', status: 'pending' },
    { key: 'find_similar_cases', title: '查找相似案例', status: 'pending' },
    { key: 'competitiveness_analysis', title: '分析竞争力', status: 'pending' },
    { key: 'school_recommendations', title: '生成学校推荐', status: 'pending' },
    { key: 'case_analysis', title: '分析相似案例', status: 'pending' },
    { key: 'background_improvement', title: '生成背景改进建议', status: 'pending' },
    { key: 'radar_calculation', title: '计算能力雷达图', status: 'pending' },
    { key: 'complete', title: '分析完成', status: 'pending' },
  ]);
  const [wsService] = useState(new WebSocketService());
  const [, setWsConnected] = useState(false);
  const [wsError, setWsError] = useState<string | null>(null);
  const [estimatedTime, setEstimatedTime] = useState('预计需要 3-5 分钟');

  const handleProgressUpdate = useCallback((event: ProgressEvent) => {
    console.log('Progress update received:', event);
    
    setProgress(event.progress_percentage);
    setCurrentMessage(event.status_message);
    
    // 更新步骤状态
    setSteps(prevSteps => {
      return prevSteps.map(step => {
        if (step.key === event.step_name) {
          return {
            ...step,
            status: 'in_progress',
            message: event.status_message,
            extraData: event.extra_data
          };
        } else if (step.status === 'in_progress' && step.key !== event.step_name) {
          // 将之前进行中的步骤标记为完成
          return { ...step, status: 'completed' };
        }
        return step;
      });
    });

    // 更新预估时间
    updateEstimatedTime(event.progress_percentage);

    // 检查是否完成
    if (event.step_name === 'complete' || event.progress_percentage >= 100) {
      setSteps(prevSteps => 
        prevSteps.map(step => ({ ...step, status: 'completed' }))
      );
      
      setTimeout(() => {
        if (onComplete) {
          onComplete();
        }
      }, 1000);
    }
  }, [onComplete]);

  const handleWebSocketError = useCallback((error: Event) => {
    console.error('WebSocket error:', error);
    setWsError('连接中断，正在尝试重连...');
    setWsConnected(false);
  }, []);

  useEffect(() => {
    if (sessionId) {
      // 连接WebSocket
      wsService.connect(
        sessionId,
        handleProgressUpdate,
        handleWebSocketError
      );

      // 检查连接状态
      const checkConnection = setTimeout(() => {
        if (wsService.isConnected()) {
          setWsConnected(true);
          setWsError(null);
        } else {
          setWsError('WebSocket连接失败，将使用简化模式');
          if (onError) {
            onError('WebSocket连接失败');
          }
        }
      }, 3000);

      return () => {
        clearTimeout(checkConnection);
        wsService.disconnect();
      };
    }
  }, [sessionId, onError, wsService, handleProgressUpdate, handleWebSocketError]);

  const updateEstimatedTime = (progressPercentage: number) => {
    if (progressPercentage < 20) {
      setEstimatedTime('预计还需要 4-6 分钟');
    } else if (progressPercentage < 50) {
      setEstimatedTime('预计还需要 2-4 分钟');
    } else if (progressPercentage < 80) {
      setEstimatedTime('预计还需要 1-2 分钟');
    } else if (progressPercentage < 95) {
      setEstimatedTime('即将完成...');
    } else {
      setEstimatedTime('分析完成！');
    }
  };

  const getStepIcon = (step: StepInfo) => {
    switch (step.status) {
      case 'completed':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'in_progress':
        return <LoadingOutlined style={{ color: '#1890ff' }} />;
      default:
        return <ClockCircleOutlined style={{ color: '#d9d9d9' }} />;
    }
  };

  const getStepDescription = (step: StepInfo) => {
    if (step.message) {
      return step.message;
    }
    
    if (step.extraData) {
      if (step.key === 'find_similar_cases' && step.extraData.similar_cases_count) {
        return `找到 ${step.extraData.similar_cases_count} 个相似案例`;
      }
      if (step.key === 'case_analysis' && step.extraData.current_case && step.extraData.total_cases) {
        return `正在分析第 ${step.extraData.current_case}/${step.extraData.total_cases} 个案例`;
      }
    }
    
    return step.title;
  };

  return (
    <div style={{ maxWidth: 600, margin: '0 auto', padding: '20px' }}>
      <Card>
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <Title level={3}>AI 分析进行中</Title>
            <Text type="secondary">{estimatedTime}</Text>
          </div>

          {wsError && (
            <Alert
              message="连接提示"
              description={wsError}
              type="warning"
              showIcon
              closable
              onClose={() => setWsError(null)}
            />
          )}

          <div>
            <Progress
              percent={progress}
              status={progress >= 100 ? 'success' : 'active'}
              strokeColor={{
                '0%': '#108ee9',
                '100%': '#87d068',
              }}
              style={{ marginBottom: 16 }}
            />
            
            <div style={{ textAlign: 'center', marginBottom: 20 }}>
              <Text strong style={{ fontSize: 16 }}>
                {currentMessage}
              </Text>
            </div>
          </div>

          <Card size="small" title="分析步骤" style={{ backgroundColor: '#fafafa' }}>
            <List
              size="small"
              dataSource={steps}
              renderItem={(step) => (
                <List.Item>
                  <Space>
                    {getStepIcon(step)}
                    <div>
                      <Text strong={step.status === 'in_progress'}>
                        {step.title}
                      </Text>
                      {step.status !== 'pending' && (
                        <div>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            {getStepDescription(step)}
                          </Text>
                        </div>
                      )}
                    </div>
                  </Space>
                </List.Item>
              )}
            />
          </Card>

          <div style={{ textAlign: 'center' }}>
            <Text type="secondary" style={{ fontSize: 12 }}>
              请耐心等待，不要关闭页面。分析过程中会实时显示进度。
            </Text>
          </div>
        </Space>
      </Card>
    </div>
  );
};

export default ProgressDisplay;
