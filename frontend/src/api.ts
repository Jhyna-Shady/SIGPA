// Cliente HTTP de la API SIGPA y tipos compartidos.
export type Rol = 'productor' | 'tecnico' | 'administrador' | 'directivo' | 'sistemas'

export interface Usuario {
  id: number
  username: string
  nombre: string
  rol: Rol
  activo: boolean
  productor_id: number | null
  permisos: string[]
}

export interface Alpaca {
  id: number
  codigo: string
  sexo: 'M' | 'H'
  raza: string
  color: string | null
  fecha_nacimiento: string
  fecha_estimada: boolean
  peso_kg: number | null
  grupo: 'A' | 'B' | 'C'
  productor_id: number
  madre_id: number | null
  padre_id: number | null
  estado: 'activa' | 'baja'
  fecha_baja: string | null
  motivo_baja: string | null
}

export interface AlpacaDetalle extends Alpaca {
  productor_nombre: string
  madre_codigo: string | null
  padre_codigo: string | null
  edad_meses: number
}

export interface Productor { id: number; codigo: string; nombre: string; grupo: string }

export interface Kpi {
  nombre: string
  unidad: string
  formula: string
  numerador: number
  denominador: number
  valor: number | null
  estado: 'ok' | 'no_calculable'
  mensaje: string | null
  universo: string
  filtros: Record<string, unknown>
  advertencias: string[]
}

export interface Alternativa {
  grupo: string
  elegibles: number
  sin_registro: number
  registros_evaluados: number
  registros_incompletos: number
  pendientes: number
  b: number | null
  q: number | null
  v: number | null
  puntaje: number | null
  contribuciones: { B: number; Q: number; V: number } | null
  esfuerzo_horas: number
  posicion: number | null
  en_plan: boolean
  estado: string
  advertencias: string[] | null
}

export interface Escenario {
  id: number
  nombre: string
  fecha_corte: string
  periodo_inicio: string
  periodo_fin: string
  vacuna: string
  edad_min_meses: number
  capacidad_horas: number
  horas_por_pendiente: number
  horas_por_grupo: Record<string, number> | null
  configuracion_id: number
  pesos: { B: number; Q: number; V: number; version: number }
  resumen: {
    plan: string[]
    ranking: string[]
    horas_usadas: number
    horas_restantes: number
    grupos_no_cubiertos: string[]
    pendientes_no_cubiertos: number
    horas_no_cubiertas: number
    grupos_datos_insuficientes: string[]
    advertencia_general: string
  }
  creado_en: string
  alternativas: Alternativa[]
}

export interface Configuracion {
  id: number
  version: number
  peso_b: number
  peso_q: number
  peso_v: number
  activa: boolean
  nota: string | null
  creado_en: string
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

const TOKEN_KEY = 'sigpa_token'
export const token = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

function mensaje(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail))
    return detail
      .map((d: { loc?: (string | number)[]; msg?: string }) => `${(d.loc ?? []).slice(1).join('.')}: ${d.msg ?? ''}`)
      .join(' · ')
  return 'Error inesperado'
}

export async function api<T>(ruta: string, opciones: { method?: string; body?: unknown; params?: Record<string, unknown> } = {}): Promise<T> {
  const url = new URL('/api' + ruta, window.location.origin)
  for (const [k, v] of Object.entries(opciones.params ?? {}))
    if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v))
  const headers: Record<string, string> = {}
  const t = token.get()
  if (t) headers.Authorization = `Bearer ${t}`
  let body: BodyInit | undefined
  if (opciones.body instanceof URLSearchParams) body = opciones.body
  else if (opciones.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(opciones.body)
  }
  const r = await fetch(url, { method: opciones.method ?? (body ? 'POST' : 'GET'), headers, body })
  if (r.status === 401 && !ruta.startsWith('/auth/login')) {
    token.clear()
    window.location.href = '/login'
  }
  const datos = r.headers.get('content-type')?.includes('json') ? await r.json() : null
  if (!r.ok) throw new ApiError(r.status, mensaje(datos?.detail))
  return datos as T
}

export const fmt = {
  num: (v: number | null | undefined, d = 2) =>
    v === null || v === undefined ? '—' : v.toLocaleString('es-PE', { maximumFractionDigits: d, minimumFractionDigits: 0 }),
  fecha: (s: string | null | undefined) => (s ? new Date(s.length === 10 ? s + 'T12:00:00' : s).toLocaleDateString('es-PE') : '—'),
  fechaHora: (s: string) => new Date(s).toLocaleString('es-PE'),
}

export const hoy = () => new Date().toISOString().slice(0, 10)
