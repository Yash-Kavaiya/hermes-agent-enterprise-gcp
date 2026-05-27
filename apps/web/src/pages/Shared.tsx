import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { sharesApi } from '../api/endpoints'

export default function Shared() {
  const { data, isLoading } = useQuery({ queryKey: ['shared-with-me'], queryFn: sharesApi.sharedWithMe })
  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Shared with Me</h1>
      {isLoading && <p>Loading…</p>}
      {data?.length === 0 && <p className="text-gray-500">No sessions shared with you.</p>}
      <div className="space-y-3">
        {data?.map(s => (
          <div key={s.id} className="border rounded p-4 flex justify-between items-center">
            <span className="font-medium">{s.title}</span>
            <span className={`text-xs px-2 py-1 rounded ${s.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>{s.status}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
