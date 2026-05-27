import api from '../api/client'

export interface Session {
  id: string
  title: string
  prompt: string
  capabilities: string[]
  risk_level: 'low' | 'medium' | 'high' | 'critical'
  status: string
  classification: string
  output?: string
  error?: string
  created_at: string
  completed_at?: string
}

export interface SessionCreate {
  title: string
  prompt: string
  capabilities?: string[]
  risk_level?: string
  classification?: string
  metadata?: Record<string, unknown>
}

export const sessionsApi = {
  list: (): Promise<Session[]> => api.get('/sessions').then(r => r.data),
  get: (id: string): Promise<Session> => api.get(`/sessions/${id}`).then(r => r.data),
  create: (body: SessionCreate): Promise<Session> => api.post('/sessions', body).then(r => r.data),
}

export interface Approval {
  id: string
  session_id: string
  status: string
  required_role: string
  notes?: string
  decided_at?: string
  expires_at?: string
  created_at: string
}

export const approvalsApi = {
  pending: (): Promise<Approval[]> => api.get('/approvals/pending').then(r => r.data),
  decide: (id: string, decision: 'approved' | 'rejected', notes?: string) =>
    api.post(`/approvals/${id}/decide`, { decision, notes }).then(r => r.data),
}

export interface Share {
  id: string
  session_id: string
  status: string
  target_employee_id?: string
  target_role?: string
  target_department?: string
  created_at: string
}

export const sharesApi = {
  sharedWithMe: (): Promise<{ id: string; title: string; status: string }[]> =>
    api.get('/shares/shared-with-me').then(r => r.data),
  create: (body: Partial<Share> & { session_id: string }) =>
    api.post('/shares', body).then(r => r.data),
  revoke: (id: string) => api.delete(`/shares/${id}`),
}

export interface Employee {
  id: string
  email: string
  display_name: string
  role: string
  department?: string
  is_active: boolean
}

export const adminApi = {
  listEmployees: (): Promise<Employee[]> => api.get('/admin/employees').then(r => r.data),
  createEmployee: (body: Omit<Employee, 'id' | 'is_active'>) =>
    api.post('/admin/employees', body).then(r => r.data),
  updateEmployee: (id: string, body: Partial<Employee>) =>
    api.patch(`/admin/employees/${id}`, body).then(r => r.data),
}
