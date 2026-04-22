import React, { useState, useEffect } from 'react';
import {
  Form,
  Input,
  Button,
  Card,
  List,
  Tag,
  Modal,
  Upload,
  message,
  Typography,
  Spin,
  Space,
  Divider,
  Descriptions,
  Empty,
  Row,
  Col,
} from 'antd';
import {
  PlusOutlined,
  UploadOutlined,
  DeleteOutlined,
  EyeOutlined,
  FileTextOutlined,
  ReloadOutlined,
  CheckCircleOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import type { UploadProps } from 'antd';
import { taskApi } from '@/services/api';
import type { Task } from '@/types';

const { Title, Text } = Typography;
const { TextArea } = Input;

const DataInflow: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [form] = Form.useForm();
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await taskApi.list({ limit: 100 });
      setTasks(response.data);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTask = async (values: { task_name: string; description?: string }) => {
    setLoading(true);
    try {
      await taskApi.create(values);
      message.success('任务创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      fetchTasks();
    } catch (error) {
      message.error('创建任务失败');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteTask = async (taskId: number) => {
    try {
      await taskApi.delete(taskId);
      message.success('任务删除成功');
      fetchTasks();
    } catch (error) {
      message.error('删除任务失败');
    }
  };

  const openDetail = (task: Task) => {
    setSelectedTask(task);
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

  const createUploadProps = (taskId: number, dataType: 'gene_expression' | 'methylation' | 'cnv'): UploadProps => ({
    name: 'file',
    showUploadList: false,
    beforeUpload: (file) => {
      const allowedTypes = ['.csv', '.tsv', '.txt', '.xlsx'];
      const fileExt = '.' + file.name.split('.').pop()?.toLowerCase();
      if (!allowedTypes.includes(fileExt)) {
        message.error('只支持 CSV、TSV、TXT、XLSX 格式的文件');
        return false;
      }
      return true;
    },
    customRequest: async ({ file, onSuccess, onError }) => {
      setUploading(true);
      try {
        let response;
        switch (dataType) {
          case 'gene_expression':
            response = await taskApi.uploadGeneExpression(taskId, file as File);
            break;
          case 'methylation':
            response = await taskApi.uploadMethylation(taskId, file as File);
            break;
          case 'cnv':
            response = await taskApi.uploadCNV(taskId, file as File);
            break;
        }
        message.success(response?.data?.message || '上传成功');
        onSuccess?.(response?.data);
        fetchTasks();
        if (selectedTask?.id === taskId) {
          const updatedTask = tasks.find(t => t.id === taskId);
          if (updatedTask) {
            setSelectedTask({ ...updatedTask });
          }
        }
      } catch (error: any) {
        const errorMsg = error.response?.data?.detail || '上传失败';
        message.error(errorMsg);
        onError?.(error);
      } finally {
        setUploading(false);
      }
    },
  });

  if (loading && tasks.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <Title level={3} style={{ marginBottom: 8 }}>数据流入</Title>
          <Text type="secondary">创建任务并上传多组学数据</Text>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setCreateModalVisible(true)}
        >
          创建新任务
        </Button>
      </div>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={8}>
          <Card className="stats-card">
            <div className="stats-number" style={{ color: '#1890ff' }}>{tasks.length}</div>
            <div className="stats-label">总任务数</div>
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="stats-card">
            <div className="stats-number" style={{ color: '#52c41a' }}>
              {tasks.filter(t => t.status === 'uploaded' || t.status === 'processed').length}
            </div>
            <div className="stats-label">已上传</div>
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="stats-card">
            <div className="stats-number" style={{ color: '#faad14' }}>
              {tasks.filter(t => t.status === 'pending').length}
            </div>
            <div className="stats-label">待上传</div>
          </Card>
        </Col>
      </Row>

      <Divider />

      {tasks.length === 0 ? (
        <Empty
          description="暂无任务，请点击上方按钮创建新任务"
          image={Empty.PRESENTED_IMAGE_SIMPLE}
        >
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModalVisible(true)}>
            创建新任务
          </Button>
        </Empty>
      ) : (
        <List
          grid={{ gutter: 16, xs: 1, sm: 1, md: 2, lg: 2, xl: 3 }}
          dataSource={tasks}
          renderItem={(item) => (
            <List.Item>
              <Card
                className="card-shadow"
                title={
                  <Space>
                    <FileTextOutlined />
                    <Text strong ellipsis style={{ maxWidth: 150 }}>{item.task_name}</Text>
                    <Tag color={getStatusColor(item.status)}>
                      {getStatusText(item.status)}
                    </Tag>
                  </Space>
                }
                extra={
                  <Space>
                    <Button
                      type="text"
                      icon={<EyeOutlined />}
                      onClick={() => openDetail(item)}
                    >
                      详情
                    </Button>
                    <Button
                      type="text"
                      icon={<DeleteOutlined />}
                      danger
                      onClick={() => handleDeleteTask(item.id)}
                    >
                      删除
                    </Button>
                  </Space>
                }
              >
                <Descriptions size="small" column={1}>
                  <Descriptions.Item label="状态">
                    <Tag color={getStatusColor(item.status)}>
                      {getStatusText(item.status)}
                    </Tag>
                  </Descriptions.Item>
                  <Descriptions.Item label="进度">{item.progress}%</Descriptions.Item>
                  <Descriptions.Item label="数据类型">
                    <Space direction="vertical" size={2}>
                      {item.gene_expression_path ? (
                        <span>
                          <CheckCircleOutlined style={{ color: '#52c41a' }} /> 基因表达
                        </span>
                      ) : (
                        <span>
                          <WarningOutlined style={{ color: '#faad14' }} /> 基因表达 (未上传)
                        </span>
                      )}
                      {item.methylation_path ? (
                        <span>
                          <CheckCircleOutlined style={{ color: '#52c41a' }} /> 甲基化
                        </span>
                      ) : (
                        <span>
                          <WarningOutlined style={{ color: '#faad14' }} /> 甲基化 (未上传)
                        </span>
                      )}
                      {item.cnv_path ? (
                        <span>
                          <CheckCircleOutlined style={{ color: '#52c41a' }} /> CNV
                        </span>
                      ) : (
                        <span>
                          <WarningOutlined style={{ color: '#faad14' }} /> CNV (未上传)
                        </span>
                      )}
                    </Space>
                  </Descriptions.Item>
                  <Descriptions.Item label="创建时间">
                    {new Date(item.created_at).toLocaleString('zh-CN')}
                  </Descriptions.Item>
                </Descriptions>
              </Card>
            </List.Item>
          )}
        />
      )}

      <Modal
        title="创建新任务"
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        footer={null}
      >
        <Form
          form={form}
          onFinish={handleCreateTask}
          layout="vertical"
        >
          <Form.Item
            name="task_name"
            label="任务名称"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="请输入任务名称" />
          </Form.Item>
          <Form.Item name="description" label="任务描述">
            <TextArea rows={4} placeholder="请输入任务描述（可选）" />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => setCreateModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit" loading={loading}>
                创建
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="任务详情 - 上传数据"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        width={720}
        footer={[
          <Button key="refresh" icon={<ReloadOutlined />} onClick={fetchTasks}>
            刷新
          </Button>,
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {selectedTask && (
          <div>
            <Descriptions bordered size="small">
              <Descriptions.Item label="任务名称">{selectedTask.task_name}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={getStatusColor(selectedTask.status)}>
                  {getStatusText(selectedTask.status)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="进度">{selectedTask.progress}%</Descriptions.Item>
            </Descriptions>

            {selectedTask.description && (
              <div style={{ marginTop: 16 }}>
                <Text strong>任务描述：</Text>
                <div style={{ marginTop: 8, color: '#666' }}>
                  {selectedTask.description}
                </div>
              </div>
            )}

            <Divider>
              <Text strong>数据上传</Text>
            </Divider>

            <Row gutter={[16, 16]}>
              <Col xs={24} md={8}>
                <Card
                  size="small"
                  title={
                    <Space>
                      <UploadOutlined />
                      基因表达数据
                    </Space>
                  }
                  className="card-shadow"
                >
                  <div style={{ textAlign: 'center' }}>
                    {selectedTask.gene_expression_path ? (
                      <div>
                        <CheckCircleOutlined style={{ fontSize: 32, color: '#52c41a' }} />
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary">已上传</Text>
                        </div>
                      </div>
                    ) : (
                      <Upload {...createUploadProps(selectedTask.id, 'gene_expression')}>
                        <Button icon={<UploadOutlined />} loading={uploading}>
                          点击上传
                        </Button>
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            支持 CSV, TSV, TXT, XLSX
                          </Text>
                        </div>
                      </Upload>
                    )}
                  </div>
                </Card>
              </Col>

              <Col xs={24} md={8}>
                <Card
                  size="small"
                  title={
                    <Space>
                      <UploadOutlined />
                      甲基化数据
                    </Space>
                  }
                  className="card-shadow"
                >
                  <div style={{ textAlign: 'center' }}>
                    {selectedTask.methylation_path ? (
                      <div>
                        <CheckCircleOutlined style={{ fontSize: 32, color: '#52c41a' }} />
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary">已上传</Text>
                        </div>
                      </div>
                    ) : (
                      <Upload {...createUploadProps(selectedTask.id, 'methylation')}>
                        <Button icon={<UploadOutlined />} loading={uploading}>
                          点击上传
                        </Button>
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            支持 CSV, TSV, TXT, XLSX
                          </Text>
                        </div>
                      </Upload>
                    )}
                  </div>
                </Card>
              </Col>

              <Col xs={24} md={8}>
                <Card
                  size="small"
                  title={
                    <Space>
                      <UploadOutlined />
                      CNV 数据
                    </Space>
                  }
                  className="card-shadow"
                >
                  <div style={{ textAlign: 'center' }}>
                    {selectedTask.cnv_path ? (
                      <div>
                        <CheckCircleOutlined style={{ fontSize: 32, color: '#52c41a' }} />
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary">已上传</Text>
                        </div>
                      </div>
                    ) : (
                      <Upload {...createUploadProps(selectedTask.id, 'cnv')}>
                        <Button icon={<UploadOutlined />} loading={uploading}>
                          点击上传
                        </Button>
                        <div style={{ marginTop: 8 }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            支持 CSV, TSV, TXT, XLSX
                          </Text>
                        </div>
                      </Upload>
                    )}
                  </div>
                </Card>
              </Col>
            </Row>

            <div style={{ marginTop: 24, padding: 16, background: '#f5f5f5', borderRadius: 8 }}>
              <Text type="secondary">
                <strong>说明：</strong>请上传至少一种类型的多组学数据。系统支持基因表达数据、甲基化数据和CNV（拷贝数变异）数据。
                上传的数据将用于后续的癌症辅助诊断分析。
              </Text>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default DataInflow;
