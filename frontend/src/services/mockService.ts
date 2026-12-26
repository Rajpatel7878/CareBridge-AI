import { api } from './apiClient'

export const mockApi = {
  getCurrentUser: () => api.get<{ role: string; accountStatus: string }>('/auth/me'),
  getPatientReports: () => api.get<unknown[]>('/reports'),
  uploadReport: (file: File) => api.post<{ id: string }>('/reports/upload', { name: file.name }),
  getProcessingStatus: (reportId: string) => api.get<string>(`/reports/${reportId}/processing`),
  getAssignedPatients: () => api.get<unknown[]>('/doctor/patients'),
  getUsers: () => api.get<unknown[]>('/admin/users'),
}
