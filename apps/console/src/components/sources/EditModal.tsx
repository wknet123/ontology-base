import { useState } from 'react'
import { api } from '../../api'
export default function EditModal({ source, domains, onClose, onSaved }: any) {
  const [name, setName] = useState(source.name)
  const [domainId, setDomainId] = useState(source.domain_id || '')
  const [config, setConfig] = useState(JSON.stringify(source.config || {}, null, 2))
  const [err, setErr] = useState('')
  const [test, setTest] = useState<any>(null)
  const actionable = source.kind === 'database' || source.kind === 'feishu_drive'
  const parseCfg = () => { try { return JSON.parse(config || '{}') } catch { throw new Error('config 不是合法 JSON') } }
  const save = async () => { try { await api.updateSource(source.id, { name, domain_id: domainId || null, config: parseCfg() }); onSaved() } catch (e) { setErr(String(e)) } }
  const doTest = async () => {
    setErr(''); setTest({ ok: null, msg: '保存并测试中…' })
    try { await api.updateSource(source.id, { name, domain_id: domainId || null, config: parseCfg() }); const t = await api.testSource(source.id); setTest({ ok: t.ok, msg: t.ok ? `连接成功（${t.tables ?? t.files ?? 'token'} 个对象）` : (t.error || t.note) }) }
    catch (e) { setTest({ ok: false, msg: String(e) }) }
  }
  const testCls = test?.ok === true ? 'text-green-400' : test?.ok === false ? 'text-red-400' : 'text-slate-400'
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg p-5 w-[36rem] max-w-full space-y-3' onClick={e => e.stopPropagation()}>
      <div className='text-sm font-medium'>编辑来源 · {source.kind}</div>
      <div className='flex gap-2'>
        <input className='bg-slate-800 rounded px-2 py-1 text-sm flex-1' value={name} onChange={e => setName(e.target.value)} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>不绑定领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      </div>
      <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={8} value={config} onChange={e => setConfig(e.target.value)} />
      {err && <div className='text-xs text-red-400'>{err}</div>}
      {test && <div className={'text-xs ' + testCls}>{test.ok === true ? '✓ ' : test.ok === false ? '✗ ' : '⏳ '}{test.msg}</div>}
      <div className='flex gap-2 justify-end'>
        {actionable && <button className='bg-slate-700 rounded px-3 py-1 text-sm mr-auto' onClick={doTest}>测试连接</button>}
        <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>取消</button>
        <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={save}>保存</button>
      </div>
    </div>
  </div>)
}
