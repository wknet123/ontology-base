import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Tabs, Input, Button, Typography, App, Empty } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import { api } from '../api'
import SourceTable from '../components/sources/SourceTable'
import EditModal from '../components/sources/EditModal'
import CreateModal from '../components/sources/CreateModal'
import DatabaseBrowser from '../components/sources/DatabaseBrowser'
import FeishuBrowser from '../components/sources/FeishuBrowser'
import DocumentBrowser from '../components/sources/DocumentBrowser'
const { Title } = Typography
const TABS = [{ key: 'all', label: '全部' }, { key: 'database', label: '业务数据库' }, { key: 'feishu_drive', label: '飞书网盘' }, { key: 'upload', label: '文档上传' }, { key: 'api', label: 'API 接入' }]
export default function Sources() {
  const { message, modal } = App.useApp()
  const nav = useNavigate()
  const [active, setActive] = useState('all')
  const [query, setQuery] = useState('')
  const [sources, setSources] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [busy, setBusy] = useState<string | null>(null)
  const [editing, setEditing] = useState<any>(null)
  const [browsing, setBrowsing] = useState<any>(null)
  const [docsView, setDocsView] = useState<any>(null)
  const [creating, setCreating] = useState(false)
  const load = () => { api.sources().then(setSources); api.domains().then(setDomains) }
  useEffect(load, [])
  const onRun = async (s: any) => { setBusy(s.id); const hide = message.loading(`${s.kind === 'feishu_drive' ? '同步' : '接入'} ${s.name} 中…`, 0); try { const r = await api.runSource(s.id); hide(); message.success(`完成 ${s.name}: ${JSON.stringify(r.stats || r)}`); load() } catch (e) { hide(); message.error(`失败 ${s.name}: ${e}`) } setBusy(null) }
  const onDelete = (s: any) => { api.sourceReferences(s.id).then(refs => { const referenced = refs.total > 0; modal.confirm({ title: `删除来源「${s.name}」`, content: referenced ? `正被本体引用：${refs.mappings} 个概念映射、${refs.documents} 篇文档、${refs.catalog_tables} 张表目录。强制删除将级联清理派生本体（实例/证据/孤儿概念）。` : '确认删除该来源？', okText: referenced ? '强制删除' : '删除', okButtonProps: { danger: true }, cancelText: '取消', onOk: async () => { await api.deleteSource(s.id, referenced); message.success('已删除并同步清理本体'); load() } }) }) }
  const onDisconnect = (s: any) => { modal.confirm({ title: `断开来源「${s.name}」`, content: '断开保留本体但标记来源已断开：检索可过滤/标红、图谱置灰、关系受影响统计。可重新接入恢复（区别于删除的硬清理）。', okText: '断开', okButtonProps: { danger: true }, cancelText: '取消', onOk: async () => { const r = await api.disconnectSource(s.id); message.success(`已断开，受影响：${r.affected.concepts} 概念 / ${r.affected.relationships} 关系 / ${r.affected.instances} 实例`); load() } }) }
  const filtered = sources.filter(s => (active === 'all' || s.kind === active) && s.name.toLowerCase().includes(query.toLowerCase()))
  const tabItems = TABS.map(t => ({ key: t.key, label: `${t.label} (${t.key === 'all' ? sources.length : sources.filter(s => s.kind === t.key).length})` }))
  return (<div>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
      <Title level={4} style={{ margin: 0 }}>数据接入</Title>
      <Button type='primary' icon={<PlusOutlined />} onClick={() => setCreating(true)}>新建来源</Button>
    </div>
    <Tabs activeKey={active} onChange={setActive} items={tabItems} />
    <Input.Search placeholder='搜索来源名称…' allowClear style={{ width: 300, marginBottom: 16 }} onChange={e => setQuery(e.target.value)} />
    {active === 'api' ? <Empty description='API 接入连接器待实现（REST 拉取 / Webhook 推送）' /> :
      <SourceTable sources={filtered} kind={active} busy={busy} onRun={onRun} onEdit={setEditing} onDelete={onDelete} onBrowse={(s: any) => setBrowsing({ source: s, kind: s.kind })} onDocs={setDocsView} onSearch={(s: any) => nav(`/search?mode=source&source=${s.id}`)} onDisconnect={onDisconnect} />}
    {creating && <CreateModal domains={domains} reload={load} initialKind={active} onClose={() => setCreating(false)} />}
    {editing && <EditModal source={editing} domains={domains} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); message.success('已保存修改') }} />}
    {browsing?.kind === 'database' && <DatabaseBrowser source={browsing.source} onClose={() => setBrowsing(null)} />}
    {browsing?.kind === 'feishu_drive' && <FeishuBrowser source={browsing.source} onClose={() => setBrowsing(null)} />}
    {docsView && <DocumentBrowser source={docsView} onClose={() => setDocsView(null)} />}
  </div>)
}
