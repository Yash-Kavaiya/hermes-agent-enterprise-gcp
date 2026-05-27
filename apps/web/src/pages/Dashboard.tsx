import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { sessionsApi, approvalsApi, sharesApi } from '../api/endpoints'

export default function Dashboard() {
  const sessions = useQuery({ queryKey: ['sessions'], queryFn: sessionsApi.list })
  const approvals = useQuery({ queryKey: ['approvals-pending'], queryFn: approvalsApi.pending })
  const shared = useQuery({ queryKey: ['shared-with-me'], queryFn: sharesApi.sharedWithMe })

  const stats = [
    { label: 'My Sessions', value: sessions.data?.length ?? '…' },
    { label: 'Pending Approvals', value: approvals.data?.length ?? '…' },
    { label: 'Shared with me', value: shared.data?.length ?? '…' },
    { label: 'Running', value: sessions.data?.filter(s => s.status === 'running').length ?? '…' },
  ]

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        {stats.map(s => (
          <div key={s.label} className="bg-white shadow rounded-lg p-4 text-center">
            <div className="text-3xl font-bold text-blue-600">{s.value}</div>
            <div className="text-sm text-gray-500 mt-1">{s.label}</div>
          </div>
        ))}
      </div>
      <h2 className="text-lg font-semibold mb-3">Recent Sessions</h2>
      {sessions.isLoading && <p>Loading…</p>}
      {sessions.data?.slice(0, 5).map(s => (
        <div key={s.id} className="border rounded p-3 mb-2 flex justify-between items-center">
          <span className="font-medium">{s.title}</span>
          <span className={`text-xs px-2 py-1 rounded ${
            s.status === 'completed' ? 'bg-green-100 text-green-700' :
            s.status === 'running' ? 'bg-blue-100 text-blue-700' :
            s.status === 'pending_approval' ? 'bg-yellow-100 text-yellow-700' :
            s.status === 'failed' ? 'bg-red-100 text-red-700' :
            'bg-gray-100 text-gray-700'
          }`}>{s.status}</span>
        </div>
      ))}
    </div>
  )
}
