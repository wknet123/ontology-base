import { useEffect, useState } from 'react'
import { Row, Col, Card, List, Select, Tag, Button, Typography, App, Empty } from 'antd'
import { api } from '../api'
const { Title } = Typography
export default function Ontology() {
  const { message, modal } = App.useApp()
  const [domains, setDomains] = useState<any[]>([])
  const [domainId, setDomainId] = useState('')
  const [concepts, setConcepts] = useState<any[]>([])
  const [detail, setDetail] = useState<any>(null)
  useEffect(() => { api.domains().then(setDomains) }, [])
  useEffect(() => { api.concepts(domainId || undefined).then(setConcepts) }, [domainId])
  const open = (id: string) => api.concept(id).then(setDetail)
  const delConcept = () => { if (!detail) return; const cid = detail.concept.id; api.conceptReferences(cid).then(refs => { const ref = refs.total > 0; modal.confirm({ title: `删除概念「${detail.concept.display_name}」`, content: ref ? `被引用：${refs.instances} 实例、${refs.alignments} 对齐、${refs.relationships} 关系、${refs.mappings} 映射、${refs.metrics} 指标。强制删除将级联移除。` : '确认删除？', okText: ref ? '强制删除' : '删除', okButtonProps: { danger: true }, cancelText: '取消', onOk: async () => { await api.deleteConcept(cid, ref); message.success('已删除'); setDetail(null); api.concepts(domainId || undefined).then(setConcepts) } }) }) }
  return (<div>
    <Title level={4}>本体管理</Title>
    <Select allowClear placeholder='全部领域' style={{ width: 220, marginBottom: 16 }} value={domainId || undefined} onChange={v => setDomainId(v || '')} options={domains.map(d => ({ value: d.id, label: d.display_name }))} />
    <Row gutter={16}>
      <Col xs={24} md={10}><Card size='small' title={`概念（${concepts.length}）`}>
        <List size='small' dataSource={concepts} renderItem={(c: any) => <List.Item style={{ cursor: 'pointer' }} onClick={() => open(c.id)}><List.Item.Meta title={<span>{c.display_name || c.name} <span style={{ color: '#64748b' }}>{c.name}</span></span>} /><Tag color={c.cert_state === 'certified' ? 'green' : 'orange'}>{c.cert_state}</Tag></List.Item>} />
      </Card></Col>
      <Col xs={24} md={14}><Card size='small'>
        {!detail ? <Empty description='点击左侧概念查看详情' /> : <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}><Title level={5} style={{ margin: 0 }}>{detail.concept.display_name}</Title><Button danger size='small' onClick={delConcept}>删除</Button></div>
          <p style={{ color: '#94a3b8' }}>{detail.concept.description}</p>
          <div style={{ fontSize: 12, color: '#64748b' }}>领域：{detail.domain_name} · 同义词：{(detail.concept.synonyms || []).join('、')}</div>
          <Card size='small' type='inner' title='属性' style={{ marginTop: 12 }}>{detail.attributes.map((a: any) => <div key={a.id}>· {a.name} <Tag>{a.dtype}</Tag> {a.description}</div>)}</Card>
          <Card size='small' type='inner' title='关系' style={{ marginTop: 12 }}>{detail.relationships.map((r: any) => <div key={r.id}>· {r.kind} → {r.to} {r.validated && <Tag color='green'>已验证</Tag>} {r.description}</div>)}</Card>
          <Card size='small' type='inner' title='指标' style={{ marginTop: 12 }}>{detail.metrics.map((m: any) => <div key={m.id}>· {m.name} — {m.description}<pre style={{ fontSize: 12, background: '#0b1220', padding: 8, borderRadius: 6 }}>{m.sql_text}</pre></div>)}</Card>
        </div>}
      </Card></Col>
    </Row>
  </div>)
}
