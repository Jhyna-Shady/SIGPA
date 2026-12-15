import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, token, type Usuario } from './api'

interface Ctx {
  usuario: Usuario | null
  cargando: boolean
  entrar: (u: string, p: string) => Promise<void>
  salir: () => void
  puede: (permiso: string) => boolean
}

const AuthCtx = createContext<Ctx | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [cargando, setCargando] = useState(true)

  useEffect(() => {
    if (!token.get()) {
      setCargando(false)
      return
    }
    api<Usuario>('/auth/me')
      .then(setUsuario)
      .catch(() => token.clear())
      .finally(() => setCargando(false))
  }, [])

  const entrar = async (username: string, password: string) => {
    const r = await api<{ access_token: string; usuario: Usuario }>('/auth/login', {
      method: 'POST',
      body: new URLSearchParams({ username, password }),
    })
    token.set(r.access_token)
    setUsuario(r.usuario)
  }
  const salir = () => {
    token.clear()
    setUsuario(null)
  }
  const puede = (p: string) => !!usuario?.permisos.includes(p)
  return <AuthCtx.Provider value={{ usuario, cargando, entrar, salir, puede }}>{children}</AuthCtx.Provider>
}

export function useAuth() {
  const c = useContext(AuthCtx)
  if (!c) throw new Error('useAuth fuera de AuthProvider')
  return c
}
