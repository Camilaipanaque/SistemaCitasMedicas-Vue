<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import {
  Activity, ArrowDownRight, ArrowUpRight, CalendarDays, Check, CheckCheck,
  ChevronDown, Clock3, LayoutDashboard, Menu, MoreHorizontal, Pencil, Plus,
  Search, Settings, Stethoscope, Trash2, UserRound, Users, X,
} from '@lucide/vue'
import { api, type Appointment, type AppointmentPayload, type Patient, type PatientPayload } from './api'

type Section = 'inicio' | 'pacientes' | 'citas'
const section = ref<Section>('inicio')
const patients = ref<Patient[]>([])
const appointments = ref<Appointment[]>([])
const loading = ref(true)
const toast = ref<{ message: string; type: 'success' | 'error' } | null>(null)
const modal = ref<'patient' | 'appointment' | null>(null)
const adminDialog = ref<'profile' | 'settings' | null>(null)
const adminMenuOpen = ref(false)
const editingPatient = ref<Patient | null>(null)
const editingAppointment = ref<Appointment | null>(null)
const mobileMenu = ref(false)
const currentTime = ref(Date.now())
const patientSearch = ref('')
const appointmentDate = ref('')
const appointmentStatus = ref('')
const patientForm = reactive<PatientPayload>({ dni: '', nombre: '', apellido: '', fecha_de_nacimiento: '', celular: '' })
const appointmentForm = reactive<AppointmentPayload>({ id_paciente: 0, fecha: '', hora: '', pre_diagnostico: '', estado: 'en espera' })

interface AdminSettings {
  clinicName: string
  adminName: string
  adminRole: string
  adminEmail: string
  adminPhone: string
}

const DEFAULT_ADMIN_SETTINGS: AdminSettings = {
  clinicName: 'Nuvia Clínica & Salud',
  adminName: 'Administración',
  adminRole: 'Panel de gestión',
  adminEmail: '',
  adminPhone: '',
}

function readAdminSettings(): AdminSettings {
  try {
    const saved = localStorage.getItem('sistema-citas-admin-settings')
    return saved ? { ...DEFAULT_ADMIN_SETTINGS, ...JSON.parse(saved) as Partial<AdminSettings> } : { ...DEFAULT_ADMIN_SETTINGS }
  } catch {
    return { ...DEFAULT_ADMIN_SETTINGS }
  }
}

const adminSettings = ref<AdminSettings>(readAdminSettings())
const settingsForm = reactive<AdminSettings>({ ...adminSettings.value })

const waitingCount = computed(() => appointments.value.filter(item => item.estado === 'en espera').length)
const attendedCount = computed(() => appointments.value.filter(item => item.estado === 'atendido').length)
const upcomingAppointments = computed(() => appointments.value
  .filter(item => item.estado === 'en espera' && new Date(`${item.fecha}T${item.hora}`).getTime() > currentTime.value)
  .sort((a, b) => new Date(`${a.fecha}T${a.hora}`).getTime() - new Date(`${b.fecha}T${b.hora}`).getTime())
  .slice(0, 5))
const filteredPatients = computed(() => {
  const query = patientSearch.value.trim().toLocaleLowerCase('es')
  if (!query) return patients.value
  return patients.value.filter(item => `${item.dni} ${item.nombre} ${item.apellido}`.toLocaleLowerCase('es').includes(query))
})
const filteredAppointments = computed(() => appointments.value.filter(item =>
  (!appointmentDate.value || item.fecha === appointmentDate.value) &&
  (!appointmentStatus.value || item.estado === appointmentStatus.value),
))
const todayLabel = new Intl.DateTimeFormat('es-PE', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(new Date())
const adminInitials = computed(() => adminSettings.value.adminName.trim().split(/\s+/).slice(0, 2).map(part => part.charAt(0)).join('').toLocaleUpperCase('es') || 'AD')
const patientName = (id: number) => {
  const patient = patients.value.find(item => item.id === id)
  return patient ? `${patient.nombre} ${patient.apellido}` : 'Paciente no disponible'
}
const formatDate = (value: string) => {
  const [year, month, day] = value.split('-').map(Number)
  return new Intl.DateTimeFormat('es-PE', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(year, month - 1, day))
}
let toastTimer: ReturnType<typeof setTimeout> | undefined

function notify(message: string, type: 'success' | 'error' = 'success') {
  toast.value = { message, type }
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = null }, 3800)
}

