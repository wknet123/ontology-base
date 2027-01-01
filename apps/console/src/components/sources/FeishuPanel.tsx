import { useState } from 'react'
import { api } from '../../api'
export default function FeishuPanel({ domains, notify, reload, onDone }: any) {
  const [f, setF] = useState({ name: '', domain_id: '', mode: 'folder', folder_token: '', doc_tokens: '', doc_type: 'docx', app_id: '', app_secret: '' })
  const [busy, setBusy] = useState(false)
  const set = (k: string, v: string) => setF({ ...f, [k]: v })
  const inp = 'bg-slate-800 rounded px-2 py-1 text-sm'
  const buildConfig = () => {
    const cfg: any = {}
    if (f.app_id) cfg.app_id = f.app_id
    if (f.app_secret) cfg.app_secret = f.app_secret
    if (f.mode === 'folder') cfg.folder_token = f.folder_token.trim()
    else cfg.doc_tokens = f.doc_tokens.split('\n').map(s => s.trim()).filter(Boolean).map(t => ({ token: t, type: f.doc_type }))
    return cfg
  }
  const submit = async () => {
    if (!f.name) { notify({ ok: false, msg: '请填写来源名称' }); return }
    if (f.mode === 'folder' && !f.folder_token) { notify({ ok: false, msg: '请填写文件夹 folder_token' }); return }
    if (f.mode === 'doc' && !f.doc_tokens.trim()) { notify({ ok: false, msg: '请填写至少一个文档 token' }); return }
    setBusy(true); notify({ ok: null, msg: '创建并测试飞书连接…' })
    try {
      const s = await api.createSource({ kind: 'feishu_drive', name: f.name, domain_id: f.domain_id || null, config: buildConfig() })
      const t = await api.testSource(s.id)
      notify({ ok: t.ok, msg: `测试 ${f.name}: ` + (t.ok ? `连接成功（${t.files ?? 'token'} 个对象）` : t.error) })
      reload(); onDone?.()
    } catch (e) { notify({ ok: false, msg: String(e) }) }
    setBusy(false)
  }
  return (<div className='space-y-3'>
    <div className='flex flex-wrap gap-2'>
      <input className={inp} placeholder='来源名称' value={f.name} onChange={e => set('name', e.target.value)} />
      <select className={inp} value={f.domain_id} onChange={e => set('domain_id', e.target.value)}><option value=''>不绑定领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      <div className='flex rounded overflow-hidden border border-slate-700 text-sm'>
        <button className={'px-3 py-1 ' + (f.mode === 'folder' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => set('mode', 'folder')}>文件夹模式</button>
        <button className={'px-3 py-1 ' + (f.mode === 'doc' ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => set('mode', 'doc')}>文档 token 模式</button>
      </div>
    </div>
    {f.mode === 'folder'
      ? <input className={inp + ' w-full'} placeholder='文件夹 folder_token（网盘文件夹 URL 中的那段）' value={f.folder_token} onChange={e => set('folder_token', e.target.value)} />
      : <div className='space-y-2'><textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={3} placeholder='文档 token，每行一个' value={f.doc_tokens} onChange={e => set('doc_tokens', e.target.value)} /><select className={inp} value={f.doc_type} onChange={e => set('doc_type', e.target.value)}><option value='docx'>docx（原生文档）</option><option value='file'>file（上传文件）</option></select></div>}
    <div className='flex flex-wrap gap-2'>
      <input className={inp} placeholder='app_id（可选，默认用 env）' value={f.app_id} onChange={e => set('app_id', e.target.value)} />
      <input className={inp} type='password' placeholder='app_secret（可选，默认用 env）' value={f.app_secret} onChange={e => set('app_secret', e.target.value)} />
    </div>
    <button className='bg-indigo-600 rounded px-3 py-1 text-sm disabled:opacity-50' onClick={submit} disabled={busy}>{busy ? '处理中…' : '创建并测试'}</button>
    <div className='text-xs text-slate-500'>需企业自建应用（机器人能力 + drive/docx 只读权限并发布，文件夹加应用为协作者）。创建后点「同步」增量拉取抽取。</div>
  </div>)
}
