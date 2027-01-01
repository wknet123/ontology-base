import { useEffect, useState } from 'react'
import { Select, Input, Card, Table, Typography, App, Alert, Space } from 'antd'
import { api } from '../api'
const { Title } = Typography
export default function Query() {
  const { message } = App.useApp()
  const [sources, setSources] = useState<any[]>([])
  const [sourceId, setSourceId] = useState('')
  const [q, setQ] = useState('')
  const [res, setRes] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.sources().then(s => setSources(s.filter((x: any) => x.kind === 'database'))) }, [])
  const run = async () => { if (!q || !sourceId) { message.warning('请选择来源并输入问题'); return } setBusy(true); try { setRes(await api.query(q, sourceId)) } catch (e) { message.error(String(e)) } setBusy(false) }
  return (<div>
    <Title level={4}>数据问答 · Text-to-SQL</Title>
    <Alert type='info' showIcon style={{ marginBottom: 16 }} message='基于本体生成 SQL 查询业务库（只读），结果与 auto-ontology 一致' />
    <Space wrap style={{ marginBottom: 16 }}>
      <Select placeholder='选择数据库来源' style={{ width: 220 }} value={sourceId || undefined} onChange={setSourceId} options={sources.map(s => ({ value: s.id, label: s.name }))} />
      <Input.Search placeholder='如：客户有多少？订单总数量？平均单价？' style={{ width: 380 }} enterButton='查询' value={q} onChange={e => setQ(e.target.value)} onSearch={run} loading={busy} />
    </Space>
    {res && <Card>
      {res.ok ? <div>
        <div style={{ marginBottom: 8 }}>SQL：<code style={{ background: '#0b1220', padding: '2px 6px', borderRadius: 4 }}>{res.sql}</code></div>
        {res.explanation && <div style={{ color: '#94a3b8', fontSize: 12, marginBottom: 8 }}>{res.explanation}</div>}
        <Table size='small' rowKey={(_: any, i: any) => i} dataSource={res.rows} columns={res.columns.map((c: string) => ({ title: c, dataIndex: c, render: (v: any) => String(v ?? '') }))} pagination={{ pageSize: 20, hideOnSinglePage: true }} scroll={{ x: 'max-content' }} />
        <div style={{ fontSize: 12, color: '#64748b', marginTop: 8 }}>{res.row_count} 行</div>
      </div> : <Alert type='error' message='查询失败' description={res.error} />}
    </Card>}
  </div>)
}
