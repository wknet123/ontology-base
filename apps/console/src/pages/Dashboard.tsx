import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic, Table, Tag, Typography, Spin, Alert } from 'antd'
import { api } from '../api'
const { Title } = Typography
export default function Dashboard() {
  const [s, setS] = useState<any>(null)
  const [err, setErr] = useState('')
  useEffect(() => { api.stats().then(setS).catch(e => setErr(String(e))) }, [])
  if (err) return <Alert type='error' message='加载失败' description={err + '（请在设置页确认 API Token）'} />
  if (!s) return <Spin size='large' style={{ display: 'block', margin: '80px auto' }} />
  const cards = [['领域', s.counts.domains], ['来源', s.counts.sources], ['概念', s.counts.concepts], ['属性', s.counts.attributes], ['关系', s.counts.relationships], ['指标', s.counts.metrics], ['实例', s.counts.instances], ['对齐', s.counts.alignments]]
  return (<div>
    <Title level={4}>总览 · 本体与数据类型汇总</Title>
    <Row gutter={[16, 16]}>{cards.map(([label, val]) => (<Col xs={12} md={6} key={label as string}><Card><Statistic title={label as string} value={val as number} /></Card></Col>))}</Row>
    <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
      <Col xs={24} md={12}><Card title='按领域' size='small'>
        <Table size='small' pagination={false} rowKey='domain' dataSource={s.by_domain} columns={[{ title: '领域', dataIndex: 'display_name', render: (v, r: any) => `${v}（${r.domain}）` }, { title: '概念数', dataIndex: 'concepts', align: 'right' as const }]} />
      </Card></Col>
      <Col xs={24} md={12}><Card title='来源类型 / 认证覆盖率' size='small'>
        {Object.entries(s.sources_by_kind).map(([k, v]) => (<div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0' }}><span>{k}</span><Tag>{v as number}</Tag></div>))}
        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8, borderTop: '1px solid #334155', paddingTop: 8 }}><span>概念认证覆盖率</span><Tag color='green'>{Math.round(s.cert_coverage * 100)}%</Tag></div>
      </Card></Col>
    </Row>
  </div>)
}
