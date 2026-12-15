import { useState, type FormEvent } from 'react'
import { Eye, EyeOff, Lock, PawPrint, User } from 'lucide-react'
import { useAuth } from '../auth'
import { Alerta, Campo } from '../components/ui'

const DEMO = 'Sigpa2026!'
const PERFILES = [
  { u: 'productor01', rol: 'Productor', d: 'Su hato: alpacas, partos, esquilas' },
  { u: 'tecnico1', rol: 'Técnico', d: 'Sanidad y registros por completar' },
  { u: 'admin', rol: 'Administrador', d: 'Indicadores y decisiones (DSS)' },
  { u: 'directivo', rol: 'Directivo', d: 'Consulta de resultados' },
  { u: 'sistemas', rol: 'Resp. del sistema', d: 'Cuentas, auditoría, reinicio' },
]

export default function Login() {
  const { entrar } = useAuth()
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [ver, setVer] = useState(false)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const ingresar = async (usuario: string, clave: string) => {
    setError('')
    setEnviando(true)
    try {
      await entrar(usuario, clave)
    } catch (ex) {
      setError((ex as Error).message)
    } finally {
      setEnviando(false)
    }
  }
  const enviar = (e: FormEvent) => { e.preventDefault(); ingresar(u, p) }

  return (
    <div className="login">
      <div className="login-caja">
        <section className="login-info">
          <div>
            <div className="marca" style={{ padding: 0, border: 0 }}><div className="logo"><PawPrint size={22} /></div><h1 style={{ margin: 0 }}>SIGPA</h1></div>
            <p className="lema" style={{ marginTop: 12 }}>Sistema de información para la gestión productiva, sanitaria y reproductiva de alpacas</p>
          </div>
          <p>Gestión del hato de la <strong style={{ color: '#fff' }}>Asociación Alpaquera Simulada de Puno (AASP)</strong>: 24 productores organizados en los grupos A, B y C.</p>
          <div className="niveles" aria-label="Arquitectura en tres niveles">
            <div><b>TPS</b><span>Registro diario: alpacas, sanidad, reproducción y esquila</span></div>
            <div><b>MIS</b><span>4 indicadores: vacunación, natalidad, fibra y calidad del registro</span></div>
            <div><b>DSS</b><span>Prioriza qué grupo revisar primero según las horas disponibles</span></div>
          </div>
          <p style={{ marginTop: 'auto' }}>Acceso por 5 roles · contraseñas cifradas · toda operación queda en la auditoría.</p>
        </section>

        <section className="login-form">
          <h2>Iniciar sesión</h2>
          <p className="muted small" style={{ margin: 0 }}>Ingrese sus credenciales o elija un perfil de demostración.</p>
          <form onSubmit={enviar}>
            <Campo label="Usuario">
              <div className="con-icono"><User size={16} /><input value={u} onChange={(e) => setU(e.target.value)} autoFocus autoComplete="username" required placeholder="p. ej. tecnico1" /></div>
            </Campo>
            <Campo label="Contraseña">
              <div className="fila" style={{ flexWrap: 'nowrap', gap: 8 }}>
                <div className="con-icono" style={{ flex: 1 }}><Lock size={16} /><input type={ver ? 'text' : 'password'} value={p} onChange={(e) => setP(e.target.value)} autoComplete="current-password" required /></div>
                <button type="button" className="sec" onClick={() => setVer(!ver)} aria-pressed={ver} aria-label={ver ? 'Ocultar contraseña' : 'Mostrar contraseña'}>{ver ? <EyeOff size={16} /> : <Eye size={16} />}</button>
              </div>
            </Campo>
            <Alerta>{error}</Alerta>
            <button disabled={enviando} style={{ padding: '10px 16px' }}>{enviando ? 'Ingresando…' : 'Ingresar'}</button>
          </form>
          <div style={{ marginTop: 24 }}>
            <div className="seccion-t">Acceso rápido por perfil</div>
            <div className="perfiles">
              {PERFILES.map((x) => (
                <button key={x.u} type="button" disabled={enviando} onClick={() => ingresar(x.u, DEMO)}>
                  <strong>{x.rol}</strong><span>{x.d}</span>
                </button>
              ))}
            </div>
            <p className="muted small" style={{ marginTop: 12 }}>Contraseña de todas las cuentas de demostración: <code>{DEMO}</code></p>
          </div>
        </section>
      </div>
    </div>
  )
}
