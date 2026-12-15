import { useState, type FormEvent } from 'react'
import { useAuth } from '../auth'
import { Alerta, Campo } from '../components/ui'

export default function Login() {
  const { entrar } = useAuth()
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setEnviando(true)
    try {
      await entrar(u, p)
    } catch (ex) {
      setError((ex as Error).message)
    } finally {
      setEnviando(false)
    }
  }
  return (
    <div className="login">
      <div className="card">
        <h1>SIGPA</h1>
        <p className="sub">Sistema de información para la gestión productiva, sanitaria y reproductiva de alpacas</p>
        <form onSubmit={enviar}>
          <Campo label="Usuario"><input value={u} onChange={(e) => setU(e.target.value)} autoFocus autoComplete="username" required /></Campo>
          <Campo label="Contraseña"><input type="password" value={p} onChange={(e) => setP(e.target.value)} autoComplete="current-password" required /></Campo>
          <Alerta>{error}</Alerta>
          <button disabled={enviando}>{enviando ? 'Ingresando…' : 'Ingresar'}</button>
        </form>
        <p className="muted small" style={{ marginTop: 16 }}>
          Cuentas de demostración: <code>admin</code>, <code>tecnico1</code>, <code>directivo</code>, <code>sistemas</code>, <code>productor01</code>.
          Contraseña: <code>Sigpa2026!</code>
        </p>
      </div>
    </div>
  )
}
