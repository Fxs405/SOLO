import React, { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Tag,
  Button,
  Modal,
  Descriptions,
  message,
  Typography,
  Empty,
  Space,
  Progress,
  Tabs,
  Divider,
  Timeline,
  Alert,
  Statistic,
  Row,
  Col,
} from 'antd';
import {
  BarChartOutlined,
  EyeOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend } from 'recharts';
import type { ColumnsType } from 'antd/es/table';
import { resultsApi, taskApi } from '@/services/api';
import type { Task, TaskLog, TaskOverview, Result, FeatureImportance } from '@/types';

const { Title, Text } = Typography;
const { TabPane } = Tabs;

const CHART_COLORS = ['#52c41a', '#ff4d4f', '#faad14', '#1890ff', '#722ed1'];

const Results: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<any[]>([]);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [taskOverview, setTaskOverview] = useState<TaskOverview | null>(null);
  const [taskLogs, setTaskLogs] = useState<TaskLog[]>([]);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await resultsApi.listCompleted({ limit: 100 });
      setTasks(response.data);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const viewResult = async (task: any) => {
    setSelectedTask({
      id: task.task_id,
      user_id: 0,
      task_name: task.task_name,
      description: null,
      status: task.status,
      current_stage: null,
      gene_expression_path: null,
      methylation_path: null,
      cnv_path: null,
      error_message: null,
      retry_count: 0,
      progress: task.status === 'completed' ? 100 : 0,
      progress_message: null,
      created_at: task.created_at,
      updated_at: null,
      completed_at: task.completed_at,
    });

    try {
      const overviewResponse = await resultsApi.getOverview(task.task_id);
      setTaskOverview(overviewResponse.data);
      
      const logsResponse = await resultsApi.getLogs(task.task_id);
      setTaskLogs(logsResponse.data);
    } catch (error) {
      console.error('获取任务详情失败', error);
    }

    setDetailModalVisible(true);
  };

  const getStatusColor = (status: string) => {
    const statusMap: Record<string, string> = {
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
    return statusMap[status] || 'default';
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, string> = {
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
    return statusMap[status] || status;
  };

  const columns: ColumnsType<any> = [
    {
      title: '任务名称',
      dataIndex: 'task_name',
      key: 'task_name',
      render: (text) => <Text strong>{text}</Text>,
    },
    {
      title: '诊断结果',
      dataIndex: 'diagnosis_result',
      key: 'diagnosis_result',
      render: (result) => (
        <Tag color={result === '良性' ? 'success' : 'warning'}>
          {result || '未生成'}
        </Tag>
      ),
    },
    {
      title: '置信度',
      dataIndex: 'confidence',
      key: 'confidence',
      render: (confidence) => (
        confidence !== undefined && confidence !== null ? (
          <Progress 
            percent={Math.round(confidence * 100)} 
            size="small"
            status={confidence > 0.7 ? 'normal' : 'exception'}
          />
        ) : (
          <Text type="secondary">N/A</Text>
        )
      ),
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
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => time ? new Date(time).toLocaleString('zh-CN') : 'N/A',
    },
    {
      title: '完成时间',
      dataIndex: 'completed_at',
      key: 'completed_at',
      render: (time) => time ? new Date(time).toLocaleString('zh-CN') : 'N/A',
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Button
          size="small"
          icon={<EyeOutlined />}
          onClick={() => viewResult(record)}
        >
          查看报告
        </Button>
      ),
    },
  ];

  const getPredictionChartData = (result: Result | null) => {
    if (!result?.detailed_result?.predictions) return [];
    return result.detailed_result.predictions.map((pred: any) => ({
      name: pred.type,
      value: pred.probability * 100,
    }));
  };

  const getFeatureChartData = (features: FeatureImportance[] | null | undefined) => {
    if (!features || features.length === 0) return [];
    return features.slice(0, 10).map((f) => ({
      name: f.feature,
      value: f.importance * 100,
    }));
  };

  const getProcessingTimeline = (logs: TaskLog[]) => {
    const stages = ['数据上传', '数据清洗', '数据标准化', '数据对齐', '模型推理', '结果解释'];
    return logs
      .filter(log => stages.some(s => log.stage.includes(s)))
      .map((log, index) => ({
        color: log.log_level === 'ERROR' ? 'red' : 'green',
        dot: log.log_level === 'ERROR' ? <ClockCircleOutlined /> : <CheckCircleOutlined />,
        children: (
          <div>
            <Text strong>{log.stage}</Text>
            <div style={{ fontSize: 12, color: '#666' }}>{log.message}</div>
            <div style={{ fontSize: 11, color: '#999' }}>
              {new Date(log.created_at).toLocaleString('zh-CN')}
            </div>
          </div>
        ),
      }));
  };

  return (
    <div>
      <div className="page-header">
        <Title level={3} style={{ marginBottom: 8 }}>结果展示</Title>
        <Text type="secondary">查看诊断报告和可视化图表</Text>
      </div>

      <Card className="card-shadow" title="诊断报告列表">
        {tasks.length === 0 ? (
          <Empty description="暂无诊断报告，请完成分析流程后查看" />
        ) : (
          <Table
            columns={columns}
            dataSource={tasks}
            rowKey="task_id"
            loading={loading}
            pagination={{ pageSize: 10 }}
          />
        )}
      </Card>

      <Modal
        title="诊断报告详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        width={1000}
        footer={[
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {taskOverview && (
          <Tabs activeKey={activeTab} onChange={setActiveTab}>
            <TabPane tab="诊断概览" key="overview">
              <Descriptions bordered size="small" style={{ marginBottom: 24 }}>
                <Descriptions.Item label="任务名称">
                  {taskOverview.task.task_name}
                </Descriptions.Item>
                <Descriptions.Item label="状态">
                  <Tag color={getStatusColor(taskOverview.task.status)}>
                    {getStatusText(taskOverview.task.status)}
                  </Tag>
                </Descriptions.Item>
                <Descriptions.Item label="创建时间">
                  {new Date(taskOverview.task.created_at).toLocaleString('zh-CN')}
                </Descriptions.Item>
                {taskOverview.task.completed_at && (
                  <Descriptions.Item label="完成时间">
                    {new Date(taskOverview.task.completed_at).toLocaleString('zh-CN')}
                  </Descriptions.Item>
                )}
              </Descriptions>

              <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} sm={12}>
                  <Card>
                    <Statistic
                      title="诊断结果"
                      value={taskOverview.result?.diagnosis_result || '未生成'}
                      valueStyle={{ 
                        color: taskOverview.result?.diagnosis_result === '良性' ? '#52c41a' : '#ff4d4f' 
                      }}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12}>
                  <Card>
                    <Statistic
                      title="置信度"
                      value={taskOverview.result?.diagnosis_confidence 
                        ? `${(taskOverview.result.diagnosis_confidence * 100).toFixed(1)}%` 
                        : 'N/A'}
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Card>
                </Col>
              </Row>

              {taskOverview.result?.detailed_result?.risk_score !== undefined && (
                <Card title="风险评估" style={{ marginBottom: 24 }}>
                  <Row gutter={[16, 16]}>
                    <Col span={8}>
                      <Statistic
                        title="风险评分"
                        value={taskOverview.result.detailed_result.risk_score}
                        suffix="/100"
                        valueStyle={{ 
                          color: taskOverview.result.detailed_result.risk_score < 50 ? '#52c41a' : '#ff4d4f' 
                        }}
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic
                        title="模型版本"
                        value={taskOverview.result.detailed_result.model_version || 'N/A'}
                        valueStyle={{ color: '#722ed1' }}
                      />
                    </Col>
                    <Col span={8}>
                      <Statistic
                        title="数据类型"
                        value={taskOverview.data_info.data_types.length}
                        suffix="种"
                        valueStyle={{ color: '#13c2c2' }}
                      />
                    </Col>
                  </Row>
                </Card>
              )}

              {getPredictionChartData(taskOverview.result as Result).length > 0 && (
                <Card title="预测概率分布" style={{ marginBottom: 24 }}>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={300}>
                      <PieChart>
                        <Pie
                          data={getPredictionChartData(taskOverview.result as Result)}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                          outerRadius={100}
                          fill="#8884d8"
                          dataKey="value"
                        >
                          {getPredictionChartData(taskOverview.result as Result).map((_, index) => (
                            <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(value: number) => `${value.toFixed(1)}%`} />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              )}
            </TabPane>

            <TabPane tab="特征重要性" key="features">
              {taskOverview.result?.feature_importance && taskOverview.result.feature_importance.length > 0 ? (
                <Card>
                  <div className="chart-container">
                    <ResponsiveContainer width="100%" height={400}>
                      <BarChart
                        data={getFeatureChartData(taskOverview.result.feature_importance).reverse()}
                        layout="vertical"
                        margin={{ top: 5, right: 30, left: 120, bottom: 5 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                        <XAxis type="number" domain={[0, 100]} />
                        <YAxis dataKey="name" type="category" width={120} />
                        <Tooltip formatter={(value: number) => [`${value.toFixed(2)}%`, '重要性']} />
                        <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                          {getFeatureChartData(taskOverview.result.feature_importance).map((_, index) => (
                            <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <Divider />
                  <Alert
                    message="特征重要性说明"
                    description="上图显示了对诊断结果贡献最大的前10个特征。这些特征包括基因表达、甲基化位点或CNV区域，它们在模型决策过程中起到了关键作用。"
                    type="info"
                  />
                </Card>
              ) : (
                <Empty description="暂无特征重要性数据" />
              )}
            </TabPane>

            <TabPane tab="详细解释" key="explanation">
              {taskOverview.result?.explanation_text ? (
                <Card>
                  <div 
                    className="explanation-text"
                    dangerouslySetInnerHTML={{ 
                      __html: taskOverview.result.explanation_text
                        .replace(/##\s*(.*?)\n/g, '<h2 style="color: #1890ff; margin-top: 24px; margin-bottom: 12px;">$1</h2>')
                        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                        .replace(/^- (.*?)$/gm, '<li style="margin-bottom: 8px;">$1</li>')
                        .replace(/(\n\n|^)(<li>)/g, '$1<ul style="margin-left: 20px; margin-bottom: 12px;">$2')
                        .replace(/(<\/li>)(\n\n|$)/g, '$1</ul>$2')
                    }}
                  />
                </Card>
              ) : (
                <Empty description="暂无详细解释文本" />
              )}
            </TabPane>

            <TabPane tab="处理日志" key="logs">
              {taskLogs.length > 0 ? (
                <div>
                  <Card style={{ marginBottom: 16 }}>
                    <Timeline items={getProcessingTimeline(taskLogs)} />
                  </Card>
                  
                  <Title level={5}>完整日志</Title>
                  <div className="log-container">
                    {taskLogs.map((log, index) => (
                      <div key={index} className={`log-${log.log_level.toLowerCase()}`}>
                        [{new Date(log.created_at).toLocaleTimeString('zh-CN')}] [{log.stage}] {log.message}
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <Empty description="暂无处理日志" />
              )}
            </TabPane>
          </Tabs>
        )}
      </Modal>
    </div>
  );
};

export default Results;
