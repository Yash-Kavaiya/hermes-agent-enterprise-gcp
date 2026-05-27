import React from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Dashboard from './pages/Dashboard'
import Sessions from './pages/Sessions'
import Approvals from './pages/Approvals'
import Shared from './pages/Shared'
import Admin from './pages/Admin'

const qc = new QueryClient()

function Nav() {
  const cls = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-2 rounded text-sm font-medium ${isActive ? 'bg-blue-700 text-white' : 'text-gray-300 hover:bg-gray-700 hover:text-white'}`
  return (
    <nav className="bg-gray-900 px-4 py-3 flex gap-3 items-center">
      <span className="text-white font-bold mr-6">Hermes Enterprise</span>
      <NavLink to="/" className={cls} end>Dashboard</NavLink>
      <NavLink to="/sessions" className={cls}>Sessions</NavLink>
      <NavLink to="/approvals" className={cls}>Approvals</NavLink>
      <NavLink to="/shared" className={cls}>Shared with me</NavLink>
      <NavLink to="/admin" className={cls}>Admin</NavLink>
    </nav>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Nav />
        <main className="p-6 max-w-6xl mx-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/sessions" element={<Sessions />} />
            <Route path="/approvals" element={<Approvals />} />
            <Route path="/shared" element={<Shared />} />
            <Route path="/admin" element={<Admin />} />
          </Routes>
        </main>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
