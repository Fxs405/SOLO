import React from 'react';
import { Form, Input, Button, Card, message, Layout, Row, Col, Typography } from 'antd';
import { UserOutlined, LockOutlined, MailOutlined, IdcardOutlined } from '@ant-design/icons';
import { Link, useNavigate } from 'react-router-dom';
import { authApi } from '@/services/api';
import type { RegisterForm } from '@/types';

const { Title, Text } = Typography;

const Register: React.FC = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = React.useState(false);
  const navigate = useNavigate();

  const onFinish = async (values: RegisterForm & { confirm_password: string }) => {
    const { confirm_password, ...registerData } = values;
    
    if (registerData.password !== confirm_password) {
      message.error('两次输入的密码不一致');
      return;
    }

    setLoading(true);
    try {
      await authApi.register(registerData);
      message.success('注册成功！请登录');
      navigate('/login');
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || '注册失败，请稍后重试';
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
              创建您的账户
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
              name="register"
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
                name="email"
                rules={[
                  { required: true, message: '请输入邮箱' },
                  { type: 'email', message: '请输入有效的邮箱地址' }
                ]}
              >
                <Input 
                  prefix={<MailOutlined style={{ color: 'rgba(0,0,0,0.25)' }} />} 
                  placeholder="邮箱"
                />
              </Form.Item>

              <Form.Item
                name="full_name"
                rules={[
                  { max: 100, message: '姓名最多100个字符' }
                ]}
              >
                <Input 
                  prefix={<IdcardOutlined style={{ color: 'rgba(0,0,0,0.25)' }} />} 
                  placeholder="姓名（可选）"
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

              <Form.Item
                name="confirm_password"
                dependencies={['password']}
                rules={[
                  { required: true, message: '请确认密码' },
                  ({ getFieldValue }) => ({
                    validator(_, value) {
                      if (!value || getFieldValue('password') === value) {
                        return Promise.resolve();
                      }
                      return Promise.reject(new Error('两次输入的密码不一致'));
                    },
                  }),
                ]}
              >
                <Input.Password
                  prefix={<LockOutlined style={{ color: 'rgba(0,0,0,0.25)' }} />}
                  placeholder="确认密码"
                />
              </Form.Item>

              <Form.Item style={{ marginBottom: 8 }}>
                <Button 
                  type="primary" 
                  htmlType="submit" 
                  loading={loading}
                  style={{ width: '100%', height: 44, fontSize: 16 }}
                >
                  注 册
                </Button>
              </Form.Item>

              <div style={{ textAlign: 'center' }}>
                <Text>已有账户？</Text>
                <Link to="/login" style={{ marginLeft: 4, fontWeight: 500 }}>
                  立即登录
                </Link>
              </div>
            </Form>
          </Card>
        </Col>
      </Row>
    </Layout>
  );
};

export default Register;
