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
  Timeline,
  Empty,
  Space,
  Row,
  Col,
} from 'antd';
import {
  DatabaseOutlined,
  PlayCircleOutlined,
  ReloadOutlined,
  EyeOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  SyncOutlined,
  ClockCircleOutlined,
  UploadOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { taskApi, processingApi } from '@/services/api';
import type { Task, TaskLog } from '@/types';
import { resultsApi } from '@/services/api';

const { Title, Text } = Typography;

const Processing: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [logs, setLogs] = useState<TaskLog[]>([]);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [processingTask, setProcessingTask] = useState<number | null>(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await taskApi.list({ limit: 100 });
      const filteredTasks = response.data.filter(t => 
        ['pending', 'uploaded', 'processing', 'processed', 'failed', 'retrying'].includes(t.status)
      );
      setTasks(filteredTasks);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const startProcessing = async (taskId: number) => {
    setProcessingTask(taskId);
    try {
      const response = await processingApi.start(taskId);
      message.success(response.data.message || '数据处理已开始');
      fetchTasks();
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || '启动处理失败';
      message.error(errorMsg);
    } finally {
      setProcessingTask(null);
    }
  };

  const retryProcessing = async (taskId: number) => {
    setProcessingTask(taskId);
    try {
      const response = await processingApi.retry(taskId);
      message.success(response.data.message || '重试已开始');
      fetchTasks();
    } catch (error: any) {
      const errorMsg = error.response?.data?.detail || '重试失败';
      message.error(errorMsg);
    } finally {
      setProcessingTask(null);
    }
  };

  const viewLogs = async (task: Task) => {
    setSelectedTask(task);
    try {
      const response = await resultsApi.getLogs(task.id);
      setLogs(response.data);
    } catch (error) {
      setLogs([]);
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

  const getProcessingStages = (task: Task) => {
    const stages = [
      { status: '数据上传', completed: task.status !== 'pending' },
      { status: '数据清洗', completed: ['processing', 'processed', 'inferring', 'inferred', 'explaining', 'completed'].includes(task.status) },
      { status: '数据标准化', completed: ['processed', 'inferring', 'inferred', 'explaining', 'completed'].includes(task.status) },
      { status: '数据对齐', completed: ['processed', 'inferring', 'inferred', 'explaining', 'completed'].includes(task.status) },
    ];
    
    if (task.status === 'processing') {
      const currentStage = stages.findIndex(s => !s.completed);
      if (currentStage > -1 && currentStage < stages.length) {
        stages[currentStage].status = `${stages[currentStage].status} (进行中)`;
      }
    }
    
    return stages;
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
          status={record.status === 'failed' ? 'exception' : record.status === 'processing' ? 'active' : undefined}
        />
      ),
    },
    {
      title: '重试次数',
      dataIndex: 'retry_count',
      key: 'retry_count',
      render: (count) => count || 0,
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
          {record.status === 'uploaded' && (
            <Button
              type="primary"
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => startProcessing(record.id)}
              loading={processingTask === record.id}
            >
              开始处理
            </Button>
          )}
          {record.status === 'failed' && record.retry_count < 3 && (
            <Button
              type="primary"
              size="small"
              danger
              icon={<ReloadOutlined />}
              onClick={() => retryProcessing(record.id)}
              loading={processingTask === record.id}
            >
              重试
            </Button>
          )}
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => viewLogs(record)}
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
        <Title level={3} style={{ marginBottom: 8 }}>数据处理</Title>
        <Text type="secondary">对上传的数据进行清洗、标准化和对齐处理</Text>
      </div>

      <Card className="card-shadow" style={{ marginBottom: 24 }}>
        <div style={{ textAlign: 'center', marginBottom: 16 }}>
          <Title level={5}>数据处理流程</Title>
        </div>
        <div style={{ display: 'flex', justifyContent: 'space-around', alignItems: 'center' }}>
          {[
            { icon: <UploadOutlined />, title: '数据上传', desc: '上传多组学数据文件' },
            { icon: <ReloadOutlined />, title: '数据清洗', desc: '移除缺失值、异常值' },
            { icon: <DatabaseOutlined />, title: '数据标准化', desc: 'Z-score或Min-Max标准化' },
            { icon: <SyncOutlined />, title: '数据对齐', desc: '基于样本ID对齐多组学数据' },
          ].map((item, index) => (
            <div key={index} style={{ textAlign: 'center', position: 'relative' }}>
              <div style={{ 
                width: 60, 
                height: 60, 
                borderRadius: '50%', 
                background: '#1890ff',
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
                  color: '#1890ff'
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
          <Empty description="暂无可处理的任务，请先上传数据" />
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
        title="处理详情"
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
              <Descriptions.Item label="重试次数">{selectedTask.retry_count}/3</Descriptions.Item>
              <Descriptions.Item label="创建时间">
                {new Date(selectedTask.created_at).toLocaleString('zh-CN')}
              </Descriptions.Item>
              {selectedTask.error_message && (
                <Descriptions.Item label="错误信息" span={3}>
                  <Text type="danger">{selectedTask.error_message}</Text>
                </Descriptions.Item>
              )}
            </Descriptions>

            <Title level={5}>处理阶段</Title>
            <Timeline
              style={{ marginBottom: 24 }}
              items={getProcessingStages(selectedTask).map((stage, index) => ({
                color: stage.completed ? 'green' : 'gray',
                dot: stage.completed ? <CheckCircleOutlined /> : <ClockCircleOutlined />,
                children: <Text>{stage.status}</Text>,
              }))}
            />

            {logs.length > 0 && (
              <>
                <Title level={5}>处理日志</Title>
                <div className="log-container">
                  {logs.map((log, index) => (
                    <div key={index} className={`log-${log.log_level.toLowerCase()}`}>
                      [{new Date(log.created_at).toLocaleTimeString('zh-CN')}] [{log.stage}] {log.message}
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Processing;
