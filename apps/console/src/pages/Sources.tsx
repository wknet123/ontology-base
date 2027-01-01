import { useEffect, useState } from 'react'
import { api } from '../api'
const EMPTY = { kind: 'database', name: '', domain_id: '', config: '{}' }
export default function Sources() {
  const [kinds, setKinds] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [form, setForm] = useState<any>(EMPTY)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [msg, setMsg] = useState('')
  const [action, setAction] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [upDomain, setUpDomain] = useState('')
  const [upLo, setUpLo] = useState('')
  const load = () => { api.sourceKinds().then(setKinds); api.sources().then(setSources); api.domains().then(setDomains) }
  useEffect(load, [])
  const startNew = () => { setForm(EMPTY); setEditingId(null); setMsg('') }
  const startEdit = (s: any) => { setForm({ kind: s.kind, name: s.name, domain_id: s.domain_id || '', config: JSON.stringify(s.config || {}, null, 2) }); setEditingId(s.id); setMsg('') }
  const submit = async () => {
    let config: any = {}
    try { config = JSON.parse(form.config || '{}') } catch { setMsg('config 不是合法 JSON'); return }
    const payload = { kind: form.kind, name: form.name, domain_id: form.domain_id || null, config }
    try {
      if (editingId) { await api.updateSource(editingId, payload); setMsg('已更新'); startNew(); load() }
      else {
        const s = await api.createSource(payload); setMsg('已创建，测试连接中…'); startNew(); load()
        if (s.id && (s.kind === 'database' || s.kind === 'feishu_drive')) { const t = await api.testSource(s.id); setAction(`测试 ${s.name}: ` + JSON.stringify(t)) }
      }
    } catch (e) { setMsg(String(e)) }
  }
  const test = async (s: any) => { setAction(`测试 ${s.name} …`); try { setAction(`测试 ${s.name}: ` + JSON.stringify(await api.testSource(s.id))) } catch (e) { setAction(String(e)) } }
  const run = async (s: any) => { setAction(`接入 ${s.name} 中（结构化编译可能耗时）…`); try { const r = await api.runSource(s.id); setAction(`接入 ${s.name}: ` + JSON.stringify(r.stats || r)); load() } catch (e) { setAction(String(e)) } }
  const del = async (s: any) => { if (window.confirm(`删除来源「${s.name}」？其文档/映射/目录将级联删除。`)) { await api.deleteSource(s.id); load() } }
  const doUpload = async () => { if (!file || !upDomain) { setAction('请选择文件与领域'); return } setAction('上传抽取中…'); try { const r = await api.upload(file, upDomain, upLo || undefined); setAction('上传结果: ' + JSON.stringify(r.stats || r)); setFile(null); load() } catch (e) { setAction(String(e)) } }
  return (<div className='space-y-6'>
    <h1 className='text-xl font-semibold'>数据接入</h1>
    <div className='grid md:grid-cols-4 gap-3'>{kinds.map(k => (<div key={k.kind} className='rounded-lg border border-slate-800 bg-slate-900 p-3'><div className='font-medium'>{k.name}</div><div className='text-xs text-slate-400 mt-1'>{k.description}</div><div className='text-xs mt-2 text-amber-400'>{k.status === 'planned' ? '待实现' : '可用'}</div></div>))}</div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3'>
      <div className='text-sm font-medium'>{editingId ? '编辑来源' : '新建来源（数据库 / 飞书）'}</div>
      <div className='flex flex-wrap gap-2'>
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.kind} disabled={!!editingId} onChange={e => setForm({ ...form, kind: e.target.value })}>{kinds.filter(k => k.kind !== 'upload').map(k => <option key={k.kind} value={k.kind}>{k.name}</option>)}</select>
        <input className='bg-slate-800 rounded px-2 py-1 text-sm' placeholder='来源名称' value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={form.domain_id} onChange={e => setForm({ ...form, domain_id: e.target.value })}><option value=''>不绑定领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      </div>
      <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={4} placeholder='config JSON：数据库 {url, schema}；飞书 {folder_token} 或 {doc_tokens:[...]}' value={form.config} onChange={e => setForm({ ...form, config: e.target.value })} />
      <div className='flex gap-2'><button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={submit} disabled={!form.name}>{editingId ? '保存修改' : '创建并测试'}</button>{editingId && <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={startNew}>取消编辑</button>}</div>
      {msg && <div className='text-xs text-slate-400'>{msg}</div>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-3'>
      <div className='text-sm font-medium'>上传文档（PDF/DOCX/MD/TXT）</div>
      <div className='flex flex-wrap gap-2 items-center'>
        <input type='file' className='text-sm text-slate-300' onChange={e => setFile(e.target.files?.[0] || null)} />
        <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={upDomain} onChange={e => setUpDomain(e.target.value)}><option value=''>选择领域</option>{domains.map(d => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
        <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={doUpload} disabled={!file || !upDomain}>上传并抽取</button>
      </div>
      <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={2} placeholder='可选：轻本体 YAML（留空用该领域已存轻本体）' value={upLo} onChange={e => setUpLo(e.target.value)} />
    </div>
    {action && <div className='rounded-lg border border-slate-700 bg-slate-800 p-3 text-xs text-slate-300 whitespace-pre-wrap break-all'>{action}</div>}
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>已接入来源</div>
      <table className='w-full text-sm'><thead><tr className='text-slate-400 text-left'><th className='py-1'>名称</th><th>类型</th><th>状态</th><th></th></tr></thead><tbody>
        {sources.map(s => (<tr key={s.id} className='border-t border-slate-800'><td className='py-2'>{s.name}</td><td>{s.kind}</td><td>{s.status}</td><td className='text-right space-x-2 whitespace-nowrap'>{(s.kind === 'database' || s.kind === 'feishu_drive') && <><button className='text-slate-300 text-xs' onClick={() => test(s)}>测试</button><button className='text-indigo-400 text-xs' onClick={() => run(s)}>接入</button></>}<button className='text-slate-300 text-xs' onClick={() => startEdit(s)}>编辑</button><button className='text-red-400 text-xs' onClick={() => del(s)}>删除</button></td></tr>))}
      </tbody></table>
    </div>
  </div>)
}
