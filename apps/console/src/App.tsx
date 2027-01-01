import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Sources from './pages/Sources'
import Ontology from './pages/Ontology'
import Search from './pages/Search'
import Query from './pages/Query'
import SemanticRules from './pages/SemanticRules'
import Graph from './pages/Graph'
import Governance from './pages/Governance'
import Settings from './pages/Settings'
export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path='/' element={<Dashboard />} />
        <Route path='/sources' element={<Sources />} />
        <Route path='/ontology' element={<Ontology />} />
        <Route path='/search' element={<Search />} />
        <Route path='/query' element={<Query />} />
        <Route path='/semantic-rules' element={<SemanticRules />} />
        <Route path='/graph' element={<Graph />} />
        <Route path='/governance' element={<Governance />} />
        <Route path='/settings' element={<Settings />} />
        <Route path='*' element={<Navigate to='/' replace />} />
      </Routes>
    </Layout>
  )
}
