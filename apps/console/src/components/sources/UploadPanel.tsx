import { useState, useRef } from 'react'
import { Upload, Select, Button, Progress, App, Card, Space, Input } from 'antd'
import { InboxOutlined } from '@ant-design/icons'
import { api, getToken } from '../../api'
export default function UploadPanel({ domains, reload, onDone }: any) {
  const { message } = App.useApp()
  const [file, setFile] = useState<File | null>(null)
  const [domainId, setDomainId] = useState('')
  const [lo, setLo] = useState('')
  const [status, setStatus] = useState('idle')
  const [percent, setPercent] = useState(0)
  const [result, setResult] = useState<any>(null)
  const xhrRef = useRef<XMLHttpRequest | null>(null)
  const submit = () => {
    if (!file || !domainId) { message.warning('请选择文件与领域'); return }
    const fd = new FormData(); fd.append('file', file); fd.append('domain_id', domainId); fd.append('source_name', 'upload'); if (lo) fd.append('light_ontology', lo)
    const xhr = new XMLHttpRequest(); xhrRef.current = xhr
    xhr.open('POST', '/api/v1/upload'); xhr.setRequestHeader('Authorization', `Bearer ${getToken()}`)
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) { const p = Math.round(e.loaded / e.total * 100); setPercent(p); if (p >= 100) setStatus('extracting') } }
    xhr.onload = () => { if (xhr.status >= 200 && xhr.status < 300) { setResult(JSON.parse(xhr.responseText)); setStatus('done'); message.success('上传抽取完成，请预览确认') } else { setStatus('error'); message.error(`${xhr.status} ${xhr.responseText}`) } }
    xhr.onerror = () => { setStatus('error'); message.error('上传失败') }
    xhr.onabort = () => setStatus('cancelled')
    setStatus('uploading'); setPercent(0); setResult(null); xhr.send(fd)
  }
  const cancel = async () => { if (status === 'uploading' || status === 'extracting') xhrRef.current?.abort(); else if (status === 'done' && result?.document_id) { await api.deleteDocument(result.document_id, true); message.success('已取消并删除文档'); setStatus('idle'); setResult(null); setFile(null); reload() } }
  const confirm = () => { setStatus('idle'); setResult(null); setFile(null); setPercent(0); reload(); onDone?.() }
  const working = status === 'uploading' || status === 'extracting'
  return (<div>
    <Upload.Dragger beforeUpload={f => { setFile(f as any); return false }} showUploadList={false} disabled={working} accept='.pdf,.docx,.md,.txt'>
      <p className='ant-upload-drag-icon'><InboxOutlined /></p>
      <p className='ant-upload-text'>{file ? file.name : '点击或拖拽文件到此区域上传'}</p>
      <p className='ant-upload-hint'>支持 PDF / DOCX / MD / TXT</p>
    </Upload.Dragger>
    <Space style={{ marginTop: 16 }} wrap>
      <Select placeholder='选择领域' style={{ width: 200 }} value={domainId || undefined} onChange={setDomainId} disabled={working} options={domains.map((d: any) => ({ value: d.id, label: d.display_name }))} />
      {status === 'idle' && <Button type='primary' onClick={submit} disabled={!file || !domainId}>上传并抽取</Button>}
      {working && <Button danger onClick={cancel}>取消</Button>}
    </Space>
    {status === 'idle' && <Input.TextArea style={{ marginTop: 12 }} rows={3} placeholder='可选：轻本体 YAML（留空用该领域已存轻本体）' value={lo} onChange={e => setLo(e.target.value)} />}
    {working && <div style={{ marginTop: 16 }}><Progress percent={percent} status={status === 'extracting' ? 'active' : 'normal'} /><div style={{ color: '#94a3b8', fontSize: 12 }}>{status === 'uploading' ? `上传中 ${percent}%` : '上传完成，服务端解析抽取中…'}</div></div>}
    {status === 'done' && result && <Card size='small' style={{ marginTop: 16 }} title='✓ 抽取完成 · 预览'>
      <div style={{ fontSize: 12, marginBottom: 8 }}>文档：{result.document_id}</div>
      <Space wrap>{Object.entries(result.stats || {}).filter(([k]) => k !== 'errors').map(([k, v]) => <span key={k}>{k}: <b>{String(v)}</b></span>)}</Space>
      <div style={{ marginTop: 12 }}><Space><Button type='primary' onClick={confirm}>确认保留</Button><Button onClick={cancel}>取消并删除</Button></Space></div>
    </Card>}
    {(status === 'error' || status === 'cancelled') && <div style={{ marginTop: 12, color: '#f87171' }}>{status === 'cancelled' ? '已取消' : '上传出错'} <Button type='link' size='small' onClick={() => setStatus('idle')}>重试</Button></div>}
  </div>)
}
