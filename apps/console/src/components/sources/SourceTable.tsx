export default function SourceTable({ sources, kind, busy, onTest, onRun, onEdit, onDelete, onBrowse }: any) {
  const runLabel = kind === 'feishu_drive' ? '同步' : '接入'
  const actionable = kind === 'database' || kind === 'feishu_drive'
  if (!sources.length) return <div className='text-slate-500 text-sm py-3'>该类型暂无来源</div>
  return (<table className='w-full text-sm'>
    <thead><tr className='text-slate-400 text-left'><th className='py-1'>名称</th><th>状态</th><th className='text-right'>操作</th></tr></thead>
    <tbody>{sources.map((s: any) => (
      <tr key={s.id} className='border-t border-slate-800'>
        <td className='py-2'>{s.name}</td><td>{s.status}</td>
        <td className='text-right space-x-2 whitespace-nowrap'>
          {actionable && <><button className='text-amber-300 text-xs' onClick={() => onBrowse(s)}>浏览</button><button className='text-slate-300 text-xs disabled:opacity-40' disabled={busy === s.id} onClick={() => onTest(s)}>测试</button>
            <button className='text-indigo-400 text-xs disabled:opacity-40' disabled={busy === s.id} onClick={() => onRun(s)}>{busy === s.id ? '进行中…' : runLabel}</button></>}
          <button className='text-slate-300 text-xs' onClick={() => onEdit(s)}>编辑</button>
          <button className='text-red-400 text-xs' onClick={() => onDelete(s)}>删除</button>
        </td>
      </tr>))}</tbody>
  </table>)
}
