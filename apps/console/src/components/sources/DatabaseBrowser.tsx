import { useEffect, useState } from 'react'
import { Modal, Select, Table, Tabs, Button, App, Space, Tag, Empty } from 'antd'
import { api } from '../../api'
export default function DatabaseBrowser({ source, onClose }: any) {
  const { message } = App.useApp()
  const [schemas, setSchemas] = useState<string[]>([])
  const [schema, setSchema] = useState('public')
  const [tables, setTables] = useState<any[]>([])
  const [selected, setSelected] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { api.dbSchemas(source.id).then((s: string[]) => { setSchemas(s); const def = s.includes('public') ? 'public' : s.find(x => !x.startsWith('information_schema') && !x.startsWith('pg_')) || s[0]; setSchema(def) }).catch(e => message.error(String(e))) }, [])
  useEffect(() => { if (schema) { api.dbTables(source.id, schema).then(setTables).catch(e => message.error(String(e))); setDetail(null) } }, [schema])
  const openDetail = async (t: string) => { const cols = await api.dbColumns(source.id, schema, t); const rows = await api.dbRows(source.id, schema, t, 20); setDetail({ table: t, cols, rows }) }
  const ingest = async () => { if (!selected.length) { message.warning('请至少勾选一张表'); return } setBusy(true); const hide = message.loading(`接入 ${selected.length} 张表…`, 0); try { const r = await api.dbIngestSelect({ source_id: source.id, schema, tables: selected }); hide(); message.success('接入完成: ' + JSON.stringify(r.stats)) } catch (e) { hide(); message.error(String(e)) } setBusy(false) }
  return (<Modal open title={`数据库浏览 · ${source.name}`} onCancel={onClose} width={880}
    footer={<Space><span style={{ color: '#94a3b8', fontSize: 12 }}>勾选纳入本体的表</span><Button type='primary' loading={busy} disabled={!selected.length} onClick={ingest}>接入选中表（{selected.length}）</Button><Button onClick={onClose}>关闭</Button></Space>}>
    <Space style={{ marginBottom: 12 }}>
      <span style={{ color: '#94a3b8' }}>Schema</span>
      <Select value={schema} onChange={setSchema} style={{ width: 220 }} options={schemas.map(s => ({ value: s, label: s }))} />
    </Space>
    <Table size='small' rowKey='name' dataSource={tables} pagination={false} scroll={{ y: 240 }} style={{ marginBottom: 16 }}
      rowSelection={{ selectedRowKeys: selected, onChange: setSelected }}
      onRow={(r: any) => ({ onClick: () => openDetail(r.name), style: { cursor: 'pointer' } })}
      columns={[{ title: '表', dataIndex: 'name', render: (v: string) => <a>{v}</a> }, { title: '行数', dataIndex: 'row_count', width: 90 }, { title: '注释', dataIndex: 'comment', ellipsis: true }]} />
    {!detail ? <Empty description='点击上方表名查看字段与记录预览' /> : <Tabs items={[
      { key: 'columns', label: `字段 ${detail.cols.length}`, children: <Table size='small' rowKey='name' pagination={false} scroll={{ y: 320 }} dataSource={detail.cols} columns={[{ title: '字段', dataIndex: 'name', width: 200 }, { title: '类型', dataIndex: 'type', width: 160 }, { title: '键', width: 70, render: (_: any, r: any) => r.primary ? <Tag color='gold'>PK</Tag> : r.foreign ? <Tag>FK</Tag> : '' }, { title: '注释', dataIndex: 'comment', ellipsis: true }]} /> },
      { key: 'rows', label: '记录预览', children: <Table size='small' rowKey={(_: any, i: any) => i} pagination={false} scroll={{ x: 'max-content', y: 320 }} dataSource={detail.rows.rows} columns={detail.rows.columns.map((c: string) => ({ title: c, dataIndex: c, render: (v: any) => String(v ?? '') }))} /> },
    ]} />}
  </Modal>)
}
