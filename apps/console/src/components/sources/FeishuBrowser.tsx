import { useEffect, useState } from 'react'
import { Modal, Tree, Button, App, Empty } from 'antd'
import { api } from '../../api'
export default function FeishuBrowser({ source, onClose }: any) {
  const { message } = App.useApp()
  const [treeData, setTreeData] = useState<any[]>([])
  const [preview, setPreview] = useState<any>(null)
  useEffect(() => { api.feishuRoot(source.id).then((r: any) => setTreeData(r.children.map((n: any) => ({ key: n.token, title: n.name, isLeaf: n.type !== 'folder', type: n.type })))).catch(e => message.error(String(e))) }, [])
  const onLoad = async (node: any) => { const ch = await api.feishuTree(source.id, node.key); return ch.map((n: any) => ({ key: n.token, title: n.name, isLeaf: n.type !== 'folder', type: n.type })) }
  const onSelect = async (_: any, info: any) => { const n = info.node; if (n.isLeaf) { setPreview({ name: n.title, content: '加载中…' }); try { const p = await api.feishuPreview(source.id, n.key, n.type); setPreview({ name: n.title, content: p.content }) } catch (e) { setPreview({ name: n.title, content: String(e) }) } } }
  return (<Modal open title={`飞书目录 · ${source.name}`} onCancel={onClose} width={860} footer={<Button onClick={onClose}>关闭</Button>}>
    <div style={{ display: 'flex', gap: 16 }}>
      <div style={{ width: 320, maxHeight: 480, overflow: 'auto' }}>
        {treeData.length ? <Tree loadData={onLoad} onSelect={onSelect} treeData={treeData} /> : <Empty description='空目录' />}
      </div>
      <div style={{ flex: 1, maxHeight: 480, overflow: 'auto' }}>
        {!preview ? <div style={{ color: '#64748b' }}>点击文件预览内容</div> : <div><div style={{ fontWeight: 600, marginBottom: 8 }}>📄 {preview.name}</div><pre style={{ fontSize: 12, whiteSpace: 'pre-wrap', background: '#0b1220', padding: 12, borderRadius: 8 }}>{preview.content}</pre></div>}
      </div>
    </div>
  </Modal>)
}
