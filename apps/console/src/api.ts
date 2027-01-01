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
  deleteSource: (id: string, force = false) => req(`/api/v1/sources/${id}?force=${force}`, { method: 'DELETE' }),
  disconnectSource: (id: string) => req(`/api/v1/sources/${id}/disconnect`, { method: 'POST' }),
  sourceReferences: (id: string) => req(`/api/v1/sources/${id}/references`),
  deleteConcept: (id: string, force = false) => req(`/api/v1/concepts/${id}?force=${force}`, { method: 'DELETE' }),
  conceptReferences: (id: string) => req(`/api/v1/concepts/${id}/references`),
  documentReferences: (id: string) => req(`/api/v1/documents/${id}/references`),
  documents: (sourceId?: string) => req('/api/v1/documents' + (sourceId ? `?source_id=${sourceId}` : '')),
  documentDetail: (id: string) => req(`/api/v1/documents/${id}`),
  documentInstances: (id: string) => req(`/api/v1/documents/${id}/instances`),
  downloadDocument: async (id: string, title: string) => {
    const res = await fetch(`/api/v1/documents/${id}/raw`, { headers: { Authorization: `Bearer ${getToken()}` } })
    if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
    const blob = await res.blob(); const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = title; a.click(); URL.revokeObjectURL(url)
  },
  replaceDocument: async (id: string, file: File) => {
    const fd = new FormData(); fd.append('file', file)
    const res = await fetch(`/api/v1/documents/${id}/replace`, { method: 'POST', headers: { Authorization: `Bearer ${getToken()}` }, body: fd })
    if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
    return res.json()
  },
  testSource: (id: string) => req(`/api/v1/sources/${id}/test`, { method: 'POST' }),
  runSource: (id: string) => req(`/api/v1/sources/${id}/run`, { method: 'POST' }),
  upload: async (file: File, domainId: string, lo?: string, sourceName = 'upload') => {
    const fd = new FormData(); fd.append('file', file); fd.append('domain_id', domainId); fd.append('source_name', sourceName); if (lo) fd.append('light_ontology', lo)
    const res = await fetch('/api/v1/upload', { method: 'POST', headers: { Authorization: `Bearer ${getToken()}` }, body: fd })
    if (!res.ok) throw new Error(`${res.status} ${await res.text()}`)
    return res.json()
  },
  dbSchemas: (id: string) => req(`/api/v1/database/schemas?source_id=${id}`),
  dbTables: (id: string, schema: string) => req(`/api/v1/database/tables?source_id=${id}&schema=${schema}`),
  dbColumns: (id: string, schema: string, table: string) => req(`/api/v1/database/columns?source_id=${id}&schema=${schema}&table=${table}`),
  dbRows: (id: string, schema: string, table: string, limit = 20) => req(`/api/v1/database/rows?source_id=${id}&schema=${schema}&table=${table}&limit=${limit}`),
  dbIngestSelect: (b: any) => req('/api/v1/database/ingest-select', { method: 'POST', body: JSON.stringify(b) }),
  feishuRoot: (id: string) => req(`/api/v1/feishu/root?source_id=${id}`),
  feishuTree: (id: string, folder: string) => req(`/api/v1/feishu/tree?source_id=${id}&folder_token=${folder}`),
  feishuPreview: (id: string, token: string, type: string) => req(`/api/v1/feishu/preview?source_id=${id}&token=${token}&type=${type}`),
  deleteDocument: (id: string, force = false) => req(`/api/v1/documents/${id}?force=${force}`, { method: 'DELETE' }),
  search: (b: any) => req('/api/v1/search', { method: 'POST', body: JSON.stringify(b) }),
  query: (question: string, sourceId: string) => req('/api/v1/query', { method: 'POST', body: JSON.stringify({ question, source_id: sourceId }) }),
  semanticRules: (domainId?: string) => req('/api/v1/semantic-rules' + (domainId ? `?domain_id=${domainId}` : '')),
  createRule: (b: any) => req('/api/v1/semantic-rules', { method: 'POST', body: JSON.stringify(b) }),
  updateRule: (id: string, b: any) => req(`/api/v1/semantic-rules/${id}`, { method: 'PUT', body: JSON.stringify(b) }),
  deleteRule: (id: string) => req(`/api/v1/semantic-rules/${id}`, { method: 'DELETE' }),
  graph: (domainId?: string, align = true) => req('/api/v1/graph?include_alignments=' + align + (domainId ? '&domain_id=' + domainId : '')),
  reviewQueue: () => req('/api/v1/review-queue'),
  alignments: () => req('/api/v1/alignments'),
  certify: (b: any) => req('/api/v1/certify', { method: 'POST', body: JSON.stringify(b) }),
  certifyAlignment: (id: string, state: string) => req(`/api/v1/alignments/${id}/certify`, { method: 'POST', body: JSON.stringify({ state }) }),
  revoke: (b: any) => req('/api/v1/revoke', { method: 'POST', body: JSON.stringify(b) }),
  revokeAlignment: (id: string) => req(`/api/v1/alignments/${id}/revoke`, { method: 'POST', body: JSON.stringify({}) }),
}
