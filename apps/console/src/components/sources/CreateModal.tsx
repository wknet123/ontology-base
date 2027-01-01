import { useState } from 'react'
import { Modal, Segmented } from 'antd'
import DatabasePanel from './DatabasePanel'
import FeishuPanel from './FeishuPanel'
import UploadPanel from './UploadPanel'
export default function CreateModal({ domains, reload, onClose, initialKind }: any) {
  const [kind, setKind] = useState(initialKind && initialKind !== 'all' && initialKind !== 'api' ? initialKind : 'database')
  const props = { domains, reload, onDone: onClose }
  return (<Modal open title='新建来源' footer={null} onCancel={onClose} width={680} destroyOnClose>
    <Segmented style={{ marginBottom: 16 }} value={kind} onChange={v => setKind(v)} options={[{ value: 'database', label: '业务数据库' }, { value: 'feishu_drive', label: '飞书网盘' }, { value: 'upload', label: '文档上传' }]} />
    {kind === 'database' && <DatabasePanel {...props} />}
    {kind === 'feishu_drive' && <FeishuPanel {...props} />}
    {kind === 'upload' && <UploadPanel {...props} />}
  </Modal>)
}
