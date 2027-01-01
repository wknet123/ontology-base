"""Feishu Open Platform drive client: tenant token, folder listing, docx raw content, file download."""
import time
import httpx

BASE = 'https://open.feishu.cn/open-apis'


class FeishuError(Exception):
    pass


class FeishuClient:
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self._token = None
        self._exp = 0.0

    def token(self) -> str:
        if self._token and time.time() < self._exp - 60:
            return self._token
        r = httpx.post(BASE + '/auth/v3/tenant_access_token/internal',
                       json={'app_id': self.app_id, 'app_secret': self.app_secret}, timeout=30)
        d = r.json()
        if d.get('code') != 0:
            raise FeishuError(f"token failed: {d.get('code')} {d.get('msg')}")
        self._token = d['tenant_access_token']
        self._exp = time.time() + int(d.get('expire', 7200))
        return self._token

    def _get(self, path: str, params: dict | None = None) -> dict:
        for attempt in range(4):
            r = httpx.get(BASE + path, params=params, headers={'Authorization': f'Bearer {self.token()}'}, timeout=30)
            d = r.json()
            code = d.get('code')
            if code == 0:
                return d.get('data', {})
            if code in (99991400, 99991401) or r.status_code == 429:
                time.sleep(1.5 * (attempt + 1)); continue
            raise FeishuError(f'{path}: {code} {d.get("msg")}')
        raise FeishuError(f'{path}: rate limited after retries')

    def list_folder(self, folder_token: str) -> list[dict]:
        items: list[dict] = []
        page_token = None
        while True:
            params = {'folder_token': folder_token, 'page_size': 50}
            if page_token:
                params['page_token'] = page_token
            d = self._get('/drive/v1/files', params)
            items += d.get('files', [])
            if not d.get('has_more'):
                break
            page_token = d.get('page_token')
            if not page_token:
                break
        return items

    def root_folder(self) -> str:
        d = self._get('/drive/explorer/v2/root_folder/meta')
        return d.get('token', '')

    def docx_raw(self, document_id: str) -> str:
        d = self._get(f'/docx/v1/documents/{document_id}/raw_content')
        return d.get('content', '')

    def download_file(self, file_token: str) -> bytes:
        r = httpx.get(BASE + f'/drive/v1/files/{file_token}/download',
                      headers={'Authorization': f'Bearer {self.token()}'}, timeout=60, follow_redirects=True)
        if r.status_code != 200:
            raise FeishuError(f'download {file_token}: HTTP {r.status_code}')
        return r.content
