import { useEffect, useState } from 'react'
import { Modal, List, Tabs, Button, Tag, Empty } from 'antd'
import { api } from '../../api'
export default function DocumentBrowser({ source, onClose }: any) {
  const [docs, setDocs] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  const [instances, setInstances] = useState<any[]>([])
  useEffect(() => { api.documents(source.id).then(setDocs).catch(() => setDocs([])) }, [])
  const open = async (id: string) => { const d = await api.documentDetail(id); setDetail(d); api.documentInstances(id).then(setInstances).catch(() => setInstances([])) }
  return (<Modal open title={`已摄入文档 · ${source.name}`} onCancel={onClose} width={860} footer={<Button onClick={onClose}>关闭</Button>}>
    <div style={{ display: 'flex', gap: 16 }}>
      <div style={{ width: 280, maxHeight: 480, overflow: 'auto' }}>
        {docs.length ? <List size='small' dataSource={docs} renderItem={(d: any) => <List.Item style={{ cursor: 'pointer' }} onClick={() => open(d.id)}><List.Item.Meta title={d.title} description={`${d.chunks} 块`} /></List.Item>} /> : <Empty description='暂无摄入文档' />}
      </div>
      <div style={{ flex: 1, maxHeight: 480, overflow: 'auto' }}>
        {!detail ? <div style={{ color: '#64748b' }}>点击文档查看正文与抽取实例</div> : <Tabs items={[
          { key: 'content', label: `正文 ${detail.chunks.length} 块`, children: <div>{detail.chunks.map((c: any) => <div key={c.seq} style={{ background: '#0b1220', padding: 12, borderRadius: 8, marginBottom: 8 }}><div style={{ fontSize: 12, color: '#64748b' }}>#{c.seq} {c.heading_path}{c.page ? ` · 第${c.page}页` : ''}</div><pre style={{ fontSize: 12, whiteSpace: 'pre-wrap', margin: 0 }}>{c.text}</pre></div>)}</div> },
          { key: 'entities', label: `抽取实例 ${instances.length}`, children: instances.length ? <div>{instances.map((i: any) => <div key={i.id} style={{ background: '#0b1220', padding: 12, borderRadius: 8, marginBottom: 8, fontSize: 12 }}><div style={{ fontSize: 14 }}>{i.natural_key} <Tag>{i.concept}</Tag> conf {i.confidence}</div><div style={{ color: '#94a3b8', marginTop: 4 }}>{Object.entries(i.attrs || {}).map(([k, v]) => `${k}: ${v}`).join('；')}</div></div>)}</div> : <Empty description='无抽取实例' /> },
        ]} />}
      </div>
    </div>
  </Modal>)
}
