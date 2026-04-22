import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Statistic, List, Tag, Spin, Typography } from 'antd';
import {
  FileTextOutlined,
  CheckCircleOutlined,
  SyncOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  ExperimentOutlined,
} from '@ant-design/icons';
import { resultsApi, taskApi } from '@/services/api';
import type { Task } from '@/types';

const { Title, Text } = Typography;

const Dashboard: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [stats, setStats] = useState({
    total: 0,
    completed: 0,
    processing: 0,
    failed: 0,
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const taskResponse = await taskApi.list({ limit: 10 });
      const tasksData = taskResponse.data;
      setTasks(tasksData);

      const completed = tasksData.filter(t => t.status === 'completed').length;
      const processing = tasksData.filter(t => 
        ['processing', 'inferring', 'explaining', 'retrying'].includes(t.status)
      ).length;
      const failed = tasksData.filter(t => t.status === 'failed').length;

      setStats({
        total: tasksData.length,
        completed,
        processing,
        failed,
      });
    } catch (error) {
      console.error('获取数据失败:', error);
    } finally {
      setLoading(false);
    }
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

  const getStatusIcon = (status: Task['status']) => {
    switch (status) {
      case 'completed':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'failed':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      case 'processing':
      case 'inferring':
      case 'explaining':
        return <SyncOutlined spin style={{ color: '#1890ff' }} />;
      default:
        return <ClockCircleOutlined style={{ color: '#8c8c8c' }} />;
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <Title level={3} style={{ marginBottom: 8 }}>工作台</Title>
        <Text type="secondary">欢迎使用多组学癌症辅助诊断系统</Text>
      </div>

      <Row gutter={[16, 16]} style={{ marginBottom: 32 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card className="card-shadow">
            <Statistic
              title="总任务数"
              value={stats.total}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="card-shadow">
            <Statistic
              title="已完成"
              value={stats.completed}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="card-shadow">
            <Statistic
              title="处理中"
              value={stats.processing}
              prefix={<SyncOutlined spin />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="card-shadow">
            <Statistic
              title="失败"
              value={stats.failed}
              prefix={<CloseCircleOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={16}>
          <Card 
            title={
              <span>
                <ExperimentOutlined style={{ marginRight: 8 }} />
                最近任务
              </span>
            }
            className="card-shadow"
          >
            {tasks.length === 0 ? (
              <div style={{ textAlign: 'center', padding: 40 }}>
                <Text type="secondary">暂无任务，请先上传数据创建任务</Text>
              </div>
            ) : (
              <List
                itemLayout="horizontal"
                dataSource={tasks.slice(0, 5)}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Tag key="status" color={getStatusColor(item.status)}>
                        {getStatusText(item.status)}
                      </Tag>
                    ]}
                  >
                    <List.Item.Meta
                      avatar={getStatusIcon(item.status)}
                      title={<Text strong>{item.task_name}</Text>}
                      description={
                        <div>
                          <Text type="secondary">
                            进度: {item.progress}%
                          </Text>
                          {item.progress_message && (
                            <Text type="secondary" style={{ marginLeft: 16 }}>
                              | {item.progress_message}
                            </Text>
                          )}
                        </div>
                      }
                    />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>

        <Col xs={24} lg={8}>
          <Card 
            title="快速开始"
            className="card-shadow"
          >
            <List
              dataSource={[
                { title: '数据流入', desc: '创建任务并上传基因表达、甲基化、CNV数据' },
                { title: '数据处理', desc: '对上传的数据进行清洗、标准化和对齐' },
                { title: '模型推理', desc: '使用训练好的模型进行诊断预测' },
                { title: '结果解释', desc: '获取可解释的诊断结果和特征重要性分析' },
                { title: '结果展示', desc: '查看诊断报告和可视化图表' },
              ]}
              renderItem={(item, index) => (
                <List.Item>
                  <List.Item.Meta
                    avatar={
                      <div style={{
                        width: 24,
                        height: 24,
                        borderRadius: '50%',
                        background: '#1890ff',
                        color: '#fff',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: 12,
                      }}>
                        {index + 1}
                      </div>
                    }
                    title={<Text strong>{item.title}</Text>}
                    description={<Text type="secondary">{item.desc}</Text>}
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;
