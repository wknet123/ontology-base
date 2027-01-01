import { useState } from 'react'
import { api } from '../../api'
export default function EditModal({ source, domains, onClose, onSaved }: any) {
  const [name, setName] = useState(source.name)
  const [domainId, setDomainId] = useState(source.domain_id || '')
  const [config, setConfig] = useState(JSON.stringify(source.config || {}, null, 2))
  const [err, setErr] = useState('')
  const save = async () => {
    let cfg: any; try { cfg = JSON.parse(config || '{}') } catch { setErr('config 不是合法 JSON'); return }
    try { await api.updateSource(source.id, { name, domain_id: domainId || null, config: cfg }); onSaved() } catch (e) { setErr(String(e)) }
  }
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg p-5 w-[36rem] max-w-full space-y-3' onClick={e => e.stopPropagation()}>
      <div className='text-sm font-medium'>编辑来源 · {source.kind}</div>
      <div className='flex gap-2'>
        <input className='bg-slate-800 rounded px-2 py-1 text-sm flex-1' value={name} onChange={e => setName(e.target.value)} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>不绑定领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      </div>
      <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={8} value={config} onChange={e => setConfig(e.target.value)} />
      {err && <div className='text-xs text-red-400'>{err}</div>}
      <div className='flex gap-2 justify-end'><button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>取消</button><button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={save}>保存</button></div>
    </div>
  </div>)
}
