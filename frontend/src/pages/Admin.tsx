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
  Alert,
  Statistic,
  Row,
  Col,
  Popconfirm,
  Form,
  Input,
  Switch,
  Select,
} from 'antd';
import {
  SafetyOutlined,
  UserOutlined,
  ExperimentOutlined,
  AlertOutlined,
  DashboardOutlined,
  DeleteOutlined,
  EditOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  SyncOutlined,
} from '@ant-design/icons';
import { PieChart, Pie, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell } from 'recharts';
import type { ColumnsType } from 'antd/es/table';
import { adminApi, taskApi } from '@/services/api';
import type { User, Task, DashboardStats } from '@/types';

const { Title, Text } = Typography;
const { Option } = Select;

const CHART_COLORS = ['#1890ff', '#52c41a', '#faad14', '#ff4d4f', '#722ed1'];

const Admin: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [dashboardStats, setDashboardStats] = useState<DashboardStats | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [errors, setErrors] = useState<any>(null);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [userModalVisible, setUserModalVisible] = useState(false);
  const [taskModalVisible, setTaskModalVisible] = useState(false);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [userForm] = Form.useForm();
  const [taskStatus, setTaskStatus] = useState<string>('');

  useEffect(() => {
    fetchDashboard();
  }, []);

  const fetchDashboard = async () => {
    setLoading(true);
    try {
      const response = await adminApi.getDashboard();
      setDashboardStats(response.data);
    } catch (error) {
      message.error('获取仪表盘数据失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const response = await adminApi.listUsers({ limit: 100 });
      setUsers(response.data);
    } catch (error) {
      message.error('获取用户列表失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchTasks = async () => {
    setLoading(true);
    try {
      const response = await adminApi.listTasks({ limit: 100, status: taskStatus || undefined });
      setTasks(response.data);
    } catch (error) {
      message.error('获取任务列表失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchErrors = async () => {
    setLoading(true);
    try {
      const response = await adminApi.getErrors({ limit: 50 });
      setErrors(response.data);
    } catch (error) {
      message.error('获取错误信息失败');
    } finally {
      setLoading(false);
    }
  };

  const handleTabChange = (key: string) => {
    setActiveTab(key);
    if (key === 'users') {
      fetchUsers();
    } else if (key === 'tasks') {
      fetchTasks();
    } else if (key === 'errors') {
      fetchErrors();
    }
  };

  const toggleUserActive = async (userId: number) => {
    try {
      await adminApi.toggleActive(userId);
      message.success('用户状态更新成功');
      fetchUsers();
    } catch (error) {
      message.error('更新用户状态失败');
    }
  };

  const toggleUserAdmin = async (userId: number) => {
    try {
      await adminApi.toggleAdmin(userId);
      message.success('用户权限更新成功');
      fetchUsers();
    } catch (error) {
      message.error('更新用户权限失败');
    }
  };

  const updateUser = async (values: any) => {
    if (!selectedUser) return;
    
    try {
      await adminApi.updateUser(selectedUser.id, values);
      message.success('用户信息更新成功');
      setUserModalVisible(false);
      fetchUsers();
    } catch (error) {
      message.error('更新用户信息失败');
    }
  };

  const deleteTask = async (taskId: number) => {
    try {
      await adminApi.deleteTask(taskId);
      message.success('任务删除成功');
      fetchTasks();
    } catch (error) {
      message.error('删除任务失败');
    }
  };

  const viewUser = (user: User) => {
    setSelectedUser(user);
    userForm.setFieldsValue({
      email: user.email,
      full_name: user.full_name,
    });
    setUserModalVisible(true);
  };

  const viewTask = (task: Task) => {
    setSelectedTask(task);
    setTaskModalVisible(true);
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

  const userColumns: ColumnsType<User> = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      render: (text) => <Text strong>{text}</Text>,
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: '姓名',
      dataIndex: 'full_name',
      key: 'full_name',
      render: (name) => name || '-',
    },
    {
      title: '角色',
      dataIndex: 'is_admin',
      key: 'is_admin',
      render: (isAdmin) => (
        <Tag color={isAdmin ? 'gold' : 'blue'}>
          {isAdmin ? '管理员' : '普通用户'}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive) => (
        <Tag color={isActive ? 'success' : 'default'}>
          {isActive ? '活跃' : '禁用'}
        </Tag>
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
          <Button
            size="small"
            icon={<EditOutlined />}
            onClick={() => viewUser(record)}
          >
            编辑
          </Button>
          <Button
            size="small"
            danger={!record.is_active}
            onClick={() => toggleUserActive(record.id)}
          >
            {record.is_active ? '禁用' : '启用'}
          </Button>
          <Button
            size="small"
            type={record.is_admin ? 'default' : 'primary'}
            onClick={() => toggleUserAdmin(record.id)}
          >
            {record.is_admin ? '取消管理员' : '设为管理员'}
          </Button>
        </Space>
      ),
    },
  ];

  const taskColumns: ColumnsType<Task> = [
    {
      title: '任务名称',
      dataIndex: 'task_name',
      key: 'task_name',
      render: (text) => <Text strong>{text}</Text>,
    },
    {
      title: '用户ID',
      dataIndex: 'user_id',
      key: 'user_id',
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
      render: (progress) => (
        <Progress percent={progress} size="small" />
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
          <Button
            size="small"
            icon={<EditOutlined />}
            onClick={() => viewTask(record)}
          >
            查看
          </Button>
          <Popconfirm
            title="确定要删除这个任务吗？"
            onConfirm={() => deleteTask(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button
              size="small"
              danger
              icon={<DeleteOutlined />}
            >
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  if (loading && !dashboardStats) {
    return (
      <div style={{ textAlign: 'center', padding: 50 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <Title level={3} style={{ marginBottom: 8 }}>管理后台</Title>
        <Text type="secondary">系统管理和监控</Text>
      </div>

      <Tabs activeKey={activeTab} onChange={handleTabChange}>
        <TabPane tab="仪表盘" key="dashboard">
          {dashboardStats && (
            <>
              <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} sm={12} lg={6}>
                  <Card className="stats-card">
                    <Statistic
                      title="用户总数"
                      value={dashboardStats.users.total}
                      prefix={<UserOutlined />}
                      valueStyle={{ color: '#1890ff' }}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card className="stats-card">
                    <Statistic
                      title="活跃用户"
                      value={dashboardStats.users.active}
                      prefix={<CheckCircleOutlined />}
                      valueStyle={{ color: '#52c41a' }}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card className="stats-card">
                    <Statistic
                      title="管理员"
                      value={dashboardStats.users.admin}
                      prefix={<SafetyOutlined />}
                      valueStyle={{ color: '#faad14' }}
                    />
                  </Card>
                </Col>
                <Col xs={24} sm={12} lg={6}>
                  <Card className="stats-card">
                    <Statistic
                      title="任务总数"
                      value={dashboardStats.tasks.total}
                      prefix={<ExperimentOutlined />}
                      valueStyle={{ color: '#722ed1' }}
                    />
                  </Card>
                </Col>
              </Row>

              <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
                <Col xs={24} lg={12}>
                  <Card title="任务状态分布">
                    <div className="chart-container">
                      <ResponsiveContainer width="100%" height={300}>
                        <PieChart>
                          <Pie
                            data={Object.entries(dashboardStats.tasks.status_distribution)
                              .map(([name, value]) => ({ name: getStatusText(name as any), value }))
                              .filter(item => item.value > 0)}
                            cx="50%"
                            cy="50%"
                            labelLine={false}
                            label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                            outerRadius={100}
                            fill="#8884d8"
                            dataKey="value"
                          >
                            {Object.entries(dashboardStats.tasks.status_distribution)
                              .map((_, index) => (
                                <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                              ))}
                          </Pie>
                          <Tooltip />
                          <Legend />
                        </PieChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                </Col>
                <Col xs={24} lg={12}>
                  <Card title="最近任务">
                    {dashboardStats.recent_tasks.length > 0 ? (
                      <List
                        dataSource={dashboardStats.recent_tasks.slice(0, 5)}
                        renderItem={(item) => (
                          <List.Item
                            actions={[
                              <Tag key="status" color={getStatusColor(item.status as any)}>
                                {getStatusText(item.status as any)}
                              </Tag>
                            ]}
                          >
                            <List.Item.Meta
                              title={<Text strong>{item.name}</Text>}
                              description={
                                <div>
                                  <Text type="secondary">用户ID: {item.user_id}</Text>
                                  <br />
                                  <Text type="secondary">
                                    {new Date(item.created_at).toLocaleString('zh-CN')}
                                  </Text>
                                </div>
                              }
                            />
                          </List.Item>
                        )}
                      />
                    ) : (
                      <Empty description="暂无任务" />
                    )}
                  </Card>
                </Col>
              </Row>
            </>
          )}
        </TabPane>

        <TabPane tab="用户管理" key="users">
          <Card className="card-shadow" title="用户列表">
            {users.length === 0 ? (
              <Empty description="暂无用户" />
            ) : (
              <Table
                columns={userColumns}
                dataSource={users}
                rowKey="id"
                loading={loading}
                pagination={{ pageSize: 10 }}
              />
            )}
          </Card>
        </TabPane>

        <TabPane tab="任务管理" key="tasks">
          <Card className="card-shadow" title="任务列表">
            <div style={{ marginBottom: 16 }}>
              <Space>
                <Text>状态筛选：</Text>
                <Select
                  value={taskStatus}
                  onChange={setTaskStatus}
                  style={{ width: 150 }}
                  placeholder="全部状态"
                  allowClear
                >
                  {[
                    'pending', 'uploaded', 'processing', 'processed',
                    'inferring', 'inferred', 'explaining', 'completed',
                    'failed', 'retrying'
                  ].map(status => (
                    <Option key={status} value={status}>
                      {getStatusText(status as any)}
                    </Option>
                  ))}
                </Select>
                <Button type="primary" onClick={fetchTasks} icon={<SyncOutlined />}>
                  刷新
                </Button>
              </Space>
            </div>
            {tasks.length === 0 ? (
              <Empty description="暂无任务" />
            ) : (
              <Table
                columns={taskColumns}
                dataSource={tasks}
                rowKey="id"
                loading={loading}
                pagination={{ pageSize: 10 }}
              />
            )}
          </Card>
        </TabPane>

        <TabPane tab="错误监控" key="errors">
          <Card className="card-shadow" title="系统错误">
            {errors ? (
              <Tabs defaultActiveKey="failed">
                <TabPane tab="失败任务" key="failed">
                  {errors.failed_tasks.length > 0 ? (
                    <Table
                      columns={[
                        {
                          title: '任务ID',
                          dataIndex: 'task_id',
                          key: 'task_id',
                        },
                        {
                          title: '任务名称',
                          dataIndex: 'task_name',
                          key: 'task_name',
                          render: (text) => <Text strong>{text}</Text>,
                        },
                        {
                          title: '用户ID',
                          dataIndex: 'user_id',
                          key: 'user_id',
                        },
                        {
                          title: '错误信息',
                          dataIndex: 'error_message',
                          key: 'error_message',
                          render: (text) => <Text type="danger">{text}</Text>,
                        },
                        {
                          title: '重试次数',
                          dataIndex: 'retry_count',
                          key: 'retry_count',
                        },
                        {
                          title: '失败时间',
                          dataIndex: 'failed_at',
                          key: 'failed_at',
                          render: (time) => new Date(time).toLocaleString('zh-CN'),
                        },
                      ]}
                      dataSource={errors.failed_tasks}
                      rowKey="task_id"
                      pagination={{ pageSize: 10 }}
                    />
                  ) : (
                    <Empty description="暂无失败任务" />
                  )}
                </TabPane>
                <TabPane tab="错误日志" key="logs">
                  {errors.error_logs.length > 0 ? (
                    <div className="log-container">
                      {errors.error_logs.map((log: any, index: number) => (
                        <div key={index} className="log-error">
                          [{new Date(log.created_at).toLocaleString('zh-CN')}] [任务 {log.task_id}] [{log.stage}] {log.message}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <Empty description="暂无错误日志" />
                  )}
                </TabPane>
              </Tabs>
            ) : (
              <Empty description="暂无错误信息" />
            )}
          </Card>
        </TabPane>
      </Tabs>

      <Modal
        title="编辑用户"
        open={userModalVisible}
        onCancel={() => setUserModalVisible(false)}
        footer={[
          <Button key="cancel" onClick={() => setUserModalVisible(false)}>
            取消
          </Button>,
          <Button key="save" type="primary" onClick={() => userForm.submit()}>
            保存
          </Button>,
        ]}
      >
        {selectedUser && (
          <Form
            form={userForm}
            onFinish={updateUser}
            layout="vertical"
          >
            <Form.Item label="用户名" disabled>
              <Input value={selectedUser.username} disabled />
            </Form.Item>
            <Form.Item
              name="email"
              label="邮箱"
              rules={[{ type: 'email', message: '请输入有效的邮箱地址' }]}
            >
              <Input />
            </Form.Item>
            <Form.Item name="full_name" label="姓名">
              <Input />
            </Form.Item>
            <Form.Item label="角色" disabled>
              <Tag color={selectedUser.is_admin ? 'gold' : 'blue'}>
                {selectedUser.is_admin ? '管理员' : '普通用户'}
              </Tag>
            </Form.Item>
            <Form.Item label="状态">
              <Switch
                checked={selectedUser.is_active}
                onChange={(checked) => toggleUserActive(selectedUser.id)}
              />
            </Form.Item>
          </Form>
        )}
      </Modal>

      <Modal
        title="任务详情"
        open={taskModalVisible}
        onCancel={() => setTaskModalVisible(false)}
        width={720}
        footer={[
          <Button key="close" onClick={() => setTaskModalVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {selectedTask && (
          <Descriptions bordered size="small">
            <Descriptions.Item label="任务ID">{selectedTask.id}</Descriptions.Item>
            <Descriptions.Item label="用户ID">{selectedTask.user_id}</Descriptions.Item>
            <Descriptions.Item label="任务名称">{selectedTask.task_name}</Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={getStatusColor(selectedTask.status)}>
                {getStatusText(selectedTask.status)}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="进度">{selectedTask.progress}%</Descriptions.Item>
            <Descriptions.Item label="重试次数">{selectedTask.retry_count}/3</Descriptions.Item>
            <Descriptions.Item label="基因表达数据">
              {selectedTask.gene_expression_path ? '已上传' : '未上传'}
            </Descriptions.Item>
            <Descriptions.Item label="甲基化数据">
              {selectedTask.methylation_path ? '已上传' : '未上传'}
            </Descriptions.Item>
            <Descriptions.Item label="CNV数据">
              {selectedTask.cnv_path ? '已上传' : '未上传'}
            </Descriptions.Item>
            <Descriptions.Item label="错误信息" span={2}>
              {selectedTask.error_message || '无'}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(selectedTask.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="完成时间">
              {selectedTask.completed_at ? new Date(selectedTask.completed_at).toLocaleString('zh-CN') : '未完成'}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default Admin;
