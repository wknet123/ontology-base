import { useEffect, useState } from 'react'
import { api } from '../api'
const EMPTY = { kind: 'upload', name: '', domain_id: '', config: '{}' }
export default function Sources() {
  const [kinds, setKinds] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [form, setForm] = useState<any>(EMPTY)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [msg, setMsg] = useState('')
  const load = () => { api.sourceKinds().then(setKinds); api.sources().then(setSources); api.domains().then(setDomains) }
  useEffect(load, [])
  const startNew = () => { setForm(EMPTY); setEditingId(null); setMsg('') }
  const startEdit = (s: any) => { setForm({ kind: s.kind, name: s.name, domain_id: s.domain_id || '', config: JSON.stringify(s.config || {}, null, 2) }); setEditingId(s.id); setMsg('') }
  const submit = async () => {
    let config: any = {}
    try { config = JSON.parse(form.config || '{}') } catch { setMsg('config 不是合法 JSON'); return }
    const payload = { kind: form.kind, name: form.name, domain_id: form.domain_id || null, config }
    try {
      if (editingId) { await api.updateSource(editingId, payload); setMsg('已更新') } else { await api.createSource(payload); setMsg('已创建') }
      startNew(); load()
    } catch (e) { setMsg(String(e)) }
  }
  const del = async (s: any) => { if (window.confirm(`删除来源「${s.name}」？其文档/映射/目录将级联删除。`)) { await api.deleteSource(s.id); load() } }
  return (<div className='space-y-6'>
    <h1 className='text-xl font-semibold'>数据接入</h1>
    <div className='grid md:grid-cols-4 gap-3'>{kinds.map(k => (<div key={k.kind} className='rounded-lg border border-slate-800 bg-slate-900 p-3'><div className='font-medium'>{k.name}</div><div className='text-xs text-slate-400 mt-1'>{k.description}</div><div className='text-xs mt-2 text-amber-400'>{k.status === 'planned' ? '待实现' : '可用'}</div></div>))}</div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3'>
      <div className='text-sm font-medium'>{editingId ? '编辑来源' : '新建来源'}</div>
      <div className='flex flex-wrap gap-2'>
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.kind} disabled={!!editingId} onChange={e => setForm({ ...form, kind: e.target.value })}>{kinds.map(k => <option key={k.kind} value={k.kind}>{k.name}</option>)}</select>
        <input className='bg-slate-800 rounded px-2 py-1 text-sm' placeholder='来源名称' value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.domain_id} onChange={e => setForm({ ...form, domain_id: e.target.value })}><option value=''>不绑定领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      </div>
      <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={5} placeholder='config JSON：url/schema/folder_token/doc_tokens/app_id...' value={form.config} onChange={e => setForm({ ...form, config: e.target.value })} />
      <div className='flex gap-2'>
        <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={submit} disabled={!form.name}>{editingId ? '保存修改' : '创建'}</button>
        {editingId && <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={startNew}>取消编辑</button>}
      </div>
      {msg && <div className='text-xs text-slate-400'>{msg}</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>已接入来源</div>
      <table className='w-full text-sm'><thead><tr className='text-slate-400 text-left'><th className='py-1'>名称</th><th>类型</th><th>状态</th><th></th></tr></thead><tbody>
        {sources.map(s => (<tr key={s.id} className='border-t border-slate-800'><td className='py-2'>{s.name}</td><td>{s.kind}</td><td>{s.status}</td><td className='text-right space-x-2'><button className='text-indigo-400 text-xs' onClick={() => startEdit(s)}>编辑</button><button className='text-red-400 text-xs' onClick={() => del(s)}>删除</button></td></tr>))}
      </tbody></table>
    </div>
  </div>)
}
