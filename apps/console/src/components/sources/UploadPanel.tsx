import { useState } from 'react'
import { api } from '../../api'
export default function UploadPanel({ domains, notify, reload }: any) {
  const [file, setFile] = useState<File | null>(null)
  const [domainId, setDomainId] = useState('')
  const [lo, setLo] = useState('')
  const [busy, setBusy] = useState(false)
  const [drag, setDrag] = useState(false)
  const submit = async () => {
    if (!file || !domainId) { notify({ ok: false, msg: '请选择文件与领域' }); return }
    setBusy(true); notify({ ok: null, msg: `上传抽取 ${file.name} …` })
    try { const r = await api.upload(file, domainId, lo || undefined); notify({ ok: true, msg: `上传完成: ` + JSON.stringify(r.stats || r) }); setFile(null); reload() }
    catch (e) { notify({ ok: false, msg: String(e) }) }
    setBusy(false)
  }
  return (<div className='space-y-3'>
    <div className={'rounded-lg border-2 border-dashed p-6 text-center text-sm ' + (drag ? 'border-indigo-500 bg-slate-800' : 'border-slate-700 bg-slate-900')}
      onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); setFile(e.dataTransfer.files?.[0] || null) }}>
      {file ? <span className='text-indigo-300'>{file.name}（{(file.size / 1024).toFixed(1)} KB）</span> : <span className='text-slate-400'>拖拽文件到此处，或</span>}
      <label className='ml-2 text-indigo-400 cursor-pointer'>选择文件<input type='file' className='hidden' onChange={e => setFile(e.target.files?.[0] || null)} /></label>
      <div className='text-xs text-slate-500 mt-1'>支持 PDF / DOCX / MD / TXT</div>
    </div>
    <div className='flex flex-wrap gap-2'>
      <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)}><option value=''>选择领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      <button className='bg-indigo-600 rounded px-3 py-1 text-sm disabled:opacity-50' onClick={submit} disabled={!file || !domainId || busy}>{busy ? '抽取中…' : '上传并抽取'}</button>
    </div>
    <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={3} placeholder='可选：轻本体 YAML（留空用该领域已存轻本体；新领域可粘贴 domains/finance.yaml 样式）' value={lo} onChange={e => setLo(e.target.value)} />
  </div>)
}
