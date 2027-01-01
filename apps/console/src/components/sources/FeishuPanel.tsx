import { useState } from 'react'
import { Form, Input, Select, Button, Radio, App } from 'antd'
import { api } from '../../api'
export default function FeishuPanel({ domains, reload, onDone }: any) {
  const { message } = App.useApp()
  const [f, setF] = useState<any>({ name: '', domain_id: '', mode: 'folder', folder_token: '', doc_tokens: '', doc_type: 'docx', app_id: '', app_secret: '' })
  const [busy, setBusy] = useState(false)
  const set = (k: string, v: any) => setF({ ...f, [k]: v })
  const submit = async () => {
    if (!f.name) { message.warning('请填写来源名称'); return }
    if (f.mode === 'folder' && !f.folder_token) { message.warning('请填写文件夹 folder_token'); return }
    if (f.mode === 'doc' && !f.doc_tokens.trim()) { message.warning('请填写至少一个文档 token'); return }
    setBusy(true)
    try {
      const cfg: any = {}
      if (f.app_id) cfg.app_id = f.app_id
      if (f.app_secret) cfg.app_secret = f.app_secret
      if (f.mode === 'folder') cfg.folder_token = f.folder_token.trim()
      else cfg.doc_tokens = f.doc_tokens.split('\n').map((s: string) => s.trim()).filter(Boolean).map((t: string) => ({ token: t, type: f.doc_type }))
      const s = await api.createSource({ kind: 'feishu_drive', name: f.name, domain_id: f.domain_id || null, config: cfg })
      const t = await api.testSource(s.id)
      t.ok ? message.success(`连接成功（${t.files ?? 'token'} 个对象）`) : message.error(t.error)
      reload(); onDone?.()
    } catch (e) { message.error(String(e)) }
    setBusy(false)
  }
  return (<Form layout='vertical'>
    <Form.Item label='来源名称' required><Input value={f.name} onChange={e => set('name', e.target.value)} /></Form.Item>
    <Form.Item label='领域'><Select allowClear value={f.domain_id || undefined} onChange={v => set('domain_id', v || '')} options={domains.map((d: any) => ({ value: d.id, label: d.display_name }))} /></Form.Item>
    <Form.Item label='模式'><Radio.Group value={f.mode} onChange={e => set('mode', e.target.value)} optionType='button' options={[{ value: 'folder', label: '文件夹模式' }, { value: 'doc', label: '文档 token 模式' }]} /></Form.Item>
    {f.mode === 'folder' ? <Form.Item label='文件夹 folder_token'><Input value={f.folder_token} onChange={e => set('folder_token', e.target.value)} /></Form.Item>
      : <><Form.Item label='文档 token（每行一个）'><Input.TextArea rows={3} value={f.doc_tokens} onChange={e => set('doc_tokens', e.target.value)} /></Form.Item>
        <Form.Item label='文档类型'><Select value={f.doc_type} onChange={v => set('doc_type', v)} options={[{ value: 'docx', label: 'docx（原生文档）' }, { value: 'file', label: 'file（上传文件）' }]} /></Form.Item></>}
    <Form.Item label='app_id（可选，默认用 env）'><Input value={f.app_id} onChange={e => set('app_id', e.target.value)} /></Form.Item>
    <Form.Item label='app_secret（可选）'><Input.Password value={f.app_secret} onChange={e => set('app_secret', e.target.value)} /></Form.Item>
    <Button type='primary' loading={busy} onClick={submit}>创建并测试</Button>
  </Form>)
}
