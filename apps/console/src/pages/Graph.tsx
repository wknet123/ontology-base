import { useEffect, useRef, useState } from 'react'
import G6 from '@antv/g6'
import { api } from '../api'
const COLORS: Record<string, string> = { finance: '#6366f1', crm: '#10b981', xinlv: '#f59e0b', erp: '#3b82f6', wwi: '#ec4899' }
export default function Graph() {
  const ref = useRef<HTMLDivElement>(null)
  const graphRef = useRef<any>(null)
  const [domains, setDomains] = useState<any[]>([])
  const [domainId, setDomainId] = useState('')
  const [align, setAlign] = useState(true)
  const [detail, setDetail] = useState<any>(null)
  const [stats, setStats] = useState({ nodes: 0, edges: 0 })
  useEffect(() => { api.domains().then(setDomains) }, [])
  useEffect(() => {
    let destroyed = false
    api.graph(domainId || undefined, align).then((data: any) => {
      if (destroyed || !ref.current) return
      setStats({ nodes: data.nodes.length, edges: data.edges.length })
      const nodes = data.nodes.map((n: any) => ({ id: n.id, label: n.label, size: 24 + Math.min(n.instances, 8) * 3, style: { fill: COLORS[n.domain] || '#64748b', stroke: n.cert_state === 'certified' ? '#22c55e' : '#1e293b', lineWidth: n.cert_state === 'certified' ? 3 : 1 } }))
      const edges = data.edges.map((e: any) => ({ source: e.source, target: e.target, style: e.type === 'alignment' ? { stroke: '#f59e0b', lineDash: [4, 4], endArrow: true } : { stroke: '#475569', endArrow: true } }))
      if (graphRef.current) { graphRef.current.destroy(); graphRef.current = null }
      const g = new G6.Graph({ container: ref.current, width: ref.current.clientWidth, height: 560, modes: { default: ['drag-canvas', 'zoom-canvas', 'drag-node'] }, layout: { type: 'gForce', preventOverlap: true, nodeStrength: 600, edgeStrength: 150 }, defaultNode: { size: 26, labelCfg: { position: 'bottom', style: { fill: '#e2e8f0', fontSize: 11 } } }, defaultEdge: { style: { stroke: '#475569', endArrow: true } } })
      g.data({ nodes, edges }); g.render()
      g.on('node:click', (evt: any) => { const id = evt.item.getModel().id; api.concept(id).then(setDetail) })
      graphRef.current = g
    })
    return () => { destroyed = true }
  }, [domainId, align])
  useEffect(() => () => { if (graphRef.current) graphRef.current.destroy() }, [])
  const certify = async () => { if (detail) { await api.certify({ subject_type: 'concept', subject_id: detail.concept.id, state: 'certified', actor: 'console' }); api.concept(detail.concept.id).then(setDetail) } }
  const revoke = async () => { if (detail) { await api.revoke({ subject_type: 'concept', subject_id: detail.concept.id, actor: 'console', note: 'graph revoke' }); api.concept(detail.concept.id).then(setDetail) } }
  return (<div className='space-y-4'>
    <h1 className='text-xl font-semibold'>本体图谱</h1>
    <div className='flex flex-wrap gap-3 items-center text-sm'>
      <select className='bg-slate-800 rounded px-2 py-1' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>全部领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      <label className='flex items-center gap-1'><input type='checkbox' checked={align} onChange={e => setAlign(e.target.checked)} />显示跨域对齐</label>
      <span className='text-slate-500'>节点 {stats.nodes} · 边 {stats.edges}</span>
      <span className='text-slate-500'>实线=关系 虚线=对齐 绿框=已认证</span>
    </div>
    <div className='flex gap-4'>
      <div ref={ref} className='flex-1 rounded-lg border border-slate-800 bg-slate-900' style={{ height: 560 }} />
      <div className='w-72 rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm'>
        {!detail ? <div className='text-slate-500'>点击节点查看概念详情</div> : (<div className='space-y-2'>
          <div className='text-lg font-semibold'>{detail.concept.display_name}</div>
          <div className='text-slate-400'>{detail.concept.description}</div>
          <div className='text-xs text-slate-500'>领域 {detail.domain_name} · {detail.concept.cert_state}</div>
          <div><div className='font-medium'>属性 {detail.attributes.length}</div>{detail.attributes.slice(0, 6).map((a: any) => <div key={a.id} className='text-slate-300'>· {a.name}</div>)}</div>
          <div><div className='font-medium'>关系 {detail.relationships.length}</div>{detail.relationships.slice(0, 6).map((r: any) => <div key={r.id} className='text-slate-300'>· {r.kind}</div>)}</div>
          {detail.concept.cert_state !== 'certified' ? <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={certify}>认证此概念</button> : <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={revoke}>撤销认证</button>}
        </div>)}
      </div>
    </div>
  </div>)
}