async function loadData() {
  loading.value = true
  try {
    const [patientData, appointmentData] = await Promise.all([api.patients(), api.appointments()])
    patients.value = patientData
    appointments.value = appointmentData
  } catch (error) {
    notify(error instanceof Error ? error.message : 'No fue posible cargar la información.', 'error')
  } finally {
    loading.value = false
  }
}

function openPatient(patient?: Patient) {
  editingPatient.value = patient ?? null
  Object.assign(patientForm, patient ? {
    dni: patient.dni, nombre: patient.nombre, apellido: patient.apellido,
    fecha_de_nacimiento: patient.fecha_de_nacimiento, celular: patient.celular,
  } : { dni: '', nombre: '', apellido: '', fecha_de_nacimiento: '', celular: '' })
  modal.value = 'patient'
}

function openAppointment(appointment?: Appointment) {
  editingAppointment.value = appointment ?? null
  Object.assign(appointmentForm, appointment ? {
    id_paciente: appointment.id_paciente, fecha: appointment.fecha,
    hora: appointment.hora.slice(0, 5), pre_diagnostico: appointment.pre_diagnostico, estado: appointment.estado,
  } : { id_paciente: patients.value[0]?.id ?? 0, fecha: '', hora: '', pre_diagnostico: '', estado: 'en espera' })
  modal.value = 'appointment'
}

function validPatient(): boolean {
  if (Object.values(patientForm).some(value => !String(value).trim())) {
    notify('Completa todos los campos obligatorios.', 'error'); return false
  }
  if (!/^\d{8}$/.test(patientForm.dni)) { notify('El DNI debe contener exactamente 8 dígitos.', 'error'); return false }
  if (!/^\d{9}$/.test(patientForm.celular)) { notify('El celular debe contener exactamente 9 dígitos.', 'error'); return false }
  if (new Date(`${patientForm.fecha_de_nacimiento}T00:00:00`) > new Date()) { notify('La fecha de nacimiento no puede ser futura.', 'error'); return false }
  return true
}

async function savePatient() {
  if (!validPatient()) return
  try {
    if (editingPatient.value) await api.updatePatient(editingPatient.value.id, { ...patientForm })
    else await api.createPatient({ ...patientForm })
    modal.value = null
    notify(editingPatient.value ? 'Paciente actualizado correctamente.' : 'Paciente registrado correctamente.')
    await loadData()
  } catch (error) { notify(error instanceof Error ? error.message : 'No fue posible guardar el paciente.', 'error') }
}

async function removePatient(patient: Patient) {
  if (!window.confirm(`¿Eliminar a ${patient.nombre} ${patient.apellido}? Esta acción no se puede deshacer.`)) return
  try {
    await api.deletePatient(patient.id); notify('Paciente eliminado correctamente.'); await loadData()
  } catch (error) { notify(error instanceof Error ? error.message : 'No fue posible eliminar el paciente.', 'error') }
}

async function saveAppointment() {
  if (!appointmentForm.id_paciente || !appointmentForm.fecha || !appointmentForm.hora || !appointmentForm.pre_diagnostico.trim()) {
    notify('Completa todos los campos obligatorios de la cita.', 'error'); return
  }
  try {
    const payload: AppointmentPayload = { ...appointmentForm, pre_diagnostico: appointmentForm.pre_diagnostico.trim() }
    if (editingAppointment.value) await api.updateAppointment(editingAppointment.value.id, payload)
    else await api.createAppointment(payload)
    modal.value = null
    notify(editingAppointment.value ? 'Cita actualizada correctamente.' : 'Cita registrada correctamente.')
    await loadData()
  } catch (error) { notify(error instanceof Error ? error.message : 'No fue posible guardar la cita.', 'error') }
}

