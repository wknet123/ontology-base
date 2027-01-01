import { useEffect, useState } from 'react'
import { api } from '../api'
export default function Ontology() {
  const [domains, setDomains] = useState<any[]>([])
  const [domainId, setDomainId] = useState('')
  const [concepts, setConcepts] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  useEffect(() => { api.domains().then(setDomains) }, [])
  useEffect(() => { api.concepts(domainId || undefined).then(setConcepts) }, [domainId])
  const open = (id: string) => api.concept(id).then(setDetail)
  const delConcept = async () => {
    if (!detail) return
    const cid = detail.concept.id
    const refs = await api.conceptReferences(cid)
    if (refs.total > 0) {
      if (!window.confirm(`概念「${detail.concept.display_name}」被引用：${refs.instances} 实例、${refs.alignments} 对齐、${refs.relationships} 关系、${refs.mappings} 映射、${refs.metrics} 指标。\n强制删除将级联移除。是否强制删除？`)) return
      await api.deleteConcept(cid, true)
    } else {
      if (!window.confirm(`删除概念「${detail.concept.display_name}」？`)) return
      await api.deleteConcept(cid, false)
    }
    setDetail(null); api.concepts(domainId || undefined).then(setConcepts)
  }
  return (<div className='space-y-4'>
    <h1 className='text-xl font-semibold'>本体管理</h1>
    <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>全部领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
    <div className='grid md:grid-cols-2 gap-4'>
      <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
        <div className='text-sm font-medium mb-2'>概念（{concepts.length}）</div>
        <div className='space-y-1'>{concepts.map(c => (<button key={c.id} onClick={() => open(c.id)} className='w-full text-left px-3 py-2 rounded hover:bg-slate-800 text-sm'><span className='font-medium'>{c.display_name || c.name}</span> <span className='text-slate-500'>{c.name}</span><span className='ml-2 text-xs text-amber-400'>{c.cert_state}</span></button>))}</div>
      </div>
      <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm'>
        {!detail ? <div className='text-slate-500'>点击左侧概念查看详情</div> : (<div className='space-y-3'>
          <div><div className='text-lg font-semibold'>{detail.concept.display_name}<button className='text-red-400 text-xs ml-3' onClick={delConcept}>删除</button></div><div className='text-slate-400'>{detail.concept.description}</div><div className='text-xs text-slate-500 mt-1'>领域：{detail.domain_name} · 同义词：{(detail.concept.synonyms || []).join('、')}</div></div>
          <div><div className='font-medium mb-1'>属性</div>{detail.attributes.map((a: any) => (<div key={a.id} className='text-slate-300'>· {a.name} <span className='text-slate-500'>({a.dtype})</span> — {a.description}</div>))}</div>
          <div><div className='font-medium mb-1'>关系</div>{detail.relationships.map((r: any) => (<div key={r.id} className='text-slate-300'>· {r.kind} → {r.to} {r.validated ? '✓已验证' : ''} <span className='text-slate-500'>{r.description}</span></div>))}</div>
          <div><div className='font-medium mb-1'>指标</div>{detail.metrics.map((m: any) => (<div key={m.id} className='text-slate-300'>· {m.name} — {m.description}<pre className='text-xs bg-slate-800 rounded p-2 mt-1 overflow-auto'>{m.sql_text}</pre></div>))}</div>
        </div>)}
      </div>
    </div>
    <div className='text-xs text-slate-500'>关系图谱可视化（AntV G6）将在 M3 提供。</div>
  </div>)
}
