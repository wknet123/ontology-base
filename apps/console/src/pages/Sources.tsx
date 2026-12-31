import { useEffect, useState } from 'react'
import { api } from '../api'
export default function Sources() {
  const [kinds, setKinds] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [form, setForm] = useState({ kind: 'upload', name: '', domain_id: '' })
  const [msg, setMsg] = useState('')
  const load = () => { api.sourceKinds().then(setKinds); api.sources().then(setSources); api.domains().then(setDomains) }
  useEffect(load, [])
  const submit = async () => { try { await api.createSource({ ...form, domain_id: form.domain_id || null }); setForm({ kind: 'upload', name: '', domain_id: '' }); setMsg('已创建'); load() } catch (e) { setMsg(String(e)) } }
  return (<div className='space-y-6'>
    <h1 className='text-xl font-semibold'>数据接入</h1>
    <div className='grid md:grid-cols-4 gap-3'>{kinds.map(k => (<div key={k.kind} className='rounded-lg border border-slate-800 bg-slate-900 p-3'><div className='font-medium'>{k.name}</div><div className='text-xs text-slate-400 mt-1'>{k.description}</div><div className='text-xs mt-2 text-amber-400'>{k.status === 'planned' ? 'M1 实现' : k.status}</div></div>))}</div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3'>
      <div className='text-sm font-medium'>新建来源</div>
      <div className='flex flex-wrap gap-2'>
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.kind} onChange={e => setForm({ ...form, kind: e.target.value })}>{kinds.map(k => <option key={k.kind} value={k.kind}>{k.name}</option>)}</select>
        <input className='bg-slate-800 rounded px-2 py-1 text-sm' placeholder='来源名称' value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.domain_id} onChange={e => setForm({ ...form, domain_id: e.target.value })}><option value=''>不绑定领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
        <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={submit} disabled={!form.name}>创建</button>
      </div>
      {msg && <div className='text-xs text-slate-400'>{msg}</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>已接入来源</div>
      <table className='w-full text-sm'><thead><tr className='text-slate-400 text-left'><th className='py-1'>名称</th><th>类型</th><th>状态</th></tr></thead><tbody>
        {sources.map(s => (<tr key={s.id} className='border-t border-slate-800'><td className='py-2'>{s.name}</td><td>{s.kind}</td><td>{s.status}</td></tr>))}
      </tbody></table>
    </div>
  </div>)
}
