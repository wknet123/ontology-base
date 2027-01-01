import { useEffect, useState } from 'react'
import { api } from '../api'
import DatabasePanel from '../components/sources/DatabasePanel'
import FeishuPanel from '../components/sources/FeishuPanel'
import UploadPanel from '../components/sources/UploadPanel'
import SourceTable from '../components/sources/SourceTable'
import EditModal from '../components/sources/EditModal'
import DatabaseBrowser from '../components/sources/DatabaseBrowser'
import FeishuBrowser from '../components/sources/FeishuBrowser'
const TABS = [
  { kind: 'database', label: '业务数据库' },
  { kind: 'feishu_drive', label: '飞书网盘' },
  { kind: 'upload', label: '文档上传' },
  { kind: 'api', label: 'API 接入' },
]
export default function Sources() {
  const [active, setActive] = useState('database')
  const [sources, setSources] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [action, setAction] = useState<{ msg: string; ok: boolean | null }>({ msg: '', ok: null })
  const [busy, setBusy] = useState<string | null>(null)
  const [editing, setEditing] = useState<any>(null)
  const [browsing, setBrowsing] = useState<any>(null)
  const load = () => { api.sources().then(setSources); api.domains().then(setDomains) }
  useEffect(load, [])
  const notify = setAction
  const onTest = async (s: any) => { setBusy(s.id); notify({ ok: null, msg: `测试 ${s.name} …` }); try { const t = await api.testSource(s.id); notify({ ok: t.ok, msg: `测试 ${s.name}: ` + (t.ok ? `连接成功（${t.tables ?? t.files ?? 'token'} 个对象）` : t.error) }) } catch (e) { notify({ ok: false, msg: String(e) }) } setBusy(null) }
  const onRun = async (s: any) => { setBusy(s.id); notify({ ok: null, msg: `${s.kind === 'feishu_drive' ? '同步' : '接入'} ${s.name} 中（可能耗时数十秒）…` }); try { const r = await api.runSource(s.id); notify({ ok: true, msg: `完成 ${s.name}: ` + JSON.stringify(r.stats || r) }); load() } catch (e) { notify({ ok: false, msg: `失败 ${s.name}: ` + String(e) }) } setBusy(null) }
  const onDelete = async (s: any) => {
    const refs = await api.sourceReferences(s.id)
    if (refs.total > 0) {
      if (!window.confirm(`来源「${s.name}」正被本体引用：${refs.mappings} 个概念映射、${refs.documents} 篇文档、${refs.catalog_tables} 张表目录。\n强制删除将级联移除这些引用，可能破坏本体血缘。是否强制删除？`)) return
      await api.deleteSource(s.id, true)
    } else {
      if (!window.confirm(`删除来源「${s.name}」？`)) return
      await api.deleteSource(s.id, false)
    }
    load()
  }
  const filtered = sources.filter(s => s.kind === active)
  const actCls = action.ok === true ? 'border-green-700 bg-green-950 text-green-300' : action.ok === false ? 'border-red-700 bg-red-950 text-red-300' : 'border-slate-700 bg-slate-800 text-slate-300'
  const panelProps = { domains, notify, reload: load }
  return (<div className='space-y-5'>
    <h1 className='text-xl font-semibold'>数据接入</h1>
    <div className='flex gap-1 border-b border-slate-800'>
      {TABS.map(t => (<button key={t.kind} onClick={() => { setActive(t.kind); setAction({ msg: '', ok: null }) }}
        className={'px-4 py-2 text-sm -mb-px border-b-2 ' + (active === t.kind ? 'border-indigo-500 text-indigo-300' : 'border-transparent text-slate-400 hover:text-slate-200')}>{t.label}<span className='ml-1 text-xs text-slate-500'>{sources.filter(s => s.kind === t.kind).length}</span></button>))}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      {active === 'database' && <DatabasePanel {...panelProps} />}
      {active === 'feishu_drive' && <FeishuPanel {...panelProps} />}
      {active === 'upload' && <UploadPanel {...panelProps} />}
      {active === 'api' && <div className='text-sm text-slate-400 py-4'>API 接入连接器待实现（REST 拉取 / Webhook 推送，JSONPath 映射到轻本体）。当前可用：业务数据库、飞书网盘、文档上传。</div>}
    </div>
    {action.msg && <div className={`rounded-lg border p-3 text-xs whitespace-pre-wrap break-all ${actCls}`}>{action.ok === true ? '✓ ' : action.ok === false ? '✗ ' : '⏳ '}{action.msg}</div>}
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4'>
      <div className='text-sm font-medium mb-2'>{TABS.find(t => t.kind === active)?.label} · 来源列表</div>
      <SourceTable sources={filtered} kind={active} busy={busy} onTest={onTest} onRun={onRun} onEdit={setEditing} onDelete={onDelete} onBrowse={(s: any) => setBrowsing({ source: s, kind: active })} />
    </div>
    {editing && <EditModal source={editing} domains={domains} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); notify({ ok: true, msg: '已保存修改' }) }} />}
    {browsing?.kind === 'database' && <DatabaseBrowser source={browsing.source} onClose={() => setBrowsing(null)} notify={notify} />}
    {browsing?.kind === 'feishu_drive' && <FeishuBrowser source={browsing.source} onClose={() => setBrowsing(null)} notify={notify} />}
  </div>)
}
