import { useState } from 'react'
import { Form, Input, Select, Button, Switch, App } from 'antd'
import { api } from '../../api'
export default function DatabasePanel({ domains, reload, onDone }: any) {
  const { message } = App.useApp()
  const [f, setF] = useState<any>({ name: '', domain_id: '', dbtype: 'postgresql', host: '', port: '5432', db: '', user: '', password: '', schema: 'public' })
  const [advanced, setAdvanced] = useState(false)
  const [raw, setRaw] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k: string, v: any) => setF({ ...f, [k]: v })
  const submit = async () => {
    if (!f.name) { message.warning('请填写来源名称'); return }
    setBusy(true)
    try {
      const cfg = advanced ? JSON.parse(raw || '{}') : { url: `${f.dbtype === 'mysql' ? 'mysql+pymysql' : 'postgresql+psycopg'}://${f.user}:${f.password}@${f.host}:${f.port}/${f.db}`, schema: f.schema || 'public' }
      const s = await api.createSource({ kind: 'database', name: f.name, domain_id: f.domain_id || null, config: cfg })
      const t = await api.testSource(s.id)
      t.ok ? message.success(`连接成功（${t.tables} 张表）`) : message.error(t.error)
      reload(); onDone?.()
    } catch (e) { message.error(String(e)) }
    setBusy(false)
  }
  return (<Form layout='vertical'>
    <Form.Item label='来源名称' required><Input value={f.name} onChange={e => set('name', e.target.value)} /></Form.Item>
    <Form.Item label='领域'><Select allowClear value={f.domain_id || undefined} onChange={v => set('domain_id', v || '')} options={domains.map((d: any) => ({ value: d.id, label: d.display_name }))} /></Form.Item>
    <Form.Item label='数据库类型'><Select value={f.dbtype} onChange={v => set('dbtype', v)} options={[{ value: 'postgresql', label: 'PostgreSQL' }, { value: 'mysql', label: 'MySQL' }]} /></Form.Item>
    {!advanced && <><Form.Item label='主机'><Input value={f.host} onChange={e => set('host', e.target.value)} /></Form.Item>
      <Form.Item label='端口'><Input value={f.port} onChange={e => set('port', e.target.value)} /></Form.Item>
      <Form.Item label='数据库名'><Input value={f.db} onChange={e => set('db', e.target.value)} /></Form.Item>
      <Form.Item label='用户'><Input value={f.user} onChange={e => set('user', e.target.value)} /></Form.Item>
      <Form.Item label='密码'><Input.Password value={f.password} onChange={e => set('password', e.target.value)} /></Form.Item>
      <Form.Item label='Schema'><Input value={f.schema} onChange={e => set('schema', e.target.value)} /></Form.Item></>}
    {advanced && <Form.Item label='config JSON'><Input.TextArea rows={4} value={raw} onChange={e => setRaw(e.target.value)} /></Form.Item>}
    <Form.Item><Switch checked={advanced} onChange={setAdvanced} /> <span style={{ marginLeft: 8 }}>高级（raw JSON）</span></Form.Item>
    <Button type='primary' loading={busy} onClick={submit}>创建并测试</Button>
  </Form>)
}
