import { useEffect, useState } from 'react'
import { api } from '../api'
export default function Governance() {
  const [queue, setQueue] = useState<any>(null)
  const [aligns, setAligns] = useState<any[]>([])
  const [concepts, setConcepts] = useState<any[]>([])
  const load = () => { api.reviewQueue().then(setQueue); api.alignments().then(setAligns); api.concepts().then(setConcepts) }
  useEffect(load, [])
  const certConcept = async (id: string) => { await api.certify({ subject_type: 'concept', subject_id: id, state: 'certified', actor: 'console' }); load() }
  const revokeConcept = async (id: string) => { await api.revoke({ subject_type: 'concept', subject_id: id, actor: 'console', note: 'console revoke' }); load() }
  const certAlign = async (id: string) => { await api.certifyAlignment(id, 'certified'); load() }
  const revokeAlign = async (id: string) => { await api.revokeAlignment(id); load() }
  const certified = concepts.filter(c => c.cert_state === 'certified')
  return (<div className='space-y-6'>
    <h1 className='text-xl font-semibold'>治理认证</h1>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>待审概念（draft）</div>
      {queue?.concepts?.length ? queue.concepts.map((c: any) => (<div key={c.id} className='flex justify-between items-center border-t border-slate-800 py-2 text-sm'><span>{c.name} <span className='text-slate-500'>{c.gen_status}</span></span><button className='bg-indigo-600 rounded px-3 py-1 text-xs' onClick={() => certConcept(c.id)}>认证</button></div>)) : <div className='text-slate-500 text-sm'>无</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>已认证概念（可撤销）</div>
      {certified.length ? certified.map(c => (<div key={c.id} className='flex justify-between items-center border-t border-slate-800 py-2 text-sm'><span>{c.display_name || c.name} <span className='text-green-400 text-xs'>certified</span></span><button className='bg-slate-700 rounded px-3 py-1 text-xs' onClick={() => revokeConcept(c.id)}>撤销认证</button></div>)) : <div className='text-slate-500 text-sm'>无</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>低置信实例（&lt;0.8）</div>
      {queue?.instances?.length ? queue.instances.map((i: any) => (<div key={i.id} className='border-t border-slate-800 py-2 text-sm'>{i.natural_key} <span className='text-slate-500'>conf={i.confidence}</span></div>)) : <div className='text-slate-500 text-sm'>无</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>跨域对齐</div>
      {aligns.map(a => (<div key={a.id} className='flex justify-between items-center border-t border-slate-800 py-2 text-sm'><span>{a.left} ↔ {a.right} <span className='text-slate-500'>{a.kind} · {a.confidence.toFixed(2)} · {a.cert_state}</span></span>{a.cert_state !== 'certified' ? <button className='bg-indigo-600 rounded px-3 py-1 text-xs' onClick={() => certAlign(a.id)}>认证</button> : <button className='bg-slate-700 rounded px-3 py-1 text-xs' onClick={() => revokeAlign(a.id)}>撤销</button>}</div>))}
    </div>
  </div>)
}
