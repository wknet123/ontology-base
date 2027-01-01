import { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Typography, App } from 'antd'
import { api } from '../api'
const { Title } = Typography
export default function Governance() {
  const { message } = App.useApp()
  const [queue, setQueue] = useState<any>(null)
  const [aligns, setAligns] = useState<any[]>([])
  const [concepts, setConcepts] = useState<any[]>([])
  const load = () => { api.reviewQueue().then(setQueue); api.alignments().then(setAligns); api.concepts().then(setConcepts) }
  useEffect(load, [])
  const certConcept = async (id: string) => { await api.certify({ subject_type: 'concept', subject_id: id, state: 'certified', actor: 'console' }); message.success('已认证'); load() }
  const revokeConcept = async (id: string) => { await api.revoke({ subject_type: 'concept', subject_id: id, actor: 'console' }); message.success('已撤销'); load() }
  const certAlign = async (id: string) => { await api.certifyAlignment(id, 'certified'); load() }
  const revokeAlign = async (id: string) => { await api.revokeAlignment(id); load() }
  const certified = concepts.filter(c => c.cert_state === 'certified')
  return (<div>
    <Title level={4}>治理认证</Title>
    <Card size='small' title='待审概念（draft）' style={{ marginBottom: 16 }}>
      <Table size='small' rowKey='id' pagination={false} dataSource={queue?.concepts || []} columns={[{ title: '概念', dataIndex: 'name' }, { title: '生成', dataIndex: 'gen_status', render: (v: string) => <Tag>{v}</Tag> }, { title: '操作', align: 'right' as const, render: (_: any, r: any) => <Button size='small' type='primary' onClick={() => certConcept(r.id)}>认证</Button> }]} />
    </Card>
    <Card size='small' title='已认证概念（可撤销）' style={{ marginBottom: 16 }}>
      <Table size='small' rowKey='id' pagination={false} dataSource={certified} columns={[{ title: '概念', render: (_: any, r: any) => r.display_name || r.name }, { title: '状态', render: () => <Tag color='green'>certified</Tag> }, { title: '操作', align: 'right' as const, render: (_: any, r: any) => <Button size='small' onClick={() => revokeConcept(r.id)}>撤销认证</Button> }]} />
    </Card>
    <Card size='small' title='低置信实例（<0.8）' style={{ marginBottom: 16 }}>
      <Table size='small' rowKey='id' pagination={false} dataSource={queue?.instances || []} columns={[{ title: '实例', dataIndex: 'natural_key' }, { title: '置信度', dataIndex: 'confidence', render: (v: number) => <Tag color='orange'>{v}</Tag> }]} />
    </Card>
    <Card size='small' title='跨域对齐'>
      <Table size='small' rowKey='id' pagination={false} dataSource={aligns} columns={[{ title: '左', dataIndex: 'left' }, { title: '右', dataIndex: 'right' }, { title: '类型', dataIndex: 'kind', render: (v: string) => <Tag>{v}</Tag> }, { title: '置信度', dataIndex: 'confidence', render: (v: number) => v.toFixed(2) }, { title: '状态', dataIndex: 'cert_state', render: (v: string) => <Tag color={v === 'certified' ? 'green' : 'orange'}>{v}</Tag> }, { title: '操作', align: 'right' as const, render: (_: any, r: any) => r.cert_state !== 'certified' ? <Button size='small' type='primary' onClick={() => certAlign(r.id)}>认证</Button> : <Button size='small' onClick={() => revokeAlign(r.id)}>撤销</Button> }]} />
    </Card>
  </div>)
}
