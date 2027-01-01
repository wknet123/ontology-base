import { useState } from 'react'
import { Modal, Form, Input, Select, Button, App, Space } from 'antd'
import { api } from '../../api'
export default function EditModal({ source, domains, onClose, onSaved }: any) {
  const { message } = App.useApp()
  const [name, setName] = useState(source.name)
  const [domainId, setDomainId] = useState(source.domain_id || '')
  const [config, setConfig] = useState(JSON.stringify(source.config || {}, null, 2))
  const [test, setTest] = useState<any>(null)
  const actionable = source.kind === 'database' || source.kind === 'feishu_drive'
  const parseCfg = () => JSON.parse(config || '{}')
  const save = async () => { try { await api.updateSource(source.id, { name, domain_id: domainId || null, config: parseCfg() }); onSaved() } catch (e) { message.error(String(e)) } }
  const doTest = async () => { setTest({ ok: null, msg: '保存并测试中…' }); try { await api.updateSource(source.id, { name, domain_id: domainId || null, config: parseCfg() }); const t = await api.testSource(source.id); setTest({ ok: t.ok, msg: t.ok ? `连接成功（${t.tables ?? t.files ?? 'token'} 个对象）` : (t.error || t.note) }) } catch (e) { setTest({ ok: false, msg: String(e) }) } }
  return (<Modal open title={`编辑来源 · ${source.kind}`} onCancel={onClose} width={620}
    footer={<Space>{actionable && <Button onClick={doTest} style={{ marginRight: 'auto' }}>测试连接</Button>}<Button onClick={onClose}>取消</Button><Button type='primary' onClick={save}>保存</Button></Space>}>
    <Form layout='vertical'>
      <Form.Item label='名称'><Input value={name} onChange={e => setName(e.target.value)} /></Form.Item>
      <Form.Item label='领域'><Select allowClear value={domainId || undefined} onChange={v => setDomainId(v || '')} options={domains.map((d: any) => ({ value: d.id, label: d.display_name }))} /></Form.Item>
      <Form.Item label='config JSON'><Input.TextArea rows={8} value={config} onChange={e => setConfig(e.target.value)} style={{ fontFamily: 'monospace' }} /></Form.Item>
    </Form>
    {test && <div style={{ fontSize: 12, color: test.ok === true ? '#4ade80' : test.ok === false ? '#f87171' : '#94a3b8' }}>{test.ok === true ? '✓ ' : test.ok === false ? '✗ ' : '⏳ '}{test.msg}</div>}
  </Modal>)
}
