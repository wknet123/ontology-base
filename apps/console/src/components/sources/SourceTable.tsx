import { Table, Button, Tag, Tooltip, Space } from 'antd'
import { EditOutlined, DeleteOutlined, FileTextOutlined, SearchOutlined } from '@ant-design/icons'
export default function SourceTable({ sources, kind, busy, onRun, onEdit, onDelete, onBrowse, onDocs, onSearch, onDisconnect }: any) {
  const showKind = kind === 'all'
  const columns: any = [
    { title: '名称', dataIndex: 'name', render: (v: string, s: any) => <a onClick={() => (s.kind === 'database' || s.kind === 'feishu_drive') ? onBrowse(s) : onDocs(s)}>{v}</a> },
    ...(showKind ? [{ title: '类型', dataIndex: 'kind', render: (v: string) => <Tag>{v}</Tag> }] : []),
    { title: '接入状态', render: (_: any, s: any) => s.status === 'disconnected' ? <Tag color='red'>已断开</Tag> : s.ingested ? <Tag color='green'>已接入{s.documents ? ` · ${s.documents}文档` : ''}{s.catalog_tables ? ` · ${s.catalog_tables}表` : ''}</Tag> : <Tag>未接入</Tag> },
    { title: '操作', align: 'right' as const, render: (_: any, s: any) => {
      const actionable = s.kind === 'database' || s.kind === 'feishu_drive'
      const base = s.kind === 'feishu_drive' ? '同步' : '接入'
      const runLabel = (s.ingested || s.status === 'disconnected') ? '重新' + base : base
      return (<Space size={4}>
        {actionable && <Button size='small' type='link' loading={busy === s.id} onClick={() => onRun(s)}>{runLabel}</Button>}
        {actionable && s.ingested && s.status !== 'disconnected' && <Button size='small' type='link' danger onClick={() => onDisconnect(s)}>断开</Button>}
        <Tooltip title='检索本体'><Button size='small' type='text' icon={<SearchOutlined />} onClick={() => onSearch(s)} /></Tooltip>
        <Tooltip title='查看文档'><Button size='small' type='text' icon={<FileTextOutlined />} onClick={() => onDocs(s)} /></Tooltip>
        <Tooltip title='编辑'><Button size='small' type='text' icon={<EditOutlined />} onClick={() => onEdit(s)} /></Tooltip>
        <Tooltip title='删除'><Button size='small' type='text' danger icon={<DeleteOutlined />} onClick={() => onDelete(s)} /></Tooltip>
      </Space>)
    } },
  ]
  return <Table size='small' rowKey='id' dataSource={sources} columns={columns} pagination={{ pageSize: 10, hideOnSinglePage: true }} />
}