async function toggleStatus(appointment: Appointment) {
  const next = appointment.estado === 'en espera' ? 'atendido' : 'en espera'
  try {
    await api.updateAppointment(appointment.id, {
      id_paciente: appointment.id_paciente, fecha: appointment.fecha, hora: appointment.hora,
      pre_diagnostico: appointment.pre_diagnostico, estado: next,
    })
    notify(`Cita marcada como ${next}.`); await loadData()
  } catch (error) { notify(error instanceof Error ? error.message : 'No fue posible actualizar el estado.', 'error') }
}

async function removeAppointment(appointment: Appointment) {
  if (!window.confirm(`¿Eliminar la cita de ${patientName(appointment.id_paciente)}?`)) return
  try {
    await api.deleteAppointment(appointment.id); notify('Cita eliminada correctamente.'); await loadData()
  } catch (error) { notify(error instanceof Error ? error.message : 'No fue posible eliminar la cita.', 'error') }
}

function openAdminDialog(dialog: 'profile' | 'settings') {
  Object.assign(settingsForm, adminSettings.value)
  adminMenuOpen.value = false
  adminDialog.value = dialog
}

function saveAdminSettings() {
  if (!settingsForm.clinicName.trim() || !settingsForm.adminName.trim() || !settingsForm.adminRole.trim()) {
    notify('Completa el nombre de la clínica y los datos administrativos obligatorios.', 'error')
    return
  }
  const updated = { ...settingsForm, clinicName: settingsForm.clinicName.trim(), adminName: settingsForm.adminName.trim(), adminRole: settingsForm.adminRole.trim(), adminEmail: settingsForm.adminEmail.trim(), adminPhone: settingsForm.adminPhone.trim() }
  try {
    localStorage.setItem('sistema-citas-admin-settings', JSON.stringify(updated))
    adminSettings.value = updated
    adminDialog.value = null
    notify('La configuración se guardó en este navegador.')
  } catch {
    notify('No se pudo guardar la configuración en este navegador.', 'error')
  }
}

function navigate(target: Section) { section.value = target; mobileMenu.value = false }
let clockTimer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  clockTimer = setInterval(() => { currentTime.value = Date.now() }, 60_000)
  loadData()
})
onUnmounted(() => { if (clockTimer) clearInterval(clockTimer) })
</script>

