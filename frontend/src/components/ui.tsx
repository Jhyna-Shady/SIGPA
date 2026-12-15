import { useCallback, useEffect, useState, type ReactNode } from 'react'

export function Alerta({ tipo = 'error', children }: { tipo?: 'error' | 'ok' | 'warn' | 'info'; children: ReactNode }) {
  if (!children) return null
  return <div className={`alerta ${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>{children}</div>
}

export function Campo({ label, children, className = '' }: { label: string; children: ReactNode; className?: string }) {
  return <label className={`campo ${className}`}>{label}{children}</label>
}

export function Cargando() {
  return <p className="muted">Cargando…</p>
}

export function Estado({ estado }: { estado: string }) {
  const clase = estado === 'activa' || estado === 'ok' ? 'ok' : estado === 'baja' ? 'err' : 'warn'
  const txt: Record<string, string> = { datos_insuficientes: 'Datos insuficientes', ok: 'OK', activa: 'Activa', baja: 'Baja' }
  return <span className={`pill ${clase}`}>{txt[estado] ?? estado}</span>
}

/** Carga datos asíncronos con estado de error y recarga manual. */
export function useCarga<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [datos, setDatos] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(true)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const cargar = useCallback(fn, deps)
  const recargar = useCallback(() => {
    setCargando(true)
    setError('')
    cargar()
      .then(setDatos)
      .catch((e: Error) => setError(e.message))
      .finally(() => setCargando(false))
  }, [cargar])
  useEffect(recargar, [recargar])
  return { datos, error, cargando, recargar, setDatos }
}

/** Envía un formulario y gestiona mensajes de éxito/error. */
export function useEnvio() {
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [enviando, setEnviando] = useState(false)
  const enviar = async (fn: () => Promise<unknown>, exito: string) => {
    setError('')
    setOk('')
    setEnviando(true)
    try {
      await fn()
      setOk(exito)
      return true
    } catch (e) {
      setError((e as Error).message)
      return false
    } finally {
      setEnviando(false)
    }
  }
  return { error, ok, enviando, enviar, setOk, setError }
}

export const GRUPO_COLOR: Record<string, string> = { A: 'var(--series-1)', B: 'var(--series-2)', C: 'var(--series-3)' }

export function Grupo({ g }: { g: string }) {
  return <span className="mono" style={{ whiteSpace: 'nowrap' }}><span className="swatch" style={{ background: GRUPO_COLOR[g] }} aria-hidden />Grupo {g}</span>
}
