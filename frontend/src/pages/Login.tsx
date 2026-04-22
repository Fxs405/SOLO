import React from 'react';
import { Form, Input, Button, Card, message, Layout, Row, Col, Typography } from 'antd';
import { UserOutlined, LockOutlined } from '@ant-design/icons';
import { Link, useNavigate } from 'react-router-dom';
import { authApi } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import type { LoginForm } from '@/types';

const { Title, Text } = Typography;

const Login: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = React.useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const onFinish = async (values: LoginForm) => {
    setLoading(true);
    try {
      const response = await authApi.login(values);
      const { access_token, user } = response.data;
      login(user, access_token);
      message.success('登录成功！');
      navigate('/dashboard');
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || '登录失败，请检查用户名和密码';
      message.error(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Layout style={{ minHeight: '100vh', background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }}>
      <Row justify="center" align="middle" style={{ minHeight: '100vh', padding: 20 }}>
        <Col xs={24} sm={20} md={16} lg={10} xl={8}>
          <div style={{ textAlign: 'center', marginBottom: 40 }}>
            <Title level={2} style={{ color: '#fff', marginBottom: 8 }}>
              🧬 多组学癌症辅助诊断系统
            </Title>
            <Text style={{ color: 'rgba(255,255,255,0.8)', fontSize: 16 }}>
              请登录您的账户
            </Text>
          </div>
          
          <Card 
            style={{ 
              borderRadius: 16, 
              boxShadow: '0 8px 32px rgba(0,0,0,0.2)',
            }}
            bodyStyle={{ padding: 40 }}
          >
            <Form
              form={form}
              name="login"
              onFinish={onFinish}
              autoComplete="off"
              size="large"
            >
              <Form.Item
                name="username"
                rules={[
                  { required: true, message: '请输入用户名' },
                  { min: 3, message: '用户名至少3个字符' }
                ]}
              >
                <Input 
                  prefix={<UserOutlined style={{ color: 'rgba(0,0,0,0.25)' }} />} 
                  placeholder="用户名"
                />
              </Form.Item>

              <Form.Item
                name="password"
                rules={[
                  { required: true, message: '请输入密码' },
                  { min: 6, message: '密码至少6个字符' }
                ]}
              >
                <Input.Password
                  prefix={<LockOutlined style={{ color: 'rgba(0,0,0,0.25)' }} />}
                  placeholder="密码"
                />
              </Form.Item>

              <Form.Item style={{ marginBottom: 8 }}>
                <Button 
                  type="primary" 
                  htmlType="submit" 
                  loading={loading}
                  style={{ width: '100%', height: 44, fontSize: 16 }}
                >
                  登 录
                </Button>
              </Form.Item>

              <div style={{ textAlign: 'center' }}>
                <Text>还没有账户？</Text>
                <Link to="/register" style={{ marginLeft: 4, fontWeight: 500 }}>
                  立即注册
                </Link>
              </div>
            </Form>

            <div style={{ marginTop: 24, paddingTop: 24, borderTop: '1px solid #f0f0f0' }}>
              <Text type="secondary" style={{ fontSize: 12 }}>
                <strong>测试账户：</strong><br/>
                管理员: admin / admin123 (请先调用 /api/auth/admin/init 初始化)
              </Text>
            </div>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Login;