<template>
  <div class="app-shell" @click="adminMenuOpen = false">
    <aside class="sidebar" :class="{ 'sidebar-open': mobileMenu }">
      <a class="brand" href="#" @click.prevent="navigate('inicio')">
        <span class="brand-mark"><Activity :size="21" :stroke-width="2.6" /></span>
        <span class="brand-copy"><strong>nuvia</strong><small>CLÍNICA & SALUD</small></span>
      </a>
      <div class="workspace-label">ESPACIO DE TRABAJO</div>
      <nav class="main-nav" aria-label="Navegación principal">
        <button :class="{ active: section === 'inicio' }" @click="navigate('inicio')"><LayoutDashboard :size="19" /> <span>Panel principal</span></button>
        <button :class="{ active: section === 'pacientes' }" @click="navigate('pacientes')"><Users :size="19" /> <span>Pacientes</span><span class="nav-count">{{ patients.length }}</span></button>
        <button :class="{ active: section === 'citas' }" @click="navigate('citas')"><CalendarDays :size="19" /> <span>Citas médicas</span></button>
      </nav>
      <div class="sidebar-bottom" @click.stop>
        <div v-if="adminMenuOpen" class="admin-menu" role="menu" aria-label="Menú de administración">
          <button role="menuitem" @click="openAdminDialog('profile')"><UserRound :size="17" /><span><strong>Perfil administrativo</strong><small>Nombre y datos de contacto</small></span></button>
          <button role="menuitem" @click="openAdminDialog('settings')"><Settings :size="17" /><span><strong>Configuración general</strong><small>Nombre de la clínica</small></span></button>
        </div>
        <div class="user-profile">
          <button class="profile-trigger" :aria-expanded="adminMenuOpen" aria-label="Abrir menú de administración" @click="adminMenuOpen = !adminMenuOpen"><span class="avatar">{{ adminInitials }}</span><span class="profile-copy"><strong>{{ adminSettings.adminName }}</strong><small>{{ adminSettings.adminRole }}</small></span></button>
          <button class="icon-button profile-more" :aria-expanded="adminMenuOpen" aria-label="Más opciones de administración" @click="adminMenuOpen = !adminMenuOpen"><MoreHorizontal :size="19" /></button>
        </div>
      </div>
    </aside>

    <main class="main-area">
      <header class="topbar">
        <button class="icon-button mobile-trigger" aria-label="Abrir menú" @click="mobileMenu = !mobileMenu"><Menu :size="21" /></button>
        <div class="breadcrumb"><span>{{ adminSettings.clinicName }}</span><span class="crumb-slash">/</span><strong>{{ section === 'inicio' ? 'Panel principal' : section === 'pacientes' ? 'Pacientes' : 'Citas médicas' }}</strong></div>
        <div class="topbar-right"><span class="live-indicator"><i></i> Sistema activo</span><span class="topbar-date">{{ todayLabel }}</span><button class="avatar avatar-small topbar-profile" aria-label="Abrir perfil administrativo" @click="openAdminDialog('profile')">{{ adminInitials }}</button></div>
      </header>

      <div class="content-wrap">
        <div v-if="loading" class="loading-banner"><span class="spinner"></span> Conectando con el servidor médico…</div>
        <template v-if="section === 'inicio'">
          <section class="page-heading dashboard-heading">
            <div><span class="eyebrow"><span class="eyebrow-dot"></span> RESUMEN GENERAL</span><h1>Buenos días, <span>{{ adminSettings.adminName }}</span></h1><p>Este es el resumen de la actividad de tu clínica.</p></div>
            <button class="button button-primary" @click="patients.length ? (navigate('citas'), openAppointment()) : navigate('pacientes')"><Plus :size="18" /> {{ patients.length ? 'Nueva cita' : 'Registrar paciente' }}</button>
          </section>
          <section class="stats-grid" aria-label="Resumen de actividad">
            <article class="stat-card"><div class="stat-top"><span class="stat-icon lilac"><Users :size="19" /></span><span class="trend trend-neutral"><ArrowUpRight :size="14" /> En total</span></div><p>Pacientes registrados</p><div class="stat-value">{{ patients.length }}<span>pacientes</span></div><div class="stat-foot"><span class="mini-dots"><i></i><i></i><i></i><i></i><i></i></span><span>Directorio completo</span></div></article>
            <article class="stat-card"><div class="stat-top"><span class="stat-icon green"><CalendarDays :size="19" /></span><span class="trend trend-green"><Activity :size="14" /> Registro</span></div><p>Citas médicas</p><div class="stat-value">{{ appointments.length }}<span>citas</span></div><div class="stat-foot"><span class="foot-mark green-mark"><ArrowUpRight :size="13" /></span><span>En todos los estados</span></div></article>
            <article class="stat-card"><div class="stat-top"><span class="stat-icon amber"><Clock3 :size="19" /></span><span class="trend trend-amber">Pendientes</span></div><p>Citas en espera</p><div class="stat-value">{{ waitingCount }}<span>por atender</span></div><div class="stat-foot"><span class="foot-mark amber-mark"><ArrowDownRight :size="13" /></span><span>Requieren seguimiento</span></div></article>
            <article class="stat-card"><div class="stat-top"><span class="stat-icon mint"><CheckCheck :size="19" /></span><span class="trend trend-green">Completadas</span></div><p>Citas atendidas</p><div class="stat-value">{{ attendedCount }}<span>finalizadas</span></div><div class="stat-foot"><span class="foot-mark green-mark"><Check :size="13" /></span><span>Atención registrada</span></div></article>
          </section>
          <section class="dashboard-grid">
            <article class="panel activity-panel"><div class="panel-heading"><div><span class="eyebrow">ACTIVIDAD</span><h2>Próximas citas</h2></div><button class="text-button" @click="navigate('citas')">Ver todas <ArrowUpRight :size="15" /></button></div>
              <div v-if="upcomingAppointments.length" class="upcoming-list">
                <div v-for="item in upcomingAppointments" :key="item.id" class="upcoming-item"><div class="date-tile"><strong>{{ item.fecha.slice(8, 10) }}</strong><small>{{ new Intl.DateTimeFormat('es-PE', { month: 'short' }).format(new Date(`${item.fecha}T12:00:00`)) }}</small></div><div class="appointment-person"><strong>{{ patientName(item.id_paciente) }}</strong><span><Clock3 :size="13" /> {{ item.hora.slice(0, 5) }} <i>·</i> {{ item.pre_diagnostico }}</span></div><span class="status-pill status-waiting"><i></i>en espera</span></div>
              </div>
              <div v-else class="empty-state"><span class="empty-icon"><CalendarDays :size="22" /></span><strong>No hay citas futuras pendientes</strong><p>Las próximas consultas en espera aparecerán aquí.</p><button class="button button-light" :disabled="!patients.length" @click="patients.length && (navigate('citas'), openAppointment())"><Plus :size="16" /> Crear una cita</button><small v-if="!patients.length">Primero registra un paciente.</small></div>
            </article>
            <article class="panel quick-panel"><div class="panel-heading"><div><span class="eyebrow">ACCESOS RÁPIDOS</span><h2>Gestiona tu clínica</h2></div></div><p class="quick-intro">Accede rápidamente a las tareas más comunes.</p>
              <button class="quick-action" @click="openPatient()"><span class="quick-action-icon lilac"><UserRound :size="19" /></span><span><strong>Registrar paciente</strong><small>Añade una persona al directorio</small></span><ArrowUpRight :size="17" /></button>
              <button class="quick-action" :disabled="!patients.length" @click="navigate('citas'); openAppointment()"><span class="quick-action-icon green"><CalendarDays :size="19" /></span><span><strong>Agendar una cita</strong><small>Programa una nueva consulta</small></span><ArrowUpRight :size="17" /></button>
              <div class="care-note"><span><Stethoscope :size="17" /></span><p><strong>Una atención más cercana</strong><br />Mantén la información de tu clínica siempre organizada y actualizada.</p></div>
            </article>
          </section>
        </template>

        <template v-else-if="section === 'pacientes'">
          <section class="page-heading"><div><span class="eyebrow"><span class="eyebrow-dot"></span> DIRECTORIO</span><h1>Pacientes</h1><p>Administra la información de las personas registradas en tu clínica.</p></div><button class="button button-primary" @click="openPatient()"><Plus :size="18" /> Nuevo paciente</button></section>
          <section class="panel data-panel"><div class="data-toolbar"><div><h2>Todos los pacientes <span class="count-badge">{{ filteredPatients.length }}</span></h2><p>Busca por DNI, nombre o apellido.</p></div><label class="search-box"><Search :size="17" /><input v-model="patientSearch" type="search" placeholder="Buscar paciente…" aria-label="Buscar por DNI, nombre y apellido" /></label></div>
            <div class="table-scroll"><table><thead><tr><th>PACIENTE</th><th>DNI</th><th>FECHA DE NACIMIENTO</th><th>CELULAR</th><th class="action-column">ACCIONES</th></tr></thead><tbody><tr v-for="patient in filteredPatients" :key="patient.id"><td><div class="table-person"><span class="patient-avatar">{{ patient.nombre.charAt(0) }}{{ patient.apellido.charAt(0) }}</span><span><strong>{{ patient.nombre }} {{ patient.apellido }}</strong><small>ID #{{ patient.id }}</small></span></div></td><td class="mono-cell">{{ patient.dni }}</td><td>{{ formatDate(patient.fecha_de_nacimiento) }}</td><td>{{ patient.celular }}</td><td><div class="row-actions"><button class="icon-button edit-action" aria-label="Editar paciente" title="Editar" @click="openPatient(patient)"><Pencil :size="16" /></button><button class="icon-button delete-action" aria-label="Eliminar paciente" title="Eliminar" @click="removePatient(patient)"><Trash2 :size="16" /></button></div></td></tr></tbody></table></div>
            <div v-if="!filteredPatients.length" class="table-empty"><span class="empty-icon"><Users :size="22" /></span><strong>{{ patients.length ? 'No encontramos resultados' : 'Todavía no hay pacientes' }}</strong><p>{{ patients.length ? 'Prueba con otro DNI, nombre o apellido.' : 'Registra el primer paciente para empezar.' }}</p><button v-if="!patients.length" class="button button-light" @click="openPatient()"><Plus :size="16" /> Registrar paciente</button></div>
            <div v-else class="table-footer"><span>Mostrando <strong>{{ filteredPatients.length }}</strong> de <strong>{{ patients.length }}</strong> pacientes</span><span class="secure-note"><span></span> Información protegida</span></div>
          </section>
        </template>

        <template v-else>
          <section class="page-heading"><div><span class="eyebrow"><span class="eyebrow-dot green-dot"></span> AGENDA MÉDICA</span><h1>Citas médicas</h1><p>Organiza las consultas y mantén al día el seguimiento de cada paciente.</p></div><button class="button button-primary" :disabled="!patients.length" @click="openAppointment()"><Plus :size="18" /> Nueva cita</button></section>
          <section class="panel data-panel"><div class="data-toolbar appointments-toolbar"><div><h2>Agenda de citas <span class="count-badge">{{ filteredAppointments.length }}</span></h2><p>Filtra las consultas por día y estado de atención.</p></div><div class="filters"><label class="filter-box"><CalendarDays :size="16" /><input v-model="appointmentDate" type="date" aria-label="Filtrar por fecha" /></label><label class="filter-box"><Activity :size="16" /><select v-model="appointmentStatus" aria-label="Filtrar por estado"><option value="">Todos los estados</option><option value="en espera">En espera</option><option value="atendido">Atendido</option></select><ChevronDown :size="14" /></label></div></div>
            <div class="table-scroll"><table class="appointments-table"><thead><tr><th>PACIENTE</th><th>FECHA Y HORA</th><th>PRE-DIAGNÓSTICO</th><th>ESTADO</th><th class="action-column">ACCIONES</th></tr></thead><tbody><tr v-for="item in filteredAppointments" :key="item.id"><td><div class="table-person"><span class="patient-avatar appointment-avatar"><UserRound :size="16" /></span><span><strong>{{ patientName(item.id_paciente) }}</strong><small>Cita #{{ item.id }}</small></span></div></td><td><span class="date-time"><strong>{{ formatDate(item.fecha) }}</strong><small>{{ item.hora.slice(0, 5) }} h</small></span></td><td class="diagnosis-cell">{{ item.pre_diagnostico }}</td><td><button class="status-pill status-button" :class="item.estado === 'atendido' ? 'status-done' : 'status-waiting'" :aria-label="`Cambiar estado de ${item.estado} a ${item.estado === 'en espera' ? 'atendido' : 'en espera'}`" @click="toggleStatus(item)"><i></i>{{ item.estado }}<Check v-if="item.estado === 'en espera'" :size="13" /></button></td><td><div class="row-actions"><button class="icon-button edit-action" aria-label="Editar cita" title="Editar" @click="openAppointment(item)"><Pencil :size="16" /></button><button class="icon-button delete-action" aria-label="Eliminar cita" title="Eliminar" @click="removeAppointment(item)"><Trash2 :size="16" /></button></div></td></tr></tbody></table></div>
            <div v-if="!filteredAppointments.length" class="table-empty"><span class="empty-icon"><CalendarDays :size="22" /></span><strong>{{ appointments.length ? 'No hay citas para estos filtros' : 'Todavía no hay citas registradas' }}</strong><p>{{ appointments.length ? 'Cambia la fecha o el estado seleccionado.' : patients.length ? 'Agenda la primera consulta de tu clínica.' : 'Primero registra un paciente para agendar una cita.' }}</p><button v-if="!appointments.length && patients.length" class="button button-light" @click="openAppointment()"><Plus :size="16" /> Agendar una cita</button></div>
            <div v-else class="table-footer"><span>Mostrando <strong>{{ filteredAppointments.length }}</strong> de <strong>{{ appointments.length }}</strong> citas</span><span class="status-legend"><span><i class="legend-waiting"></i> En espera</span><span><i class="legend-done"></i> Atendido</span></span></div>
          </section>
        </template>
      </div>
    </main>

    <div v-if="mobileMenu" class="mobile-overlay" @click="mobileMenu = false"></div>
    <div v-if="modal" class="modal-backdrop" @click.self="modal = null"><section class="modal-card" role="dialog" aria-modal="true" :aria-labelledby="'modal-title'"><header class="modal-header"><div><span class="eyebrow">{{ modal === 'patient' ? 'DIRECTORIO DE PACIENTES' : 'AGENDA MÉDICA' }}</span><h2 id="modal-title">{{ modal === 'patient' ? (editingPatient ? 'Editar paciente' : 'Nuevo paciente') : (editingAppointment ? 'Editar cita' : 'Agendar cita') }}</h2><p>{{ modal === 'patient' ? 'Completa los datos para mantener el directorio actualizado.' : 'Registra los detalles de la consulta médica.' }}</p></div><button class="icon-button" aria-label="Cerrar" @click="modal = null"><X :size="20" /></button></header>
      <form v-if="modal === 'patient'" class="form-grid" @submit.prevent="savePatient"><label class="form-field"><span>DNI <b>*</b></span><input v-model="patientForm.dni" inputmode="numeric" maxlength="8" pattern="\d{8}" placeholder="8 dígitos" required /><small>Debe tener exactamente 8 dígitos.</small></label><label class="form-field"><span>Celular <b>*</b></span><input v-model="patientForm.celular" inputmode="numeric" maxlength="9" pattern="\d{9}" placeholder="9 dígitos" required /></label><label class="form-field"><span>Nombre <b>*</b></span><input v-model.trim="patientForm.nombre" maxlength="100" placeholder="Nombre del paciente" required /></label><label class="form-field"><span>Apellido <b>*</b></span><input v-model.trim="patientForm.apellido" maxlength="100" placeholder="Apellido del paciente" required /></label><label class="form-field form-span"><span>Fecha de nacimiento <b>*</b></span><input v-model="patientForm.fecha_de_nacimiento" type="date" :max="new Date().toISOString().slice(0, 10)" required /></label><div class="form-actions form-span"><button type="button" class="button button-outline" @click="modal = null">Cancelar</button><button type="submit" class="button button-primary"><Check :size="17" /> {{ editingPatient ? 'Guardar cambios' : 'Registrar paciente' }}</button></div></form>
      <form v-else class="form-grid" @submit.prevent="saveAppointment"><label class="form-field form-span"><span>Paciente <b>*</b></span><select v-model.number="appointmentForm.id_paciente" required><option :value="0" disabled>Selecciona un paciente</option><option v-for="patient in patients" :key="patient.id" :value="patient.id">{{ patient.nombre }} {{ patient.apellido }} · DNI {{ patient.dni }}</option></select></label><label class="form-field"><span>Fecha <b>*</b></span><input v-model="appointmentForm.fecha" type="date" required /></label><label class="form-field"><span>Hora <b>*</b></span><input v-model="appointmentForm.hora" type="time" required /></label><label class="form-field form-span"><span>Pre-diagnóstico <b>*</b></span><textarea v-model.trim="appointmentForm.pre_diagnostico" maxlength="500" rows="3" placeholder="Motivo o descripción de la consulta" required></textarea><small>Hasta 500 caracteres.</small></label><label class="form-field form-span"><span>Estado de la cita <b>*</b></span><select v-model="appointmentForm.estado"><option value="en espera">En espera</option><option value="atendido">Atendido</option></select></label><div class="form-actions form-span"><button type="button" class="button button-outline" @click="modal = null">Cancelar</button><button type="submit" class="button button-primary"><Check :size="17" /> {{ editingAppointment ? 'Guardar cambios' : 'Agendar cita' }}</button></div></form>
    </section></div>
    <div v-if="adminDialog" class="modal-backdrop" @click.self="adminDialog = null"><section class="modal-card" role="dialog" aria-modal="true" aria-labelledby="admin-modal-title"><header class="modal-header"><div><span class="eyebrow">{{ adminDialog === 'profile' ? 'ADMINISTRACIÓN' : 'SISTEMA' }}</span><h2 id="admin-modal-title">{{ adminDialog === 'profile' ? 'Perfil administrativo' : 'Configuración general' }}</h2><p>{{ adminDialog === 'profile' ? 'Actualiza el nombre y los datos de contacto del administrador.' : 'Define el nombre que identifica a tu clínica en el panel.' }}</p></div><button class="icon-button" aria-label="Cerrar" @click="adminDialog = null"><X :size="20" /></button></header>
      <form v-if="adminDialog === 'profile'" class="form-grid" @submit.prevent="saveAdminSettings"><label class="form-field form-span"><span>Nombre del administrador <b>*</b></span><input v-model.trim="settingsForm.adminName" maxlength="100" placeholder="Nombre y apellido" required /></label><label class="form-field form-span"><span>Cargo o función <b>*</b></span><input v-model.trim="settingsForm.adminRole" maxlength="100" placeholder="Ej. Administración" required /></label><label class="form-field form-span"><span>Correo administrativo</span><input v-model.trim="settingsForm.adminEmail" type="email" maxlength="150" placeholder="correo@clinica.com" /></label><label class="form-field form-span"><span>Teléfono administrativo</span><input v-model.trim="settingsForm.adminPhone" type="tel" maxlength="30" placeholder="Teléfono de contacto" /></label><div class="form-actions form-span"><button type="button" class="button button-outline" @click="adminDialog = null">Cancelar</button><button type="submit" class="button button-primary"><Check :size="17" /> Guardar perfil</button></div></form>
      <form v-else class="form-grid" @submit.prevent="saveAdminSettings"><label class="form-field form-span"><span>Nombre de la clínica <b>*</b></span><input v-model.trim="settingsForm.clinicName" maxlength="120" placeholder="Nombre de la clínica" required /><small>Se mostrará en el encabezado del panel.</small></label><div class="form-actions form-span"><button type="button" class="button button-outline" @click="adminDialog = null">Cancelar</button><button type="submit" class="button button-primary"><Check :size="17" /> Guardar configuración</button></div></form>
    </section></div>
    <Transition name="toast"><div v-if="toast" class="toast-message" :class="`toast-${toast.type}`"><span class="toast-symbol">{{ toast.type === 'success' ? '✓' : '!' }}</span>{{ toast.message }}<button aria-label="Cerrar mensaje" @click="toast = null"><X :size="16" /></button></div></Transition>
  </div>
</template>
