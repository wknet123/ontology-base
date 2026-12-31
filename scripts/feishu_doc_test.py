from app.config import settings
from app.services.feishu_client import FeishuClient
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
token = 'Q5TudB13CozGhnxTlAXcLeejnib'
try:
    txt = c.docx_raw(token)
    print('DOCX_OK len=', len(txt))
    print('SNIPPET:', txt[:300])
except Exception as e:
    print('DOCX_ERR:', str(e)[:300])
