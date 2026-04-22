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
  ApiOutlined,
  PlayCircleOutlined,
  EyeOutlined,
  CheckCircleOutlined,
  SyncOutlined,
  ClockCircleOutlined,
  ExperimentOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { taskApi, inferenceApi } from '@/services/api';
import type { Task, Result } from '@/types';

const { Title, Text } = Typography;

const Inference: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [inferenceResult, setInferenceResult] = useState<Result | null>(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [inferringTask, setInferringTask] = useState<number | null>(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await taskApi.list({ limit: 100 });
      const filteredTasks = response.data.filter(t => 
        ['processed', 'inferring', 'inferred', 'explaining', 'completed'].includes(t.status)
      );
      setTasks(filteredTasks);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const startInference = async (taskId: number) => {
    setInferringTask(taskId);
    try {
      const response = await inferenceApi.start(taskId);
      message.success(response.data.message || '模型推理已开始');
      fetchTasks();
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || '启动推理失败';
      message.error(errorMsg);
    } finally {
      setInferringTask(null);
    }
  };

  const viewResult = async (task: Task) => {
    setSelectedTask(task);
    if (['inferred', 'explaining', 'completed'].includes(task.status)) {
      try {
        const response = await inferenceApi.getResult(task.id);
        setInferenceResult(response.data);
      } catch (error) {
        setInferenceResult(null);
      }
    } else {
      setInferenceResult(null);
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
          status={record.status === 'inferring' ? 'active' : undefined}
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
          {record.status === 'processed' && (
            <Button
              type="primary"
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => startInference(record.id)}
              loading={inferringTask === record.id}
            >
              开始推理
            </Button>
          )}
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => viewResult(record)}
          >
            详情
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div className="page-header">
        <Title level={3} style={{ marginBottom: 8 }}>模型推理</Title>
        <Text type="secondary">使用训练好的模型进行癌症诊断预测</Text>
      </div>

      <Alert
        message="关于模型推理"
        description={
          <div>
            <p>模型推理模块使用多组学数据进行癌症辅助诊断预测。当前版本预留了接口，可以：</p>
            <ul>
              <li>加载预处理后的多组学数据</li>
              <li>调用训练好的机器学习/深度学习模型</li>
              <li>生成初步诊断结果和置信度</li>
              <li>支持后续结果解释模块接入</li>
            </ul>
          </div>
        }
        type="info"
        showIcon
        style={{ marginBottom: 24 }}
      />

      <Card className="card-shadow" style={{ marginBottom: 24 }}>
        <div style={{ textAlign: 'center', marginBottom: 16 }}>
          <Title level={5}>模型推理流程</Title>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center' }}>
          {[
            { icon: <DatabaseOutlined />, title: '数据加载', desc: '加载预处理数据' },
            { icon: <ExperimentOutlined />, title: '特征提取', desc: '提取关键特征' },
            { icon: <ApiOutlined />, title: '模型预测', desc: '调用诊断模型' },
            { icon: <CheckCircleOutlined />, title: '结果生成', desc: '生成诊断结果' },
          ].map((item, index) => (
            <div key={index} style={{ textAlign: 'center', position: 'relative' }}>
              <div style={{ 
                width: 60, 
                height: 60, 
                borderRadius: '50%', 
                background: '#722ed1',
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
                  color: '#722ed1'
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
          <Empty description="暂无可推理的任务，请先完成数据处理" />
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
        title="推理详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        width={720}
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
              <Descriptions.Item label="创建时间">
                {new Date(selectedTask.created_at).toLocaleString('zh-CN')}
              </Descriptions.Item>
            </Descriptions>

            {inferenceResult ? (
              <>
                <Title level={5}>推理结果</Title>
                <Card style={{ marginBottom: 16 }}>
                  <Row gutter={[16, 16]}>
                    <Col span={12}>
                      <div style={{ textAlign: 'center' }}>
                        <Text strong>诊断结果</Text>
                        <div style={{ fontSize: 32, fontWeight: 'bold', marginTop: 8, color: 
                          inferenceResult.diagnosis_result === '良性' ? '#52c41a' : '#ff4d4f'
                        }}>
                          {inferenceResult.diagnosis_result || '未生成'}
                        </div>
                      </div>
                    </Col>
                    <Col span={12}>
                      <div style={{ textAlign: 'center' }}>
                        <Text strong>置信度</Text>
                        <div style={{ marginTop: 8 }}>
                          <Progress 
                            type="circle" 
                            percent={Math.round((inferenceResult.diagnosis_confidence || 0) * 100)} 
                            width={80}
                          />
                        </div>
                      </div>
                    </Col>
                  </Row>
                </Card>

                {inferenceResult.detailed_result && (
                  <Card title="详细预测信息" size="small">
                    <Descriptions bordered size="small">
                      <Descriptions.Item label="风险评分">
                        {inferenceResult.detailed_result.risk_score || 'N/A'}
                      </Descriptions.Item>
                      <Descriptions.Item label="模型版本">
                        {inferenceResult.detailed_result.model_version || 'N/A'}
                      </Descriptions.Item>
                    </Descriptions>
                    
                    {inferenceResult.detailed_result.predictions && (
                      <div style={{ marginTop: 16 }}>
                        <Text strong>各类别概率：</Text>
                        <div style={{ marginTop: 8 }}>
                          {inferenceResult.detailed_result.predictions.map((pred: any, index: number) => (
                            <div key={index} style={{ marginBottom: 8 }}>
                              <Text>{pred.type}: </Text>
                              <Progress 
                                percent={Math.round(pred.probability * 100)} 
                                size="small" 
                                style={{ display: 'inline-block', width: 200, marginLeft: 8 }}
                              />
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </Card>
                )}
              </>
            ) : (
              <Alert
                message="推理结果尚未生成"
                description={
                  selectedTask.status === 'inferring' 
                    ? "模型正在推理中，请稍后查看结果。" 
                    : selectedTask.status === 'processed'
                    ? "请点击'开始推理'按钮进行模型推理。"
                    : "请先完成数据处理阶段。"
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

export default Inference;
