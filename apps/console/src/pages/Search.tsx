import { useEffect, useState } from 'react'
import { api } from '../api'
export default function Search() {
  const [domains, setDomains] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState('cross_domain')
  const [domainId, setDomainId] = useState('')
  const [sourceId, setSourceId] = useState('')
  const [res, setRes] = useState<any>(null)
  const [err, setErr] = useState('')
  useEffect(() => { api.domains().then(setDomains); api.sources().then(setSources) }, [])
  const run = async () => { setErr(''); try { setRes(await api.search({ query, mode, domains: mode === 'domain' && domainId ? [domainId] : [], sources: mode === 'source' && sourceId ? [sourceId] : [], top_k: 20 })) } catch (e) { setErr(String(e)) } }
  return (<div className='space-y-4'>
    <h1 className='text-xl font-semibold'>本体检索</h1>
    <div className='flex flex-wrap gap-2 items-center'>
      <input className='bg-slate-800 rounded px-3 py-2 text-sm flex-1 min-w-48' placeholder='输入业务术语，如：合同 / 收入 / 客户' value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => e.key === 'Enter' && run()} />
      <select className='bg-slate-800 rounded px-2 py-2 text-sm' value={mode} onChange={e => setMode(e.target.value)}>
        <option value='domain'>分领域</option><option value='source'>分来源</option><option value='cross_domain'>跨领域</option>
      </select>
      {mode === 'domain' && <select className='bg-slate-800 rounded px-2 py-2 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>选择领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>}
      {mode === 'source' && <select className='bg-slate-800 rounded px-2 py-2 text-sm' value={sourceId} onChange={e => setSourceId(e.target.value)}><option value=''>选择来源</option>{sources.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select>}
      <button className='bg-indigo-600 rounded px-4 py-2 text-sm' onClick={run} disabled={!query}>检索</button>
    </div>
    {err && <div className='text-red-400 text-sm'>{err}</div>}
    {res && <div className='space-y-2'>
      <div className='text-xs text-slate-500'>模式：{res.mode} · 命中 {res.hits.length}{res.expanded_terms?.length ? ` · 跨域展开：${res.expanded_terms.join('、')}` : ''}</div>
      {res.hits.map((h: any) => (<div key={h.id} className='rounded-lg border border-slate-800 bg-slate-900 p-3'>
        <div className='flex justify-between'><span className='font-medium'>{h.display_name || h.name} <span className='text-slate-500 text-sm'>{h.name}</span></span><span className='text-xs text-slate-400'>{h.type} · {h.domain_name} · {h.cert_state} · {h.score.toFixed(3)}</span></div>
        <div className='text-sm text-slate-400 mt-1'>{h.description}</div>
        {h.extra?.evidence?.length ? <div className='text-xs text-slate-500 mt-1'>证据 {h.extra.evidence.length} 条 · 置信度 {h.extra.confidence}</div> : null}
      </div>))}
      {res.hits.length === 0 && <div className='text-slate-500 text-sm'>无命中（分来源模式需该来源已建立映射）。</div>}
    </div>}
  </div>)
}
