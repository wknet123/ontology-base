import { NavLink } from 'react-router-dom'
import type { ReactNode } from 'react'
const nav = [
  { to: '/', label: '总览' },
  { to: '/sources', label: '数据接入' },
  { to: '/ontology', label: '本体管理' },
  { to: '/search', label: '本体检索' },
  { to: '/graph', label: '本体图谱' },
  { to: '/governance', label: '治理认证' },
  { to: '/settings', label: '设置' },
]
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <div className='min-h-screen bg-slate-950 text-slate-100 flex'>
      <aside className='w-56 shrink-0 border-r border-slate-800 p-4 flex flex-col gap-1'>
        <div className='text-lg font-semibold mb-4 px-2'>Ontology Base</div>
        {nav.map(n => (
          <NavLink key={n.to} to={n.to} end={n.to === '/'} className={({ isActive }) => `px-3 py-2 rounded-md text-sm ${isActive ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'}`}>{n.label}</NavLink>
        ))}
        <div className='mt-auto text-xs text-slate-500 px-2'>本体数据中台 · M0</div>
      </aside>
      <main className='flex-1 p-6 overflow-auto'>{children}</main>
    </div>
  )
}
