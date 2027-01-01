import { useEffect, useRef, useState } from 'react'
import G6 from '@antv/g6'
import { Select, Checkbox, Card, Button, Typography, Row, Col, Tag, App, Empty, Space } from 'antd'
import { api } from '../api'
const { Title } = Typography
const COLORS: Record<string, string> = { finance: '#6366f1', crm: '#10b981', xinlv: '#f59e0b', erp: '#3b82f6', wwi: '#ec4899' }
export default function Graph() {
  const { message } = App.useApp()
  const ref = useRef<HTMLDivElement>(null)
  const graphRef = useRef<any>(null)
  const [domains, setDomains] = useState<any[]>([])
  const [domainId, setDomainId] = useState('')
  const [align, setAlign] = useState(true)
  const [detail, setDetail] = useState<any>(null)
  const [stats, setStats] = useState({ nodes: 0, edges: 0 })
  useEffect(() => { api.domains().then(setDomains) }, [])
  useEffect(() => {
    let destroyed = false
    api.graph(domainId || undefined, align).then((data: any) => {
      if (destroyed || !ref.current) return
      setStats({ nodes: data.nodes.length, edges: data.edges.length })
      const nodes = data.nodes.map((n: any) => ({ id: n.id, label: n.label, size: 24 + Math.min(n.instances, 8) * 3, style: { fill: COLORS[n.domain] || '#64748b', stroke: n.cert_state === 'certified' ? '#22c55e' : '#1e293b', lineWidth: n.cert_state === 'certified' ? 3 : 1, opacity: n.disconnected ? 0.3 : 1 } }))
      const edges = data.edges.map((e: any) => ({ source: e.source, target: e.target, style: { ...(e.type === 'alignment' ? { stroke: '#f59e0b', lineDash: [4, 4], endArrow: true } : { stroke: '#475569', endArrow: true }), opacity: e.disconnected ? 0.25 : 1 } }))
      if (graphRef.current) { graphRef.current.destroy(); graphRef.current = null }
      const g = new G6.Graph({ container: ref.current, width: ref.current.clientWidth, height: 560, modes: { default: ['drag-canvas', 'zoom-canvas', 'drag-node'] }, layout: { type: 'gForce', preventOverlap: true, nodeStrength: 600, edgeStrength: 150 }, defaultNode: { size: 26, labelCfg: { position: 'bottom', style: { fill: '#e2e8f0', fontSize: 11 } } }, defaultEdge: { style: { stroke: '#475569', endArrow: true } } })
      g.data({ nodes, edges }); g.render()
      g.on('node:click', (evt: any) => { const id = evt.item.getModel().id; api.concept(id).then(setDetail) })
      graphRef.current = g
    })
    return () => { destroyed = true }
  }, [domainId, align])
  useEffect(() => () => { if (graphRef.current) graphRef.current.destroy() }, [])
  const certify = async () => { if (detail) { await api.certify({ subject_type: 'concept', subject_id: detail.concept.id, state: 'certified', actor: 'console' }); message.success('已认证'); api.concept(detail.concept.id).then(setDetail) } }
  const revoke = async () => { if (detail) { await api.revoke({ subject_type: 'concept', subject_id: detail.concept.id, actor: 'console', note: 'graph revoke' }); message.success('已撤销'); api.concept(detail.concept.id).then(setDetail) } }
  return (<div>
    <Title level={4}>本体图谱</Title>
    <Space wrap style={{ marginBottom: 16 }}>
      <Select allowClear placeholder='全部领域' style={{ width: 200 }} value={domainId || undefined} onChange={v => setDomainId(v || '')} options={domains.map(d => ({ value: d.id, label: d.display_name }))} />
      <Checkbox checked={align} onChange={e => setAlign(e.target.checked)}>显示跨域对齐</Checkbox>
      <span style={{ color: '#64748b', fontSize: 12 }}>节点 {stats.nodes} · 边 {stats.edges} · 实线=关系 虚线=对齐 绿框=已认证</span>
    </Space>
    <Row gutter={16}>
      <Col xs={24} md={17}><Card bodyStyle={{ padding: 8 }}><div ref={ref} style={{ height: 560, width: '100%' }} /></Card></Col>
      <Col xs={24} md={7}><Card size='small'>
        {!detail ? <Empty description='点击节点查看概念详情' /> : <div>
          <Title level={5}>{detail.concept.display_name}</Title>
          <p style={{ color: '#94a3b8' }}>{detail.concept.description}</p>
          <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>领域 {detail.domain_name} · <Tag color={detail.concept.cert_state === 'certified' ? 'green' : 'orange'}>{detail.concept.cert_state}</Tag></div>
          <div style={{ fontWeight: 600 }}>属性 {detail.attributes.length}</div>{detail.attributes.slice(0, 6).map((a: any) => <div key={a.id} style={{ color: '#cbd5e1' }}>· {a.name}</div>)}
          <div style={{ fontWeight: 600, marginTop: 8 }}>关系 {detail.relationships.length}</div>{detail.relationships.slice(0, 6).map((r: any) => <div key={r.id} style={{ color: '#cbd5e1' }}>· {r.kind}</div>)}
          <div style={{ marginTop: 12 }}>{detail.concept.cert_state !== 'certified' ? <Button type='primary' size='small' onClick={certify}>认证此概念</Button> : <Button size='small' onClick={revoke}>撤销认证</Button>}</div>
        </div>}
      </Card></Col>
    </Row>
  </div>)
}
