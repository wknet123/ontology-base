import { useEffect, useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, Switch, Tag, Typography, App, Space, Popconfirm } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import { api } from '../api'
const { Title } = Typography
const CATS = ['metric', 'date_anchor', 'column_semantics', 'term_direction', 'general']
export default function SemanticRules() {
  const { message } = App.useApp()
  const [rules, setRules] = useState<any[]>([])
  const [domains, setDomains] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [form] = Form.useForm()
  const load = () => { api.semanticRules().then(setRules); api.domains().then(setDomains) }
  useEffect(load, [])
  const startNew = () => { setEditing(null); form.resetFields(); form.setFieldsValue({ category: 'general', enabled: true }); setOpen(true) }
  const startEdit = (r: any) => { setEditing(r); form.setFieldsValue(r); setOpen(true) }
  const save = async () => { const v = await form.validateFields(); if (editing) { await api.updateRule(editing.id, v); message.success('已更新') } else { await api.createRule(v); message.success('已创建') } setOpen(false); load() }
  const del = async (id: string) => { await api.deleteRule(id); message.success('已删除'); load() }
  const toggle = async (r: any) => { await api.updateRule(r.id, { enabled: !r.enabled }); load() }
  const domName = (id: string) => id ? (domains.find(d => d.id === id)?.display_name || id) : '全局'
  return (<div>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
      <Title level={4} style={{ margin: 0 }}>领域语义规则</Title>
      <Button type='primary' icon={<PlusOutlined />} onClick={startNew}>新建规则</Button>
    </div>
    <Typography.Paragraph type='secondary'>配置业务语义约定（指标口径/日期锚定/列语义/术语方向），数据问答生成 SQL 时按领域+全局注入。新增约定无需改代码。</Typography.Paragraph>
    <Table size='small' rowKey='id' dataSource={rules} pagination={false} columns={[
      { title: '名称', dataIndex: 'name' },
      { title: '类别', dataIndex: 'category', render: (v: string) => <Tag>{v}</Tag> },
      { title: '适用', dataIndex: 'domain_id', render: (v: string) => domName(v) },
      { title: '规则', dataIndex: 'rule_text', ellipsis: true },
      { title: '启用', dataIndex: 'enabled', render: (v: boolean, r: any) => <Switch size='small' checked={v} onChange={() => toggle(r)} /> },
      { title: '操作', align: 'right' as const, render: (_: any, r: any) => <Space><Button size='small' type='link' onClick={() => startEdit(r)}>编辑</Button><Popconfirm title='删除该规则？' onConfirm={() => del(r.id)}><Button size='small' type='link' danger>删除</Button></Popconfirm></Space> },
    ]} />
    <Modal open={open} title={editing ? '编辑规则' : '新建规则'} onCancel={() => setOpen(false)} onOk={save} width={640}>
      <Form form={form} layout='vertical'>
        <Form.Item name='name' label='名称' rules={[{ required: true }]}><Input /></Form.Item>
        <Form.Item name='category' label='类别'><Select options={CATS.map(c => ({ value: c, label: c }))} /></Form.Item>
        <Form.Item name='domain_id' label='适用领域（留空＝全局）'><Select allowClear options={domains.map(d => ({ value: d.id, label: d.display_name }))} /></Form.Item>
        <Form.Item name='rule_text' label='规则内容' rules={[{ required: true }]}><Input.TextArea rows={4} /></Form.Item>
        <Form.Item name='enabled' label='启用' valuePropName='checked'><Switch /></Form.Item>
      </Form>
    </Modal>
  </div>)
}
