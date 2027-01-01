import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Input, Select, Radio, Card, Tag, Collapse, Typography, Empty, Space, Switch, Alert } from 'antd'
import { api } from '../api'
const { Title } = Typography
function Hit({ h }: any) {
  return (<Card size='small' style={{ marginBottom: 8, opacity: h.extra?.disconnected ? 0.7 : 1 }}>
    <div style={{ display: 'flex', justifyContent: 'space-between' }}><span><Tag color='blue'>[{h.extra?.index}]</Tag><b>{h.title || h.name}</b> <Tag>{h.type}</Tag>{h.extra?.disconnected && <Tag color='red'>已断开</Tag>}</span><span style={{ fontSize: 12, color: '#94a3b8' }}>{h.domain_name} · {h.score.toFixed(3)}</span></div>
    <div className='kb-content' style={{ fontSize: 13, marginTop: 4 }} dangerouslySetInnerHTML={{ __html: h.highlighted || h.content || h.description }} />
    <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{h.citation}{h.location ? ' · ' + h.location : ''}{h.source_name ? ' · 来源:' + h.source_name : ''}</div>
    {h.attributes?.length ? <div style={{ marginTop: 8 }}><Space wrap size={4}>{h.attributes.slice(0, 8).map((a: any, i: number) => <Tag key={i}>{a.name}: {String(a.value).slice(0, 30)}</Tag>)}</Space></div> : null}
    {h.evidence?.length ? <Collapse ghost size='small' items={[{ key: '1', label: `证据原文 ${h.evidence.length}`, children: <div>{h.evidence.map((e: any, i: number) => <div key={i} style={{ fontSize: 12, color: '#94a3b8', borderLeft: '2px solid #334155', paddingLeft: 8, marginBottom: 4 }}>{e.attr}: {e.text}</div>)}</div> }]} /> : null}
  </Card>)
}
export default function Search() {
  const [params] = useSearchParams()
  const [domains, setDomains] = useState<any[]>([])
  const [sources, setSources] = useState<any[]>([])
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState('cross_domain')
  const [domainId, setDomainId] = useState('')
  const [sourceId, setSourceId] = useState('')
  const [res, setRes] = useState<any>(null)
  const [grouped, setGrouped] = useState(true)
  const [includeDisc, setIncludeDisc] = useState(true)
  const doSearch = async (qq: string, m: string, src: string, dom: string, inc: boolean) => {
    const scoped = (m === 'source' && src) || (m === 'domain' && dom)
    if (!qq && !scoped) return
    try { setRes(await api.search({ query: qq, mode: m, domains: m === 'domain' && dom ? [dom] : [], sources: m === 'source' && src ? [src] : [], top_k: qq ? 10 : 50, pipeline: qq ? 'hybrid' : 'keyword', include_disconnected: inc })) } catch (e) { }
  }
  useEffect(() => { api.domains().then(setDomains); api.sources().then(setSources) }, [])
  useEffect(() => {
    const src = params.get('source') || ''; const dom = params.get('domain') || ''; const q = params.get('q') || ''
    if (src) { setMode('source'); setSourceId(src); setQuery(q); doSearch(q, 'source', src, '', true) }
    else if (dom) { setMode('domain'); setDomainId(dom); setQuery(q); doSearch(q, 'domain', '', dom, true) }
  }, [])
  const run = (q?: string) => doSearch((q ?? query).trim(), mode, sourceId, domainId, includeDisc)
  const srcName = sources.find(s => s.id === sourceId)?.name
  const domName = domains.find(d => d.id === domainId)?.display_name
  return (<div>
    <Title level={4}>本体检索</Title>
    {(mode === 'source' && srcName) && <Alert style={{ marginBottom: 12 }} type='info' showIcon message={`已锁定来源：${srcName}（检索其摄入的本体内容，空查询浏览全部）`} />}
    {(mode === 'domain' && domName) && <Alert style={{ marginBottom: 12 }} type='info' showIcon message={`已锁定领域：${domName}`} />}
    <Space wrap style={{ marginBottom: 16 }}>
      <Input.Search placeholder='输入业务术语，如：合同 / 收入 / 客户' style={{ width: 320 }} enterButton='检索' value={query} onChange={e => setQuery(e.target.value)} onSearch={run} allowClear />
      <Radio.Group value={mode} onChange={e => setMode(e.target.value)} optionType='button' options={[{ value: 'domain', label: '分领域' }, { value: 'source', label: '分来源' }, { value: 'cross_domain', label: '跨领域' }]} />
      {mode === 'domain' && <Select placeholder='选择领域' style={{ width: 160 }} value={domainId || undefined} onChange={v => setDomainId(v || '')} options={domains.map(d => ({ value: d.id, label: d.display_name }))} />}
      {mode === 'source' && <Select placeholder='选择来源' style={{ width: 180 }} value={sourceId || undefined} onChange={v => setSourceId(v || '')} options={sources.map(s => ({ value: s.id, label: s.name }))} />}
    </Space>
    {res && <div>
      <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>模式：{res.mode} · 命中 {res.hits.length}{res.expanded_terms?.length ? ` · 跨域展开：${res.expanded_terms.join('、')}` : ''}
        <Switch size='small' checked={grouped} onChange={setGrouped} style={{ marginLeft: 8 }} /> 按来源分组
        <Switch size='small' checked={includeDisc} onChange={v => { setIncludeDisc(v); doSearch(query.trim(), mode, sourceId, domainId, v) }} style={{ marginLeft: 8 }} /> 含断开来源
      </div>
      {grouped ? res.groups.map((g: any) => <div key={g.source} style={{ marginBottom: 16 }}><div style={{ fontWeight: 600, marginBottom: 8 }}>📄 {g.source}{g.source_kind ? ` (${g.source_kind})` : ''} · {g.hits.length} 条</div>{g.hits.map((h: any) => <Hit key={h.id} h={h} />)}</div>) : res.hits.map((h: any) => <Hit key={h.id} h={h} />)}
      {!res.hits.length && <Empty description='无命中' />}
    </div>}
  </div>)
}
