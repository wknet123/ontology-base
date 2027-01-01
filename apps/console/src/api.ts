const TOKEN_KEY = 'ob_token'
export function getToken(): string { return localStorage.getItem(TOKEN_KEY) || 'ontology-dev-token' }
export function setToken(t: string) { localStorage.setItem(TOKEN_KEY, t) }
async function req(path: string, init?: RequestInit) {
  const res = await fetch(path, { ...init, headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${getToken()}`, ...(init?.headers || {}) } })
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
  return res.json()
}
export const api = {
  health: () => fetch('/health').then(r => r.json()),
  stats: () => req('/api/v1/stats/summary'),
  domains: () => req('/api/v1/domains'),
  createDomain: (b: any) => req('/api/v1/domains', { method: 'POST', body: JSON.stringify(b) }),
  concepts: (domainId?: string) => req('/api/v1/concepts' + (domainId ? `?domain_id=${domainId}` : '')),
  concept: (id: string) => req(`/api/v1/concepts/${id}`),
  createConcept: (b: any) => req('/api/v1/concepts', { method: 'POST', body: JSON.stringify(b) }),
  sources: () => req('/api/v1/sources'),
  sourceKinds: () => req('/api/v1/sources/kinds'),
  createSource: (b: any) => req('/api/v1/sources', { method: 'POST', body: JSON.stringify(b) }),
  updateSource: (id: string, b: any) => req(`/api/v1/sources/${id}`, { method: 'PATCH', body: JSON.stringify(b) }),
  deleteSource: (id: string) => req(`/api/v1/sources/${id}`, { method: 'DELETE' }),
  testSource: (id: string) => req(`/api/v1/sources/${id}/test`, { method: 'POST' }),
  runSource: (id: string) => req(`/api/v1/sources/${id}/run`, { method: 'POST' }),
  upload: async (file: File, domainId: string, lo?: string, sourceName = 'upload') => {
    const fd = new FormData(); fd.append('file', file); fd.append('domain_id', domainId); fd.append('source_name', sourceName); if (lo) fd.append('light_ontology', lo)
    const res = await fetch('/api/v1/upload', { method: 'POST', headers: { Authorization: `Bearer ${getToken()}` }, body: fd })
    if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
    return res.json()
  },
  search: (b: any) => req('/api/v1/search', { method: 'POST', body: JSON.stringify(b) }),
  graph: (domainId?: string, align = true) => req('/api/v1/graph?include_alignments=' + align + (domainId ? '&domain_id=' + domainId : '')),
  reviewQueue: () => req('/api/v1/review-queue'),
  alignments: () => req('/api/v1/alignments'),
  certify: (b: any) => req('/api/v1/certify', { method: 'POST', body: JSON.stringify(b) }),
  certifyAlignment: (id: string, state: string) => req(`/api/v1/alignments/${id}/certify`, { method: 'POST', body: JSON.stringify({ state }) }),
  revoke: (b: any) => req('/api/v1/revoke', { method: 'POST', body: JSON.stringify(b) }),
  revokeAlignment: (id: string) => req(`/api/v1/alignments/${id}/revoke`, { method: 'POST', body: JSON.stringify({}) }),
}
