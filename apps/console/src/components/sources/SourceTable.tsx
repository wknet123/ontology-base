import { Table, Button, Tag, Tooltip, Space } from 'antd'
import { EditOutlined, DeleteOutlined, FileTextOutlined, SearchOutlined } from '@ant-design/icons'
export default function SourceTable({ sources, kind, busy, onRun, onEdit, onDelete, onBrowse, onDocs, onSearch }: any) {
  const showKind = kind === 'all'
  const columns: any = [
    { title: '名称', dataIndex: 'name', render: (v: string, s: any) => <a onClick={() => (s.kind === 'database' || s.kind === 'feishu_drive') ? onBrowse(s) : onDocs(s)}>{v}</a> },
    ...(showKind ? [{ title: '类型', dataIndex: 'kind', render: (v: string) => <Tag>{v}</Tag> }] : []),
    { title: '状态', dataIndex: 'status', render: (v: string) => <Tag color='green'>{v}</Tag> },
    { title: '操作', align: 'right' as const, render: (_: any, s: any) => {
      const actionable = s.kind === 'database' || s.kind === 'feishu_drive'
      const runLabel = s.kind === 'feishu_drive' ? '同步' : '接入'
      return (<Space size={4}>
        {actionable && <Button size='small' type='link' loading={busy === s.id} onClick={() => onRun(s)}>{runLabel}</Button>}
        <Tooltip title='检索本体'><Button size='small' type='text' icon={<SearchOutlined />} onClick={() => onSearch(s)} /></Tooltip>
        <Tooltip title='查看文档'><Button size='small' type='text' icon={<FileTextOutlined />} onClick={() => onDocs(s)} /></Tooltip>
        <Tooltip title='编辑'><Button size='small' type='text' icon={<EditOutlined />} onClick={() => onEdit(s)} /></Tooltip>
        <Tooltip title='删除'><Button size='small' type='text' danger icon={<DeleteOutlined />} onClick={() => onDelete(s)} /></Tooltip>
      </Space>)
    } },
  ]
  return <Table size='small' rowKey='id' dataSource={sources} columns={columns} pagination={{ pageSize: 10, hideOnSinglePage: true }} />
}
