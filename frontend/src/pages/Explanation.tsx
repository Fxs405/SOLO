import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Tag,
  Button,
  Progress,
  Modal,
  Descriptions,
  message,
  Typography,
  Empty,
  Space,
  Alert,
} from 'antd';
import {
  FileTextOutlined,
  PlayCircleOutlined,
  EyeOutlined,
  CheckCircleOutlined,
  BarChartOutlined,
  ExperimentOutlined,
} from '@ant-design/icons';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import type { ColumnsType } from 'antd/es/table';
import { taskApi, explanationApi } from '@/services/api';
import type { Task, FeatureImportance } from '@/types';

const { Title, Text } = Typography;

const CHART_COLORS = ['#1890ff', '#13c2c2', '#52c41a', '#faad14', '#f5222d'];

const Explanation: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [explanationData, setExplanationData] = useState<{
    explanation_text: string | null;
    feature_importance: FeatureImportance[] | null;
    success: boolean;
  } | null>(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [explainingTask, setExplainingTask] = useState<number | null>(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await taskApi.list({ limit: 100 });
      const filteredTasks = response.data.filter(t => 
        ['inferred', 'explaining', 'completed'].includes(t.status)
      );
      setTasks(filteredTasks);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const startExplanation = async (taskId: number) => {
    setExplainingTask(taskId);
    try {
      const response = await explanationApi.start(taskId);
      message.success(response.data.message || '结果解释已开始');
      fetchTasks();
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || '启动解释失败';
      message.error(errorMsg);
    } finally {
      setExplainingTask(null);
    }
  };

  const viewExplanation = async (task: Task) => {
    setSelectedTask(task);
    if (task.status === 'completed') {
      try {
        const response = await explanationApi.getResult(task.id);
        setExplanationData(response.data);
      } catch (error) {
        setExplanationData(null);
      }
    } else if (task.status === 'inferred') {
      setExplanationData(null);
    }
    setDetailModalVisible(true);
  };

  const getStatusColor = (status: Task['status']) => {
    const statusMap: Record<Task['status'], string> = {
      pending: 'default',
      uploaded: 'blue',
      processing: 'processing',
      processed: 'cyan',
      inferring: 'processing',
      inferred: 'purple',
      explaining: 'processing',
      completed: 'success',
      failed: 'error',
      retrying: 'warning',
    };
    return statusMap[status];
  };

  const getStatusText = (status: Task['status']) => {
    const statusMap: Record<Task['status'], string> = {
      pending: '待开始',
      uploaded: '已上传',
      processing: '数据处理中',
      processed: '处理完成',
      inferring: '模型推理中',
      inferred: '推理完成',
      explaining: '结果解释中',
      completed: '已完成',
      failed: '失败',
      retrying: '重试中',
    };
    return statusMap[status];
  };

  const columns: ColumnsType<Task> = [
    {
      title: '任务名称',
      dataIndex: 'task_name',
      key: 'task_name',
      render: (text) => <Text strong>{text}</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => (
        <Tag color={getStatusColor(status)}>{getStatusText(status)}</Tag>
      ),
    },
    {
      title: '进度',
      dataIndex: 'progress',
      key: 'progress',
      render: (progress, record) => (
        <Progress 
          percent={progress} 
          size="small"
          status={record.status === 'explaining' ? 'active' : undefined}
        />
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space size="small">
          {record.status === 'inferred' && (
            <Button
              type="primary"
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => startExplanation(record.id)}
              loading={explainingTask === record.id}
            >
              开始解释
            </Button>
          )}
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => viewExplanation(record)}
          >
            详情
          </Button>
        </Space>
      ),
    },
  ];

  const renderExplanationText = (text: string | null) => {
    if (!text) return <Text type="secondary">暂无解释文本</Text>;
    
    return (
      <div 
        className="explanation-text"
        dangerouslySetInnerHTML={{ 
          __html: text
            .replace(/##\s*(.*?)\n/g, '<h2>$1</h2>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/^- (.*?)$/gm, '<li>$1</li>')
            .replace(/(\n\n|^)(<li>)/g, '$1<ul>$2')
            .replace(/(<\/li>)(\n\n|$)/g, '$1</ul>$2')
        }}
      />
    );
  };

  return (
    <div>
      <div className="page-header">
        <Title level={3} style={{ marginBottom: 8 }}>结果解释</Title>
        <Text type="secondary">生成可解释的诊断结果和特征重要性分析</Text>
      </div>

      <Alert
        message="关于结果解释"
        description={
          <div>
            <p>结果解释模块提供诊断结果的可解释性分析，帮助用户理解模型的决策依据。当前版本预留了接口，可以：</p>
            <ul>
              <li>分析特征重要性，识别对诊断结果影响最大的基因/位点</li>
              <li>生成详细的解释文本，说明诊断依据</li>
              <li>创建可视化图表，直观展示特征贡献</li>
              <li>支持SHAP、LIME等可解释性方法接入</li>
            </ul>
          </div>
        }
        type="info"
        showIcon
        style={{ marginBottom: 24 }}
      />

      <Card className="card-shadow" style={{ marginBottom: 24 }}>
        <div style={{ textAlign: 'center', marginBottom: 16 }}>
          <Title level={5}>结果解释流程</Title>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center' }}>
          {[
            { icon: <ExperimentOutlined />, title: '特征分析', desc: '分析特征重要性' },
            { icon: <FileTextOutlined />, title: '文本生成', desc: '生成解释文本' },
            { icon: <BarChartOutlined />, title: '图表生成', desc: '创建可视化图表' },
            { icon: <CheckCircleOutlined />, title: '结果整合', desc: '整合解释结果' },
          ].map((item, index) => (
            <div key={index} style={{ textAlign: 'center', position: 'relative' }}>
              <div style={{ 
                width: 60, 
                height: 60, 
                borderRadius: '50%', 
                background: '#52c41a',
                color: '#fff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 24,
                margin: '0 auto 8px'
              }}>
                {item.icon}
              </div>
              <Text strong>{item.title}</Text>
              <div style={{ fontSize: 12, color: '#666' }}>{item.desc}</div>
              {index < 3 && (
                <div style={{ 
                  position: 'absolute', 
                  right: -60, 
                  top: 28,
                  fontSize: 24,
                  color: '#52c41a'
                }}>
                  →
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>

      <Card className="card-shadow" title="任务列表">
        {tasks.length === 0 ? (
          <Empty description="暂无可解释的任务，请先完成模型推理" />
        ) : (
          <Table
            columns={columns}
            dataSource={tasks}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10 }}
          />
        )}
      </Card>

      <Modal
        title="解释详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        width={900}
        footer={[
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {selectedTask && (
          <div>
            <Descriptions bordered size="small" style={{ marginBottom: 24 }}>
              <Descriptions.Item label="任务名称">{selectedTask.task_name}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={getStatusColor(selectedTask.status)}>
                  {getStatusText(selectedTask.status)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="进度">{selectedTask.progress}%</Descriptions.Item>
            </Descriptions>

            {explanationData && explanationData.success ? (
              <>
                <Title level={5}>特征重要性分析</Title>
                {explanationData.feature_importance && explanationData.feature_importance.length > 0 ? (
                  <Card style={{ marginBottom: 24 }}>
                    <div className="chart-container">
                      <ResponsiveContainer width="100%" height={300}>
                        <BarChart
                          data={explanationData.feature_importance.slice(0, 10).reverse()}
                          layout="vertical"
                          margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                          <XAxis type="number" domain={[0, 1]} />
                          <YAxis dataKey="feature" type="category" width={120} />
                          <Tooltip 
                            formatter={(value: number) => [`${(value * 100).toFixed(2)}%`, '重要性']}
                          />
                          <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
                            {explanationData.feature_importance.slice(0, 10).map((_, index) => (
                              <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                ) : (
                  <Alert message="暂无特征重要性数据" type="info" style={{ marginBottom: 24 }} />
                )}

                <Title level={5}>详细解释</Title>
                <Card>
                  {renderExplanationText(explanationData.explanation_text)}
                </Card>
              </>
            ) : (
              <Alert
                message="解释结果尚未生成"
                description={
                  selectedTask.status === 'explaining' 
                    ? "结果解释正在进行中，请稍后查看。" 
                    : selectedTask.status === 'inferred'
                    ? "请点击'开始解释'按钮生成解释结果。"
                    : "请先完成模型推理阶段。"
                }
                type="info"
              />
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Explanation;
