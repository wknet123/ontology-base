import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider, App as AntApp, theme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import App from './App'
import './index.css'
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <ConfigProvider locale={zhCN} theme={{ algorithm: theme.darkAlgorithm, token: { colorPrimary: '#6366f1', colorBgBase: '#0b1220', colorBgContainer: '#111a2e', colorBgElevated: '#1e293b', borderRadius: 8 } }}>
        <AntApp><App /></AntApp>
      </ConfigProvider>
    </BrowserRouter>
  </React.StrictMode>
)
