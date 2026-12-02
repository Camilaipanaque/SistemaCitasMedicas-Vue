export interface Patient {
  id: number
  dni: string
  nombre: string
  apellido: string
  fecha_de_nacimiento: string
  celular: string
}

export interface Appointment {
  id: number
  id_paciente: number
  fecha: string
  hora: string
  pre_diagnostico: string
  estado: 'en espera' | 'atendido'
}

export type PatientPayload = Omit<Patient, 'id'>
export type AppointmentPayload = Omit<Appointment, 'id'>

const baseUrl = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000').replace(/\/$/, '')

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...init,
      headers: { ...(init?.body ? { 'Content-Type': 'application/json' } : {}), ...init?.headers },
    })
  } catch {
    throw new Error('No se pudo conectar con el servidor. Verifica que Flask esté iniciado.')
  }
  const body = await response.json().catch(() => ({})) as { error?: string }
  if (!response.ok) throw new Error(body.error || `Error del servidor (${response.status})`)
  return body as T
}

export const api = {
  patients: () => request<Patient[]>('/pacientes'),
  createPatient: (data: PatientPayload) => request<{ id: number }>('/pacientes', { method: 'POST', body: JSON.stringify(data) }),
  updatePatient: (id: number, data: PatientPayload) => request<{ mensaje: string }>(`/pacientes/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deletePatient: (id: number) => request<{ mensaje: string }>(`/pacientes/${id}`, { method: 'DELETE' }),
  appointments: () => request<Appointment[]>('/citas'),
  createAppointment: (data: AppointmentPayload) => request<{ id: number }>('/citas', { method: 'POST', body: JSON.stringify(data) }),
  updateAppointment: (id: number, data: AppointmentPayload) => request<{ mensaje: string }>(`/citas/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteAppointment: (id: number) => request<{ mensaje: string }>(`/citas/${id}`, { method: 'DELETE' }),
}
