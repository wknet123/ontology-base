import { useState, useRef } from 'react'
import { api, getToken } from '../../api'
export default function UploadPanel({ domains, notify, reload, onDone }: any) {
  const [file, setFile] = useState<File | null>(null)
  const [domainId, setDomainId] = useState('')
  const [lo, setLo] = useState('')
  const [drag, setDrag] = useState(false)
  const [status, setStatus] = useState('idle')
  const [percent, setPercent] = useState(0)
  const [result, setResult] = useState<any>(null)
  const xhrRef = useRef<XMLHttpRequest | null>(null)
  const submit = () => {
    if (!file || !domainId) { notify({ ok: false, msg: '请选择文件与领域' }); return }
    const fd = new FormData(); fd.append('file', file); fd.append('domain_id', domainId); fd.append('source_name', 'upload'); if (lo) fd.append('light_ontology', lo)
    const xhr = new XMLHttpRequest(); xhrRef.current = xhr
    xhr.open('POST', '/api/v1/upload')
    xhr.setRequestHeader('Authorization', `Bearer ${getToken()}`)
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) { const p = Math.round(e.loaded / e.total * 100); setPercent(p); if (p >= 100) setStatus('extracting') } }
    xhr.onload = () => { if (xhr.status >= 200 && xhr.status < 300) { setResult(JSON.parse(xhr.responseText)); setStatus('done'); notify({ ok: true, msg: '上传抽取完成，请预览确认' }) } else { setStatus('error'); notify({ ok: false, msg: `${xhr.status} ${xhr.responseText}` }) } }
    xhr.onerror = () => { setStatus('error'); notify({ ok: false, msg: '上传失败' }) }
    xhr.onabort = () => setStatus('cancelled')
    setStatus('uploading'); setPercent(0); setResult(null); xhr.send(fd)
  }
  const cancel = async () => {
    if (status === 'uploading' || status === 'extracting') { xhrRef.current?.abort() }
    else if (status === 'done' && result?.document_id) { await api.deleteDocument(result.document_id, true); notify({ ok: true, msg: '已取消并删除文档' }); setStatus('idle'); setResult(null); setFile(null); reload() }
  }
  const confirm = () => { setStatus('idle'); setResult(null); setFile(null); setPercent(0); reload(); onDone?.() }
  const working = status === 'uploading' || status === 'extracting'
  return (<div className='space-y-3'>
    <div className={'rounded-lg border-2 border-dashed p-6 text-center text-sm ' + (drag ? 'border-indigo-500 bg-slate-800' : 'border-slate-700 bg-slate-900')}
      onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
      onDrop={e => { e.preventDefault(); setDrag(false); setFile(e.dataTransfer.files?.[0] || null) }}>
      {file ? <span className='text-indigo-300'>{file.name}（{(file.size / 1024).toFixed(1)} KB）</span> : <span className='text-slate-400'>拖拽文件到此处，或</span>}
      <label className='ml-2 text-indigo-400 cursor-pointer'>选择文件<input type='file' className='hidden' onChange={e => setFile(e.target.files?.[0] || null)} /></label>
      <div className='text-xs text-slate-500 mt-1'>支持 PDF / DOCX / MD / TXT</div>
    </div>
    <div className='flex flex-wrap gap-2'>
      <select className='bg-slate-800 rounded px-2 py-1 text-sm' value={domainId} onChange={e => setDomainId(e.target.value)} disabled={working}><option value=''>选择领域</option>{domains.map((d: any) => <option key={d.id} value={d.id}>{d.display_name}</option>)}</select>
      {status === 'idle' && <button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={submit} disabled={!file || !domainId}>上传并抽取</button>}
      {working && <button className='bg-red-600 rounded px-3 py-1 text-sm' onClick={cancel}>取消</button>}
    </div>
    {status === 'idle' && <textarea className='w-full bg-slate-800 rounded px-2 py-1 text-xs font-mono' rows={3} placeholder='可选：轻本体 YAML（留空用该领域已存轻本体）' value={lo} onChange={e => setLo(e.target.value)} />}
    {working && <div className='space-y-1'>
      <div className='h-2 bg-slate-800 rounded overflow-hidden'><div className='h-full bg-indigo-500 transition-all' style={{ width: percent + '%' }} /></div>
      <div className='text-xs text-slate-400'>{status === 'uploading' ? `上传中 ${percent}%` : '上传完成，服务端解析抽取中…'}</div>
    </div>}
    {status === 'done' && result && <div className='rounded-lg border border-green-700 bg-green-950 p-3 space-y-2'>
      <div className='text-sm text-green-300'>✓ 抽取完成 · 预览</div>
      <div className='text-xs text-slate-300'>文档：{result.document_id}</div>
      <div className='flex gap-4 text-xs text-slate-300'>{Object.entries(result.stats || {}).filter(([k]) => k !== 'errors').map(([k, v]) => <span key={k}>{k}: <b>{String(v)}</b></span>)}</div>
      <div className='flex gap-2'><button className='bg-indigo-600 rounded px-3 py-1 text-sm' onClick={confirm}>确认保留</button><button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={cancel}>取消并删除</button></div>
    </div>}
    {(status === 'error' || status === 'cancelled') && <div className='text-xs text-red-400'>{status === 'cancelled' ? '已取消' : '上传出错'} <button className='text-indigo-400 ml-2' onClick={() => setStatus('idle')}>重试</button></div>}
  </div>)
}
