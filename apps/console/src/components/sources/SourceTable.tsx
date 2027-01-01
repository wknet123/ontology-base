const EditIcon = () => (<svg width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='currentColor' strokeWidth='2' strokeLinecap='round' strokeLinejoin='round'><path d='M12 20h9' /><path d='M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z' /></svg>)
const TrashIcon = () => (<svg width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='currentColor' strokeWidth='2' strokeLinecap='round' strokeLinejoin='round'><path d='M3 6h18' /><path d='M8 6V4h8v2' /><path d='M19 6l-1 14H6L5 6' /><path d='M10 11v6M14 11v6' /></svg>)
const FileIcon = () => (<svg width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='currentColor' strokeWidth='2' strokeLinecap='round' strokeLinejoin='round'><path d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z' /><path d='M14 2v6h6' /></svg>)
export default function SourceTable({ sources, kind, busy, onRun, onEdit, onDelete, onBrowse, onDocs }: any) {
  if (!sources.length) return <div className='text-slate-500 text-sm py-3'>暂无来源</div>
  const showKind = kind === 'all'
  return (<table className='w-full text-sm'>
    <thead><tr className='text-slate-400 text-left'><th className='py-1'>名称</th>{showKind && <th>类型</th>}<th>状态</th><th className='text-right'>操作</th></tr></thead>
    <tbody>{sources.map((s: any) => {
      const k = showKind ? s.kind : kind
      const actionable = k === 'database' || k === 'feishu_drive'
      const runLabel = k === 'feishu_drive' ? '同步' : '接入'
      return (<tr key={s.id} className='border-t border-slate-800'>
        <td className='py-2'><button className='text-indigo-300 hover:underline' title={actionable ? '浏览数据源' : '查看文档'} onClick={() => actionable ? onBrowse(s) : onDocs(s)}>{s.name}</button></td>
        {showKind && <td className='text-slate-400'>{s.kind}</td>}<td>{s.status}</td>
        <td className='text-right whitespace-nowrap'>
          <span className='inline-flex items-center gap-2'>
            {actionable && <button className='text-indigo-400 text-xs disabled:opacity-40' disabled={busy === s.id} onClick={() => onRun(s)}>{busy === s.id ? '进行中…' : runLabel}</button>}
            <button className='text-slate-400 hover:text-indigo-300' title='查看文档' onClick={() => onDocs(s)}><FileIcon /></button>
            <button className='text-slate-400 hover:text-indigo-300' title='编辑' onClick={() => onEdit(s)}><EditIcon /></button>
            <button className='text-slate-400 hover:text-red-400' title='删除' onClick={() => onDelete(s)}><TrashIcon /></button>
          </span>
        </td></tr>)
    })}</tbody>
  </table>)
}
