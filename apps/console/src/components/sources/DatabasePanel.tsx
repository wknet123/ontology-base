import { useState } from 'react'
import { api } from '../../api'
export default function DatabasePanel({ domains, notify, reload, onDone }: any) {
  const [f, setF] = useState({ name: '', domain_id: '', dbtype: 'postgresql', host: '', port: '5432', db: '', user: '', password: '', schema: 'public' })
  const [advanced, setAdvanced] = useState(false)
  const [raw, setRaw] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k: string, v: string) => setF({ ...f, [k]: v })
  const buildConfig = () => {
    if (advanced) { try { return JSON.parse(raw || '{}') } catch { throw new Error('config 不是合法 JSON') } }
    const driver = f.dbtype === 'mysql' ? 'mysql+pymysql' : 'postgresql+psycopg'
    const url = `${driver}://${f.user}:${f.password}@${f.host}:${f.port}/${f.db}`
    return { url, schema: f.schema || 'public' }
  }
  const submit = async () => {
    if (!f.name) { notify({ ok: false, msg: '请填写来源名称' }); return }
    setBusy(true); notify({ ok: null, msg: '创建并测试连接…' })
    try {
      const s = await api.createSource({ kind: 'database', name: f.name, domain_id: f.domain_id || null, config: buildConfig() })
      const t = await api.testSource(s.id)
      notify({ ok: t.ok, msg: `测试 ${f.name}: ` + (t.ok ? `连接成功（${t.tables} 张表）` : t.error) })
      reload(); onDone?.()
    } catch (e) { notify({ ok: false, msg: String(e) }) }
    setBusy(false)
  }
  const inp = 'bg-slate-800 rounded px-2 py-1 text-sm'
  return (<div className='space-y-3'>
    <div className='flex flex-wrap gap-2'>
      <input className={inp} placeholder='来源名称' value={f.name} onChange={e => set('name', e.target.value)} />
      <select className={inp} value={f.domain_id} onChange={e => set('domain_id', e.target.value)}><option value=''>不绑定领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      <select className={inp} value={f.dbtype} onChange={e => set('dbtype', e.target.value)}><option value='postgresql'>PostgreSQL</option><option value='mysql'>MySQL</option></select>
    </div>
    {!advanced && <div className='flex flex-wrap gap-2'>
      <input className={inp} placeholder='主机 host' value={f.host} onChange={e => set('host', e.target.value)} />
      <input className={inp + ' w-24'} placeholder='端口' value={f.port} onChange={e => set('port', e.target.value)} />
      <input className={inp} placeholder='数据库名' value={f.db} onChange={e => set('db', e.target.value)} />
      <input className={inp} placeholder='用户' value={f.user} onChange={e => set('user', e.target.value)} />
      <input className={inp} type='password' placeholder='密码' value={f.password} onChange={e => set('password', e.target.value)} />
      <input className={inp + ' w-28'} placeholder='schema' value={f.schema} onChange={e => set('schema', e.target.value)} />
    </div>}
    {advanced && <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={4} placeholder='config JSON: {url, schema}' value={raw} onChange={e => setRaw(e.target.value)} />}
    <div className='flex gap-2 items-center'>
      <button className='bg-indigo-600 rounded px-3 py-1 text-sm disabled:opacity-50' onClick={submit} disabled={busy}>{busy ? '处理中…' : '创建并测试'}</button>
      <label className='text-xs text-slate-400 flex items-center gap-1'><input type='checkbox' checked={advanced} onChange={e => setAdvanced(e.target.checked)} />高级（raw JSON）</label>
    </div>
    <div className='text-xs text-slate-500'>创建后在下方列表点「接入」执行 catalog 摄入 + 本体编译（术语/外键/指标）。</div>
  </div>)
}
