import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { adminApi, Employee } from '../api/endpoints'

const ROLES = ['employee', 'senior', 'manager', 'admin', 'platform_admin']

export default function Admin() {
  const qc = useQueryClient()
  const { data: employees, isLoading } = useQuery({ queryKey: ['employees'], queryFn: adminApi.listEmployees })
  const [form, setForm] = useState({ email: '', display_name: '', role: 'employee', department: '' })
  const create = useMutation({
    mutationFn: adminApi.createEmployee,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees'] }),
  })
  const updateRole = useMutation({
    mutationFn: ({ id, role }: { id: string; role: string }) => adminApi.updateEmployee(id, { role } as Partial<Employee>),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['employees'] }),
  })

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Employee Management</h1>
      <div className="bg-gray-50 border rounded p-4 mb-6">
        <h2 className="font-semibold mb-3">Add Employee</h2>
        <div className="grid grid-cols-2 gap-3">
          <input className="border rounded px-3 py-2" placeholder="Email" value={form.email}
            onChange={e => setForm(f => ({ ...f, email: e.target.value }))} />
          <input className="border rounded px-3 py-2" placeholder="Display Name" value={form.display_name}
            onChange={e => setForm(f => ({ ...f, display_name: e.target.value }))} />
          <select className="border rounded px-3 py-2" value={form.role}
            onChange={e => setForm(f => ({ ...f, role: e.target.value }))}>
            {ROLES.map(r => <option key={r}>{r}</option>)}
          </select>
          <input className="border rounded px-3 py-2" placeholder="Department (optional)" value={form.department}
            onChange={e => setForm(f => ({ ...f, department: e.target.value }))} />
        </div>
        <button onClick={() => create.mutate(form as any)}
          disabled={create.isPending || !form.email}
          className="mt-3 bg-blue-600 text-white px-4 py-2 rounded disabled:opacity-50">
          {create.isPending ? 'Adding…' : 'Add Employee'}
        </button>
      </div>

      {isLoading && <p>Loading…</p>}
      <table className="w-full border rounded overflow-hidden text-sm">
        <thead className="bg-gray-100">
          <tr>
            {['Name', 'Email', 'Role', 'Department', 'Active', 'Actions'].map(h => (
              <th key={h} className="text-left px-3 py-2">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {employees?.map(emp => (
            <tr key={emp.id} className="border-t hover:bg-gray-50">
              <td className="px-3 py-2">{emp.display_name}</td>
              <td className="px-3 py-2 text-gray-500">{emp.email}</td>
              <td className="px-3 py-2">
                <select value={emp.role}
                  onChange={e => updateRole.mutate({ id: emp.id, role: e.target.value })}
                  className="border rounded px-2 py-1 text-xs">
                  {ROLES.map(r => <option key={r}>{r}</option>)}
                </select>
              </td>
              <td className="px-3 py-2 text-gray-500">{emp.department || '—'}</td>
              <td className="px-3 py-2">{emp.is_active ? '✅' : '❌'}</td>
              <td className="px-3 py-2">
                <button onClick={() => adminApi.updateEmployee(emp.id, { is_active: !emp.is_active })}
                  className="text-xs text-blue-600 hover:underline">
                  {emp.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
