import { useEffect, useState } from 'react'
import { api } from '../../api'
function Tree({ nodes, level, expanded, childrenMap, onToggle, onFile }: any) {
  return (<>{nodes.map((n: any) => (
    <div key={n.token}>
      <div style={{ paddingLeft: level * 16 }} className='flex items-center gap-1 py-0.5 text-sm hover:bg-slate-800 rounded cursor-pointer'>
        {n.type === 'folder'
          ? <span onClick={() => onToggle(n.token)} className='text-amber-300'>{expanded.has(n.token) ? '▼' : '▶'} 📁 {n.name}</span>
          : <span onClick={() => onFile(n)} className='text-slate-300'>📄 {n.name}<span className='text-xs text-slate-500 ml-1'>{n.type}</span></span>}
      </div>
      {n.type === 'folder' && expanded.has(n.token) && childrenMap[n.token] && <Tree nodes={childrenMap[n.token]} level={level + 1} expanded={expanded} childrenMap={childrenMap} onToggle={onToggle} onFile={onFile} />}
    </div>))}</>)
}
export default function FeishuBrowser({ source, onClose, notify }: any) {
  const [root, setRoot] = useState('')
  const [expanded, setExpanded] = useState<Set<string>>(new Set())
  const [childrenMap, setChildrenMap] = useState<any>({})
  const [preview, setPreview] = useState<any>(null)
  useEffect(() => { api.feishuRoot(source.id).then((r: any) => { setRoot(r.root_token); setChildrenMap({ [r.root_token]: r.children }); setExpanded(new Set([r.root_token])) }).catch(e => notify({ ok: false, msg: String(e) })) }, [])
  const toggle = async (token: string) => {
    const n = new Set(expanded)
    if (n.has(token)) { n.delete(token); setExpanded(n); return }
    n.add(token); setExpanded(n)
    if (!childrenMap[token]) { try { const ch = await api.feishuTree(source.id, token); setChildrenMap((m: any) => ({ ...m, [token]: ch })) } catch (e) { notify({ ok: false, msg: String(e) }) } }
  }
  const onFile = async (n: any) => { setPreview({ name: n.name, content: '加载中…', type: n.type }); try { const p = await api.feishuPreview(source.id, n.token, n.type); setPreview({ name: n.name, content: p.content, type: p.type }) } catch (e) { setPreview({ name: n.name, content: String(e), type: n.type }) } }
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg w-[60rem] max-w-full h-[80vh] flex flex-col' onClick={e => e.stopPropagation()}>
      <div className='flex items-center justify-between p-4 border-b border-slate-800'>
        <div className='text-sm font-medium'>飞书目录 · {source.name}</div>
        <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>关闭</button>
      </div>
      <div className='flex flex-1 overflow-hidden'>
        <div className='w-80 border-r border-slate-800 overflow-auto p-3'>
          {root && childrenMap[root] ? <Tree nodes={childrenMap[root]} level={0} expanded={expanded} childrenMap={childrenMap} onToggle={toggle} onFile={onFile} /> : <div className='text-slate-500 text-sm'>加载目录…</div>}
        </div>
        <div className='flex-1 overflow-auto p-4'>
          {!preview ? <div className='text-slate-500 text-sm'>点击文件预览内容</div> : (<div>
            <div className='text-sm font-medium mb-2'>📄 {preview.name} <span className='text-xs text-slate-500'>{preview.type}</span></div>
            <pre className='text-xs text-slate-300 whitespace-pre-wrap bg-slate-950 rounded p-3 border border-slate-800'>{preview.content}</pre>
          </div>)}
        </div>
      </div>
      <div className='p-3 border-t border-slate-800 text-xs text-slate-500'>从已授权根目录/配置文件夹展开；点击文件夹懒加载子项，点击文件预览。同步请在来源列表点「同步」。</div>
    </div>
  </div>)
}
