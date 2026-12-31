from app.config import settings
from app.services.feishu_client import FeishuClient
print('app_id_set:', bool(settings.feishu_app_id), '| secret_set:', bool(settings.feishu_app_secret))
if not settings.feishu_app_id or not settings.feishu_app_secret:
    print('NO_CREDS'); raise SystemExit(0)
c = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
try:
    t = c.token()
    print('TOKEN_OK len=', len(t))
except Exception as e:
    print('TOKEN_ERR:', str(e)[:200])
