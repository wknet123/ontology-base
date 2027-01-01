import { useEffect, useState } from 'react'
import { api } from '../../api'
export default function DocumentBrowser({ source, onClose }: any) {
  const [docs, setDocs] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  const [instances, setInstances] = useState<any[]>([])
  const [tab, setTab] = useState<'content' | 'entities'>('content')
  useEffect(() => { api.documents(source.id).then(setDocs).catch(() => setDocs([])) }, [])
  const open = async (id: string) => { setTab('content'); const d = await api.documentDetail(id); setDetail(d); api.documentInstances(id).then(setInstances).catch(() => setInstances([])) }
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg w-[60rem] max-w-full h-[80vh] flex flex-col' onClick={e => e.stopPropagation()}>
      <div className='flex items-center justify-between p-4 border-b border-slate-800'>
        <div className='text-sm font-medium'>已摄入文档 · {source.name}</div>
        <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>关闭</button>
      </div>
      <div className='flex flex-1 overflow-hidden'>
        <div className='w-72 border-r border-slate-800 overflow-auto p-3'>
          <div className='text-xs text-slate-400 mb-2'>文档（{docs.length}）</div>
          {docs.length ? docs.map(d => (<button key={d.id} onClick={() => open(d.id)} className='w-full text-left py-2 px-2 rounded hover:bg-slate-800 text-sm border-t border-slate-800'>{d.title}<span className='text-xs text-slate-500 ml-1'>{d.chunks} 块</span></button>)) : <div className='text-slate-500 text-sm'>该来源暂无摄入文档</div>}
        </div>
        <div className='flex-1 overflow-auto p-4'>
          {!detail ? <div className='text-slate-500 text-sm'>点击文档查看正文与抽取实例</div> : (<div>
            <div className='flex gap-2 mb-3 text-sm items-center'>
              <span className='font-medium'>{detail.document.title}</span>
              <button className={'px-2 rounded ' + (tab === 'content' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => setTab('content')}>正文 {detail.chunks.length} 块</button>
              <button className={'px-2 rounded ' + (tab === 'entities' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => setTab('entities')}>抽取实例 {instances.length}</button>
            </div>
            {tab === 'content'
              ? <div className='space-y-3'>{detail.chunks.map((c: any) => (<div key={c.seq} className='bg-slate-950 border border-slate-800 rounded p-3'><div className='text-xs text-slate-500 mb-1'>#{c.seq} {c.heading_path}{c.page ? ` · 第${c.page}页` : ''}</div><pre className='text-xs text-slate-300 whitespace-pre-wrap'>{c.text}</pre></div>))}</div>
              : <div className='space-y-2'>{instances.length ? instances.map((i: any) => (<div key={i.id} className='bg-slate-950 border border-slate-800 rounded p-3 text-xs'><div className='text-sm text-slate-200'>{i.natural_key} <span className='text-slate-500'>· {i.concept} · conf {i.confidence}</span></div><div className='text-slate-400 mt-1'>{Object.entries(i.attrs || {}).map(([k, v]) => `${k}: ${v}`).join('；')}</div></div>)) : <div className='text-slate-500 text-sm'>无抽取实例</div>}</div>}
          </div>)}
        </div>
      </div>
    </div>
  </div>)
}
