import { useEffect, useState } from 'react'
import { api } from '../api'
export default function Dashboard() {
  const [s, setS] = useState<any>(null)
  const [err, setErr] = useState('')
  useEffect(() => { api.stats().then(setS).catch(e => setErr(String(e))) }, [])
  if (err) return <div className='text-red-400'>加载失败：{err}（请在设置页确认 API Token）</div>
  if (!s) return <div className='text-slate-400'>加载中…</div>
  const cards: [string, number][] = [['领域', s.counts.domains], ['来源', s.counts.sources], ['概念', s.counts.concepts], ['属性', s.counts.attributes], ['关系', s.counts.relationships], ['指标', s.counts.metrics], ['实例', s.counts.instances], ['对齐', s.counts.alignments]]
  return (<div className='space-y-6'>
    <h1 className='text-xl font-semibold'>总览 · 本体与数据类型汇总</h1>
    <div className='grid grid-cols-2 md:grid-cols-4 gap-4'>
      {cards.map(([label, val]) => (<div key={label} className='rounded-lg border border-slate-800 bg-slate-900 p-4'><div className='text-sm text-slate-400'>{label}</div><div className='text-2xl font-semibold mt-1'>{val}</div></div>))}
    </div>
    <div className='grid md:grid-cols-2 gap-4'>
      <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
        <div className='text-sm font-medium mb-3'>按领域</div>
        <table className='w-full text-sm'><tbody>
          {s.by_domain.map((d: any) => (<tr key={d.domain} className='border-t border-slate-800'><td className='py-2'>{d.display_name}（{d.domain}）</td><td className='text-right'>{d.concepts} 概念</td></tr>))}
        </tbody></table>
      </div>
      <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
        <div className='text-sm font-medium mb-3'>来源类型 / 认证覆盖率</div>
        <div className='text-sm space-y-1'>
          {Object.entries(s.sources_by_kind).map(([k, v]) => (<div key={k} className='flex justify-between'><span>{k}</span><span>{v as number}</span></div>))}
          <div className='flex justify-between border-t border-slate-800 pt-2 mt-2'><span>概念认证覆盖率</span><span>{Math.round(s.cert_coverage * 100)}%</span></div>
        </div>
      </div>
    </div>
  </div>)
}
