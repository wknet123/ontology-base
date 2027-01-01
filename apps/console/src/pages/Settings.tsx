import { useState } from 'react'
import { Card, Input, Button, Typography, App, Descriptions, Space } from 'antd'
import { api, getToken, setToken } from '../api'
const { Title } = Typography
export default function Settings() {
  const { message } = App.useApp()
  const [token, setTokenState] = useState(getToken())
  const [health, setHealth] = useState<any>(null)
  const save = () => { setToken(token); message.success('已保存到浏览器本地') }
  const check = async () => { try { setHealth(await api.health()) } catch (e) { setHealth({ error: String(e) }) } }
  return (<div style={{ maxWidth: 680 }}>
    <Title level={4}>设置</Title>
    <Card size='small' title='API Token' style={{ marginBottom: 16 }}>
      <Space.Compact style={{ width: '100%' }}><Input value={token} onChange={e => setTokenState(e.target.value)} /><Button type='primary' onClick={save}>保存</Button></Space.Compact>
      <div style={{ fontSize: 12, color: '#64748b', marginTop: 8 }}>默认开发 Token：ontology-dev-token（见 .env）</div>
    </Card>
    <Card size='small' title='服务健康' style={{ marginBottom: 16 }}>
      <Button onClick={check}>检查 core-api</Button>
      {health && <pre style={{ fontSize: 12, background: '#0b1220', padding: 12, borderRadius: 8, marginTop: 12 }}>{JSON.stringify(health, null, 2)}</pre>}
    </Card>
    <Card size='small' title='MCP 接入'>
      <Descriptions column={1} size='small'>
        <Descriptions.Item label='Streamable HTTP'>http://&lt;host&gt;:3103/mcp</Descriptions.Item>
        <Descriptions.Item label='工具'>check_readiness / list_domains / search_ontology / get_concept / list_sources</Descriptions.Item>
      </Descriptions>
    </Card>
  </div>)
}
