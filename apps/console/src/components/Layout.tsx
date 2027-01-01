import { Layout, Menu } from 'antd'
import { DashboardOutlined, DatabaseOutlined, ApartmentOutlined, SearchOutlined, PartitionOutlined, SafetyCertificateOutlined, SettingOutlined, ConsoleSqlOutlined, BulbOutlined } from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
const { Sider, Content } = Layout
const items = [
  { key: '/', icon: <DashboardOutlined />, label: '总览' },
  { key: '/sources', icon: <DatabaseOutlined />, label: '数据接入' },
  { key: '/ontology', icon: <ApartmentOutlined />, label: '本体管理' },
  { key: '/search', icon: <SearchOutlined />, label: '本体检索' },
  { key: '/query', icon: <ConsoleSqlOutlined />, label: '数据问答' },
  { key: '/semantic-rules', icon: <BulbOutlined />, label: '语义规则' },
  { key: '/graph', icon: <PartitionOutlined />, label: '本体图谱' },
  { key: '/governance', icon: <SafetyCertificateOutlined />, label: '治理认证' },
  { key: '/settings', icon: <SettingOutlined />, label: '设置' },
]
export default function AppLayout({ children }: { children: ReactNode }) {
  const nav = useNavigate()
  const loc = useLocation()
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider theme='dark' width={220} style={{ background: '#0b1220' }}>
        <div style={{ color: '#fff', padding: '18px 16px', fontWeight: 600, fontSize: 16 }}>Ontology Base</div>
        <Menu theme='dark' mode='inline' selectedKeys={[loc.pathname]} items={items} onClick={({ key }) => nav(key)} style={{ background: 'transparent' }} />
      </Sider>
      <Layout>
        <Content style={{ padding: 24, overflow: 'auto', background: '#0b1220' }}>{children}</Content>
      </Layout>
    </Layout>
  )
}
