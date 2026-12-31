import { useEffect, useState } from 'react'
import { api } from '../api'
function Hit({ h }: { h: any }) {
  return (
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-3'>
      <div className='flex justify-between items-start gap-2'>
        <div className='font-medium text-sm'><span className='text-indigo-400 mr-1'>[{h.extra?.index}]</span>{h.title || h.name}<span className='ml-2 text-xs text-slate-500'>{h.type}</span></div>
        <span className='text-xs text-slate-400 shrink-0'>{h.domain_name ? h.domain_name + ' · ' : ''}{h.score.toFixed(3)}</span>
      </div>
      <div className='text-sm text-slate-300 mt-1 leading-relaxed kb-content' dangerouslySetInnerHTML={{ __html: h.highlighted || h.content || h.description }} />
      <div className='text-xs text-slate-500 mt-1'>{h.citation}{h.location ? ' · ' + h.location : ''}{h.source_name ? ' · 来源:' + h.source_name : ''}</div>
      {h.attributes?.length ? <div className='mt-2 flex flex-wrap gap-1'>{h.attributes.slice(0, 8).map((a: any, i: number) => (<span key={i} className='text-xs bg-slate-800 rounded px-2 py-0.5 text-slate-300'>{a.name}: {String(a.value).slice(0, 30)}</span>))}</div> : null}
      {h.evidence?.length ? <details className='mt-2'><summary className='text-xs text-slate-400 cursor-pointer'>证据原文 {h.evidence.length}</summary><div className='mt-1 space-y-1'>{h.evidence.map((e: any, i: number) => (<div key={i} className='text-xs text-slate-400 border-l-2 border-slate-700 pl-2'>{e.attr}: {e.text}</div>))}</div></details> : null}
    </div>
  )
}
export default function Search() {
  const [domains, setDomains] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState('cross_domain')
  const [domainId, setDomainId] = useState('')
  const [sourceId, setSourceId] = useState('')
  const [res, setRes] = useState<any>(null)
  const [err, setErr] = useState('')
  const [grouped, setGrouped] = useState(true)
  useEffect(() => { api.domains().then(setDomains); api.sources().then(setSources) }, [])
  const run = async () => { setErr(''); try { setRes(await api.search({ query, mode, domains: mode === 'domain' && domainId ? [domainId] : [], sources: mode === 'source' && sourceId ? [sourceId] : [], top_k: 10 })) } catch (e) { setErr(String(e)) } }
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
    {res && <div className='space-y-3'>
      <div className='flex items-center gap-3 text-xs text-slate-500'>
        <span>模式：{res.mode} · 命中 {res.hits.length}{res.expanded_terms?.length ? ` · 跨域展开：${res.expanded_terms.join('、')}` : ''}</span>
        <label className='flex items-center gap-1'><input type='checkbox' checked={grouped} onChange={e => setGrouped(e.target.checked)} />按来源分组</label>
      </div>
      {grouped
        ? res.groups.map((g: any) => (<div key={g.source} className='space-y-2'><div className='text-sm font-medium text-slate-300'>📄 {g.source}{g.source_kind ? ` (${g.source_kind})` : ''} · {g.hits.length} 条</div>{g.hits.map((h: any) => <Hit key={h.id} h={h} />)}</div>))
        : res.hits.map((h: any) => <Hit key={h.id} h={h} />)}
      {res.hits.length === 0 && <div className='text-slate-500 text-sm'>无命中。</div>}
    </div>}
  </div>)
}
