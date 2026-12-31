import { useState } from 'react'
import { api, getToken, setToken } from '../api'
export default function Settings() {
  const [token, setTokenState] = useState(getToken())
  const [health, setHealth] = useState<any>(null)
  const [msg, setMsg] = useState('')
  const save = () => { setToken(token); setMsg('已保存到浏览器本地') }
  const check = async () => { try { setHealth(await api.health()) } catch (e) { setHealth({ error: String(e) }) } }
  return (<div className='space-y-4 max-w-2xl'>
    <h1 className='text-xl font-semibold'>设置</h1>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-2'>
      <div className='text-sm font-medium'>API Token</div>
      <div className='flex gap-2'><input className='bg-slate-800 rounded px-3 py-2 text-sm flex-1' value={token} onChange={e => setTokenState(e.target.value)} /><button className='bg-indigo-600 rounded px-3 py-2 text-sm' onClick={save}>保存</button></div>
      {msg && <div className='text-xs text-slate-400'>{msg}</div>}
      <div className='text-xs text-slate-500'>默认开发 Token：ontology-dev-token（见 .env）。</div>
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 space-y-2'>
      <div className='text-sm font-medium'>服务健康</div>
      <button className='bg-slate-700 rounded px-3 py-1 text-sm' onClick={check}>检查 core-api</button>
      {health && <pre className='text-xs bg-slate-800 rounded p-2 overflow-auto'>{JSON.stringify(health, null, 2)}</pre>}
    </div>
    <div className='rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm text-slate-400 space-y-1'>
      <div className='text-slate-200 font-medium'>MCP 接入</div>
      <div>Streamable HTTP：<code className='text-indigo-300'>http://&lt;host&gt;:3103/mcp</code></div>
      <div>工具：check_readiness / list_domains / search_ontology / get_concept / list_sources</div>
    </div>
  </div>)
}
