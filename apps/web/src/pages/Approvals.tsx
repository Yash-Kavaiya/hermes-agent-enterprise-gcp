import React from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { approvalsApi } from '../api/endpoints'

export default function Approvals() {
  const qc = useQueryClient()
  const { data: pending, isLoading } = useQuery({ queryKey: ['approvals-pending'], queryFn: approvalsApi.pending })
  const decide = useMutation({
    mutationFn: ({ id, d }: { id: string; d: 'approved' | 'rejected' }) => approvalsApi.decide(id, d),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['approvals-pending'] }),
  })

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Pending Approvals</h1>
      {isLoading && <p>Loading…</p>}
      {pending?.length === 0 && <p className="text-gray-500">No pending approvals.</p>}
      <div className="space-y-4">
        {pending?.map(a => (
          <div key={a.id} className="border rounded p-4">
            <div className="flex justify-between items-start">
              <div>
                <p className="font-medium text-sm">Session: {a.session_id.slice(0, 8)}…</p>
                <p className="text-xs text-gray-500 mt-1">Required role: <strong>{a.required_role}</strong></p>
                <p className="text-xs text-gray-400">Requested: {new Date(a.created_at).toLocaleString()}</p>
                {a.expires_at && <p className="text-xs text-orange-500">Expires: {new Date(a.expires_at).toLocaleString()}</p>}
              </div>
              <div className="flex gap-2 ml-4">
                <button onClick={() => decide.mutate({ id: a.id, d: 'approved' })}
                  className="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700 disabled:opacity-50"
                  disabled={decide.isPending}>
                  Approve
                </button>
                <button onClick={() => decide.mutate({ id: a.id, d: 'rejected' })}
                  className="bg-red-600 text-white px-3 py-1 rounded text-sm hover:bg-red-700 disabled:opacity-50"
                  disabled={decide.isPending}>
                  Reject
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
