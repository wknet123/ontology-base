"""Synchronous OpenAI-compatible gateway. Thinking-model aware (content vs reasoning_content)."""
import httpx
from .config import settings, GatewaySettings


class ModelGateway:
    def __init__(self, cfg: GatewaySettings | None = None):
        self.cfg = cfg or settings

    def _headers(self, key: str) -> dict:
        h = {'Content-Type': 'application/json'}
        if key:
            h['Authorization'] = f'Bearer {key}'
        return h

    def chat_full(self, messages: list, max_tokens: int = 2048, temperature: float = 0.0,
                  think: bool | None = None, response_format: dict | None = None) -> dict:
        payload = {'model': self.cfg.llm_model, 'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature}
        if think is False:
            payload['chat_template_kwargs'] = {'enable_thinking': False}
        if response_format:
            payload['response_format'] = response_format
        with httpx.Client(timeout=self.cfg.request_timeout) as c:
            r = c.post(self.cfg.llm_base_url + '/chat/completions', json=payload, headers=self._headers(self.cfg.llm_api_key))
            r.raise_for_status()
            data = r.json()
        msg = data['choices'][0]['message']
        return {'content': msg.get('content') or '', 'reasoning': msg.get('reasoning_content') or '', 'usage': data.get('usage', {})}

    def chat(self, messages: list, **kw) -> str:
        return self.chat_full(messages, **kw)['content']

    def embed(self, texts: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=self.cfg.request_timeout) as c:
            r = c.post(self.cfg.embed_base_url + '/embeddings', json={'model': self.cfg.embed_model, 'input': texts}, headers=self._headers(''))
            r.raise_for_status()
            data = r.json()
        return [d['embedding'] for d in data['data']]

    def rerank(self, query: str, documents: list[str], top_n: int | None = None) -> list[dict]:
        payload = {'model': self.cfg.rerank_model, 'query': query, 'documents': documents}
        if top_n:
            payload['top_n'] = top_n
        with httpx.Client(timeout=self.cfg.request_timeout) as c:
            r = c.post(self.cfg.rerank_base_url + '/rerank', json=payload, headers=self._headers(self.cfg.rerank_api_key))
            r.raise_for_status()
            data = r.json()
        return [{'index': x['index'], 'score': x.get('relevance_score')} for x in data['results']]

    def health(self) -> dict:
        out: dict = {}
        try:
            txt = self.chat([{'role': 'user', 'content': '回复 OK'}], max_tokens=512, think=False)
            out['llm'] = {'ok': True, 'model': self.cfg.llm_model, 'sample': txt[:40]}
        except Exception as e:
            out['llm'] = {'ok': False, 'error': str(e)[:200]}
        try:
            v = self.embed(['健康检查'])
            out['embed'] = {'ok': True, 'model': self.cfg.embed_model, 'dim': len(v[0])}
        except Exception as e:
            out['embed'] = {'ok': False, 'error': str(e)[:200]}
        try:
            rr = self.rerank('合同', ['合同金额', '今天天气'])
            out['rerank'] = {'ok': True, 'model': self.cfg.rerank_model, 'top': rr[0]}
        except Exception as e:
            out['rerank'] = {'ok': False, 'error': str(e)[:200]}
        out['ready'] = all(out[k]['ok'] for k in ('llm', 'embed', 'rerank'))
        return out
