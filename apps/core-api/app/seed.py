"""Idempotent demo seed so dashboard/search/graph have data on first boot."""
from sqlalchemy import select
from ontology_metamodel import (Domain, Concept, Attribute, Relationship, Metric,
                                Alignment, Source, Mapping)
from .db import SessionLocal, init_db


def seed() -> dict:
    init_db()
    db = SessionLocal()
    stats = {'domains': 0, 'concepts': 0}

    def domain(name, display, desc):
        d = db.scalar(select(Domain).where(Domain.name == name))
        if not d:
            d = Domain(name=name, display_name=display, description=desc)
            db.add(d); db.flush(); stats['domains'] += 1
        return d

    def concept(dom, name, display, desc, syn):
        c = db.scalar(select(Concept).where(Concept.domain_id == dom.id, Concept.name == name))
        if not c:
            c = Concept(domain_id=dom.id, name=name, display_name=display, description=desc,
                        synonyms=syn, cert_state='reviewed')
            db.add(c); db.flush(); stats['concepts'] += 1
        return c

    def attr(c, name, dtype, desc):
        if not db.scalar(select(Attribute).where(Attribute.concept_id == c.id, Attribute.name == name)):
            db.add(Attribute(concept_id=c.id, name=name, dtype=dtype, description=desc))

    def rel(a, b, kind, desc, validated=False):
        if not db.scalar(select(Relationship).where(Relationship.from_concept == a.id,
                                                   Relationship.to_concept == b.id, Relationship.kind == kind)):
            db.add(Relationship(from_concept=a.id, to_concept=b.id, kind=kind, description=desc, validated=validated))

    fin = domain('finance', '财务', '财务、合同与收入领域')
    crm = domain('crm', '客户', '客户与销售领域')

    customer = concept(crm, 'Customer', '客户', '与企业发生业务往来的主体', ['客户', '甲方'])
    client = concept(fin, 'Client', '往来单位', '财务口径下的往来客户单位', ['往来单位', '客户'])
    contract = concept(fin, 'Contract', '合同', '与客户签署的商务合同', ['协议', '契约'])
    invoice = concept(fin, 'Invoice', '发票', '合同对应的开票记录', ['发票'])
    revenue = concept(fin, 'Revenue', '收入', '按会计口径确认的营业收入', ['营收', '收入'])

    attr(customer, 'name', 'string', '客户名称')
    attr(customer, 'industry', 'string', '所属行业')
    attr(contract, 'contract_no', 'string', '合同编号')
    attr(contract, 'amount', 'decimal', '合同金额（元）')
    attr(contract, 'sign_date', 'date', '签署日期')
    attr(invoice, 'invoice_no', 'string', '发票号码')
    attr(revenue, 'amount', 'decimal', '确认收入金额（元）')

    rel(contract, customer, 'signed_by', '合同由客户签署', True)
    rel(invoice, contract, 'belongs_to', '发票归属合同', True)
    rel(revenue, invoice, 'recognized_from', '收入按发票确认', False)

    if not db.scalar(select(Alignment).where(Alignment.left_concept == customer.id, Alignment.right_concept == client.id)):
        db.add(Alignment(left_concept=customer.id, right_concept=client.id, kind='equivalent',
                         confidence=0.9, basis='同义：客户/往来单位', cert_state='reviewed'))

    if not db.scalar(select(Metric).where(Metric.concept_id == revenue.id, Metric.name == 'active_contract_amount')):
        db.add(Metric(concept_id=revenue.id, name='active_contract_amount', description='生效中合同总金额',
                      sql_text="SELECT SUM(amount) FROM contracts WHERE status = 'active'"))

    src = db.scalar(select(Source).where(Source.name == 'demo-erp'))
    if not src:
        src = Source(kind='database', domain_id=fin.id, name='demo-erp', config={'url': 'postgresql+psycopg://ontology:ontology-dev-pw@postgres:5432/demo_erp', 'schema': 'public', 'note': '演示来源'})
        db.add(src); db.flush()
    if not db.scalar(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.subject_id == contract.id, Mapping.source_id == src.id)):
        db.add(Mapping(subject_type='concept', subject_id=contract.id, source_id=src.id, locator={'table': 'contracts'}))

    db.commit()
    db.close()
    return stats


if __name__ == '__main__':
    print(seed())
