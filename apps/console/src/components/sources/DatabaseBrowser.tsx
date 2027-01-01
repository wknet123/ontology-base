import { useEffect, useState } from 'react'
import { api } from '../../api'
export default function DatabaseBrowser({ source, onClose, notify }: any) {
  const [schemas, setSchemas] = useState<string[]>([])
  const [schema, setSchema] = useState('public')
  const [tables, setTables] = useState<any[]>([])
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [detail, setDetail] = useState<any>(null)
  const [tab, setTab] = useState<'columns' | 'rows'>('columns')
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.dbSchemas(source.id).then((s: string[]) => { setSchemas(s); const def = s.includes('public') ? 'public' : s.find(x => !x.startsWith('information_schema') && !x.startsWith('pg_')) || s[0]; setSchema(def) }).catch(e => notify({ ok: false, msg: String(e) })) }, [])
  useEffect(() => { if (schema) api.dbTables(source.id, schema).then(setTables).catch(e => notify({ ok: false, msg: String(e) })) }, [schema])
  const toggle = (name: string) => { const n = new Set(selected); n.has(name) ? n.delete(name) : n.add(name); setSelected(n) }
  const openDetail = async (t: string) => { setTab('columns'); const cols = await api.dbColumns(source.id, schema, t); const rows = await api.dbRows(source.id, schema, t, 20); setDetail({ table: t, cols, rows }) }
  const ingest = async () => {
    if (!selected.size) { notify({ ok: false, msg: '请至少勾选一张表' }); return }
    setBusy(true); notify({ ok: null, msg: `接入 ${selected.size} 张表（摄入+编译）…` })
    try { const r = await api.dbIngestSelect({ source_id: source.id, schema, tables: [...selected] }); notify({ ok: true, msg: `接入完成: ` + JSON.stringify(r.stats) }) }
    catch (e) { notify({ ok: false, msg: String(e) }) }
    setBusy(false)
  }
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg w-[64rem] max-w-full h-[80vh] flex flex-col' onClick={e => e.stopPropagation()}>
      <div className='flex items-center justify-between p-4 border-b border-slate-800'>
        <div className='text-sm font-medium'>数据库浏览 · {source.name}</div>
        <div className='flex gap-2 items-center'>
          <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={schema} onChange={e => setSchema(e.target.value)}>{schemas.map(s => <option key={s} value={s}>{s}</option>)}</select>
          <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>关闭</button>
        </div>
      </div>
      <div className='flex flex-1 overflow-hidden'>
        <div className='w-72 border-r border-slate-800 overflow-auto p-3'>
          <div className='flex items-center justify-between mb-2 text-xs text-slate-400'><span>表（{tables.length}）</span><button className='text-indigo-400' onClick={() => setSelected(selected.size === tables.length ? new Set() : new Set(tables.map(t => t.name)))}>{selected.size === tables.length ? '清空' : '全选'}</button></div>
          {tables.map(t => (<div key={t.name} className='flex items-center gap-2 py-1 text-sm border-t border-slate-800'>
            <input type='checkbox' checked={selected.has(t.name)} onChange={() => toggle(t.name)} />
            <button className='flex-1 text-left hover:text-indigo-300' onClick={() => openDetail(t.name)}>{t.name}<span className='text-xs text-slate-500 ml-1'>{t.row_count}行</span></button>
          </div>))}
        </div>
        <div className='flex-1 overflow-auto p-3'>
          {!detail ? <div className='text-slate-500 text-sm'>点击表名查看字段与记录</div> : (<div>
            <div className='flex gap-2 mb-3 text-sm'><span className='font-medium'>{detail.table}</span>
              <button className={'px-2 rounded ' + (tab === 'columns' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => setTab('columns')}>字段 {detail.cols.length}</button>
              <button className={'px-2 rounded ' + (tab === 'rows' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => setTab('rows')}>记录预览</button>
            </div>
            {tab === 'columns' ? (<table className='w-full text-xs'><thead><tr className='text-slate-400 text-left'><th className='py-1'>字段</th><th>类型</th><th>键</th><th>注释</th></tr></thead><tbody>
              {detail.cols.map((c: any) => (<tr key={c.name} className='border-t border-slate-800'><td className='py-1'>{c.name}</td><td>{c.type}</td><td>{c.primary ? 'PK' : c.foreign ? 'FK' : ''}</td><td className='text-slate-500'>{c.comment}</td></tr>))}</tbody></table>)
            : (<div className='overflow-auto'><table className='text-xs'><thead><tr className='text-slate-400 text-left'>{detail.rows.columns.map((c: string) => <th key={c} className='py-1 pr-3'>{c}</th>)}</tr></thead><tbody>
              {detail.rows.rows.map((r: any, i: number) => (<tr key={i} className='border-t border-slate-800'>{detail.rows.columns.map((c: string) => <td key={c} className='py-1 pr-3 text-slate-300'>{String(r[c] ?? '')}</td>)}</tr>))}</tbody></table></div>)}
          </div>)}
        </div>
      </div>
      <div className='p-3 border-t border-slate-800 flex items-center gap-3'>
        <button className='bg-indigo-600 rounded px-4 py-1 text-sm disabled:opacity-50' onClick={ingest} disabled={busy || !selected.size}>{busy ? '接入中…' : `接入选中表（${selected.size}）`}</button>
        <span className='text-xs text-slate-500'>勾选需要纳入本体的表，执行 catalog 摄入 + 术语/外键/指标编译</span>
      </div>
    </div>
  </div>)
}
