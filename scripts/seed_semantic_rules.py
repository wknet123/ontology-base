import json, urllib.request
H = {'Authorization': 'Bearer ontology-dev-token', 'Content-Type': 'application/json'}
CORE = 'http://127.0.0.1:3101'
def req(path, data=None, method=None):
    r = urllib.request.Request(CORE + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method)
    return json.load(urllib.request.urlopen(r, timeout=60))
DEFAULTS = [
    ('metric', '销售额口径', '销售额/revenue 默认用订单明细 orderlines 的 quantity*unitprice 与订单 orders.orderdate；仅当明确问发票时才用 invoicelines/invoices。'),
    ('date_anchor', '相对日期锚定', '相对时间（上周/上月/最近等）若为历史数据，参照该日期列的最大值 (SELECT MAX(col) FROM table) 而非 CURRENT_DATE。'),
    ('column_semantics', '发货标记列', 'shipped/发货 用 pickingcompletedwhen（拣货完成时间）等发货标记列，而非 orderdate；不要为发货额外 join deliverymethods。'),
    ('column_semantics', '地理名称列', '州/省名用 stateprovinces.stateprovincename，城市名用 cities 或 customers 地址列，不要用地理坐标 deliverylocation；州名经 customers→cities→stateprovinces 连接。'),
    ('term_direction', '补货水平方向', '补货/reorder/restock 水平：库存满足补货水平＝需补货＝quantityonhand <= reorderlevel（库存低于补货阈值），用 warehouse.stockitemholdings，join stockitems 取名称。'),
]
existing = {r['name'] for r in req('/api/v1/semantic-rules')}
for cat, name, text in DEFAULTS:
    if name in existing:
        print('skip', name); continue
    r = req('/api/v1/semantic-rules', {'domain_id': None, 'name': name, 'category': cat, 'rule_text': text, 'enabled': True})
    print('created', name, r.get('id'))
print('total rules:', len(req('/api/v1/semantic-rules')))
