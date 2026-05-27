import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { sessionsApi, SessionCreate } from '../api/endpoints'

const RISK_OPTIONS = ['low', 'medium', 'high', 'critical']
const CLASS_OPTIONS = ['public', 'internal', 'confidential', 'restricted']

export default function Sessions() {
  const qc = useQueryClient()
  const sessions = useQuery({ queryKey: ['sessions'], queryFn: sessionsApi.list })
  const [form, setForm] = useState<SessionCreate>({ title: '', prompt: '', risk_level: 'low', classification: 'internal' })
  const [showForm, setShowForm] = useState(false)

  const create = useMutation({
    mutationFn: sessionsApi.create,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['sessions'] }); setShowForm(false) },
  })

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">My Sessions</h1>
        <button onClick={() => setShowForm(!showForm)} className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700">
          + New Session
        </button>
      </div>

      {showForm && (
        <div className="bg-gray-50 border rounded p-4 mb-6">
          <h2 className="font-semibold mb-3">Create Agent Session</h2>
          <input className="block w-full border rounded px-3 py-2 mb-2" placeholder="Title"
            value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))} />
          <textarea className="block w-full border rounded px-3 py-2 mb-2 h-24" placeholder="Prompt / task description"
            value={form.prompt} onChange={e => setForm(f => ({ ...f, prompt: e.target.value }))} />
          <div className="flex gap-4 mb-3">
            <label className="flex-1">
              <span className="text-sm text-gray-600">Risk Level</span>
              <select className="block w-full border rounded px-3 py-2 mt-1"
                value={form.risk_level} onChange={e => setForm(f => ({ ...f, risk_level: e.target.value }))}>
                {RISK_OPTIONS.map(r => <option key={r}>{r}</option>)}
              </select>
            </label>
            <label className="flex-1">
              <span className="text-sm text-gray-600">Classification</span>
              <select className="block w-full border rounded px-3 py-2 mt-1"
                value={form.classification} onChange={e => setForm(f => ({ ...f, classification: e.target.value }))}>
                {CLASS_OPTIONS.map(c => <option key={c}>{c}</option>)}
              </select>
            </label>
          </div>
          <button onClick={() => create.mutate(form)}
            disabled={create.isPending || !form.title || !form.prompt}
            className="bg-blue-600 text-white px-4 py-2 rounded disabled:opacity-50">
            {create.isPending ? 'Submitting…' : 'Submit Session'}
          </button>
        </div>
      )}

      {sessions.isLoading && <p>Loading…</p>}
      <div className="space-y-3">
        {sessions.data?.map(s => (
          <div key={s.id} className="border rounded p-4">
            <div className="flex justify-between">
              <span className="font-medium">{s.title}</span>
              <span className="text-xs text-gray-500">{new Date(s.created_at).toLocaleString()}</span>
            </div>
            <div className="flex gap-2 mt-2">
              <span className="text-xs bg-gray-100 px-2 py-1 rounded">{s.risk_level}</span>
              <span className="text-xs bg-gray-100 px-2 py-1 rounded">{s.classification}</span>
              <span className={`text-xs px-2 py-1 rounded ${s.status === 'completed' ? 'bg-green-100 text-green-700' : s.status === 'failed' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'}`}>{s.status}</span>
            </div>
            {s.output && <pre className="mt-3 text-xs bg-gray-900 text-green-400 p-3 rounded overflow-auto max-h-48">{s.output}</pre>}
            {s.error && <p className="text-red-600 text-sm mt-2">{s.error}</p>}
          </div>
        ))}
      </div>
    </div>
  )
}
