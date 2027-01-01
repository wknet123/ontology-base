import { useState } from 'react'
import DatabasePanel from './DatabasePanel'
import FeishuPanel from './FeishuPanel'
import UploadPanel from './UploadPanel'
const KINDS = [{ kind: 'database', label: '业务数据库' }, { kind: 'feishu_drive', label: '飞书网盘' }, { kind: 'upload', label: '文档上传' }]
export default function CreateModal({ domains, notify, reload, onClose, initialKind }: any) {
  const [kind, setKind] = useState(initialKind && initialKind !== 'all' && initialKind !== 'api' ? initialKind : 'database')
  const props = { domains, notify, reload, onDone: onClose }
  return (<div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4' onClick={onClose}>
    <div className='bg-slate-900 border border-slate-700 rounded-lg w-[42rem] max-w-full max-h-[88vh] overflow-auto' onClick={e => e.stopPropagation()}>
      <div className='flex items-center justify-between p-4 border-b border-slate-800'>
        <div className='text-sm font-medium'>新建来源</div>
        <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={onClose}>关闭</button>
      </div>
      <div className='flex gap-1 px-4 pt-3'>{KINDS.map(k => <button key={k.kind} className={'px-3 py-1 text-sm rounded ' + (kind === k.kind ? 'bg-indigo-600' : 'bg-slate-800')} onClick={() => setKind(k.kind)}>{k.label}</button>)}</div>
      <div className='p-4'>
        {kind === 'database' && <DatabasePanel {...props} />}
        {kind === 'feishu_drive' && <FeishuPanel {...props} />}
        {kind === 'upload' && <UploadPanel {...props} />}
      </div>
    </div>
  </div>)
}
