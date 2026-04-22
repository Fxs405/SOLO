import React, { ReactNode } from 'react';
import { Layout as AntLayout, Menu, Button, Dropdown, Avatar, Tag } from 'antd';
import {
  DashboardOutlined,
  UploadOutlined,
  DatabaseOutlined,
  ApiOutlined,
  FileTextOutlined,
  BarChartOutlined,
  SettingOutlined,
  LogoutOutlined,
  UserOutlined,
  SafetyOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';

const { Header, Sider, Content } = AntLayout;

interface LayoutProps {
  children: ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout, isAdmin } = useAuth();

  const menuItems = [
    {
      key: '/dashboard',
      icon: <DashboardOutlined />,
      label: '工作台',
      onClick: () => navigate('/dashboard'),
    },
    {
      key: '/data-inflow',
      icon: <UploadOutlined />,
      label: '数据流入',
      onClick: () => navigate('/data-inflow'),
    },
    {
      key: '/processing',
      icon: <DatabaseOutlined />,
      label: '数据处理',
      onClick: () => navigate('/processing'),
    },
    {
      key: '/inference',
      icon: <ApiOutlined />,
      label: '模型推理',
      onClick: () => navigate('/inference'),
    },
    {
      key: '/explanation',
      icon: <FileTextOutlined />,
      label: '结果解释',
      onClick: () => navigate('/explanation'),
    },
    {
      key: '/results',
      icon: <BarChartOutlined />,
      label: '结果展示',
      onClick: () => navigate('/results'),
    },
  ];

  if (isAdmin) {
    menuItems.push({
      key: '/admin',
      icon: <SafetyOutlined />,
      label: '管理后台',
      onClick: () => navigate('/admin'),
    });
  }

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: user?.username,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: () => {
        logout();
        navigate('/login');
      },
    },
  ];

  return (
    <AntLayout style={{ minHeight: '100vh' }}>
      <Header style={{ 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between',
        padding: '0 24px',
        background: '#001529'
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <div style={{ 
            color: '#fff', 
            fontSize: 20, 
            fontWeight: 'bold',
            marginRight: 48 
          }}>
            🧬 多组学癌症辅助诊断系统
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          {user && (
            <>
              <Tag color={user.is_admin ? 'gold' : 'blue'}>
                {user.is_admin ? '管理员' : '普通用户'}
              </Tag>
              <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
                <Button type="text" style={{ color: '#fff', display: 'flex', alignItems: 'center' }}>
                  <Avatar icon={<UserOutlined />} size="small" style={{ marginRight: 8 }} />
                  {user.username}
                </Button>
              </Dropdown>
            </>
          )}
        </div>
      </Header>
      <AntLayout>
        <Sider width={200} style={{ background: '#001529' }}>
          <Menu
            mode="inline"
            selectedKeys={[location.pathname]}
            style={{ height: '100%', borderRight: 0 }}
            items={menuItems}
            theme="dark"
          />
        </Sider>
        <Content style={{ margin: 16, padding: 24, background: '#fff', borderRadius: 8, minHeight: 280 }}>
          {children}
        </Content>
      </AntLayout>
    </AntLayout>
  );
};

export default Layout;
