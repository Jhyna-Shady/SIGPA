import { ShieldCheck } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, fmt, token, type Productor, type Usuario } from '../api'
import { useAuth } from '../auth'
import { Alerta, Campo, Cargando, Modal, useCarga, useEnvio } from '../components/ui'
import { ROL_TXT } from '../roles'

interface Aud { id: number; fecha: string; username: string | null; accion: string; entidad: string | null; entidad_id: number | null; resultado: string; detalle: unknown }

export default function Admin() {
  const { puede } = useAuth()
  const [sp] = useSearchParams()
  const [tab, setTab] = useState(sp.get('vista') ?? (puede('usuarios.gestionar') ? 'usuarios' : 'auditoria'))
  return (
    <>
      <span className="nivel"><ShieldCheck size={13} /> Transversal · Seguridad</span>
      <h1>Administración</h1>
      <p className="sub">Cuentas, auditoría de operaciones, respaldo y reinicio del entorno de demostración.</p>
      <div className="tabs">
        {puede('usuarios.gestionar') && <button className={tab === 'usuarios' ? 'on' : ''} onClick={() => setTab('usuarios')}>Usuarios</button>}
        <button className={tab === 'auditoria' ? 'on' : ''} onClick={() => setTab('auditoria')}>Auditoría</button>
        {puede('respaldo.generar') && <button className={tab === 'respaldo' ? 'on' : ''} onClick={() => setTab('respaldo')}>Respaldo y demo</button>}
      </div>
      {tab === 'usuarios' && <Usuarios />}
      {tab === 'auditoria' && <Auditoria />}
      {tab === 'respaldo' && <Respaldo />}
    </>
  )
}

function Usuarios() {
  const { usuario: yo } = useAuth()
  const lista = useCarga(() => api<Usuario[]>('/admin/usuarios'), [])
  const prods = useCarga(() => api<Productor[]>('/productores').catch(() => [] as Productor[]), [])
  const [f, setF] = useState({ username: '', nombre: '', rol: 'tecnico', password: '', productor_id: '' })
  const env = useEnvio()
  const crear = async (e: FormEvent) => {
    e.preventDefault()
    if (await env.enviar(() => api('/admin/usuarios', { body: { ...f, productor_id: f.productor_id ? Number(f.productor_id) : null } }), `Cuenta ${f.username} creada.`)) {
      setF({ username: '', nombre: '', rol: 'tecnico', password: '', productor_id: '' })
      lista.recargar()
    }
  }
  const cambiar = (u: Usuario, body: Record<string, unknown>, msg: string) => env.enviar(() => api(`/admin/usuarios/${u.id}`, { method: 'PATCH', body }).then(lista.recargar), msg)
  const [clave, setClave] = useState<Usuario | null>(null)
  const [nueva, setNueva] = useState('')
  return (
    <>
      <form className="card" onSubmit={crear}>
        <h2>Nueva cuenta</h2>
        <div className="fila">
          <Campo label="Usuario"><input value={f.username} onChange={(e) => setF({ ...f, username: e.target.value.toLowerCase() })} required pattern="[a-z0-9_.]{3,40}" /></Campo>
          <Campo label="Nombre"><input value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} required minLength={3} /></Campo>
          <Campo label="Rol"><select value={f.rol} onChange={(e) => setF({ ...f, rol: e.target.value })}>
            <option value="productor">Productor</option><option value="tecnico">Técnico</option><option value="administrador">Administrador</option><option value="directivo">Directivo</option><option value="sistemas">Sistemas</option></select></Campo>
          {f.rol === 'productor' && <Campo label="Productor vinculado (ID)"><input type="number" value={f.productor_id} onChange={(e) => setF({ ...f, productor_id: e.target.value })} required style={{ width: 100 }} title={prods.datos?.map((p) => `${p.id}: ${p.nombre}`).join('\n')} /></Campo>}
          <Campo label="Contraseña (mín. 8)"><input type="password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required minLength={8} /></Campo>
          <button disabled={env.enviando}>Crear</button>
        </div>
        <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
      </form>
      <div className="card">
        {lista.cargando && !lista.datos ? <Cargando /> : (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Usuario</th><th>Nombre</th><th>Rol</th><th>Estado</th><th></th></tr></thead>
            <tbody>{lista.datos?.map((u) => (
              <tr key={u.id}><td>{u.username}</td><td>{u.nombre}</td><td>{ROL_TXT[u.rol] ?? u.rol}</td><td>{u.activo ? <span className="pill ok">Activa</span> : <span className="pill err">Inactiva</span>}</td>
                <td className="fila">{u.id !== yo?.id && <>
                  <button className="link" onClick={() => cambiar(u, { activo: !u.activo }, u.activo ? 'Cuenta desactivada.' : 'Cuenta activada.')}>{u.activo ? 'Desactivar' : 'Activar'}</button>
                  <button className="link" onClick={() => setClave(u)}>Restablecer contraseña</button>
                </>}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </div>
      {clave && (
        <Modal titulo={`Nueva contraseña para ${clave.username}`} onCerrar={() => { setClave(null); setNueva('') }}>
          <form onSubmit={async (e) => { e.preventDefault(); if (await cambiar(clave, { password: nueva }, `Contraseña de ${clave.username} restablecida.`)) { setClave(null); setNueva('') } }}>
            <Campo label="Contraseña nueva (mínimo 8 caracteres)"><input type="text" value={nueva} onChange={(e) => setNueva(e.target.value)} minLength={8} required autoFocus /></Campo>
            <p className="muted small">Comuníquela a la persona en privado; el cambio queda en la auditoría.</p>
            <div className="fila"><button disabled={env.enviando}>Guardar</button><button type="button" className="sec" onClick={() => setClave(null)}>Cancelar</button></div>
          </form>
        </Modal>
      )}
    </>
  )
}

function Auditoria() {
  const [f, setF] = useState({ accion: '', resultado: '', username: '' })
  const lista = useCarga(() => api<Aud[]>('/admin/auditoria', { params: { ...f, limite: 300 } }), [f])
  return (
    <div className="card">
      <div className="fila" style={{ marginBottom: 12 }}>
        <Campo label="Acción contiene"><input value={f.accion} onChange={(e) => setF({ ...f, accion: e.target.value })} placeholder="dss, sanidad…" /></Campo>
        <Campo label="Usuario"><input value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></Campo>
        <Campo label="Resultado"><select value={f.resultado} onChange={(e) => setF({ ...f, resultado: e.target.value })}><option value="">Todos</option><option value="ok">OK</option><option value="denegado">Denegado</option><option value="error">Error</option></select></Campo>
      </div>
      {lista.cargando && !lista.datos ? <Cargando /> : (
        <div className="tabla-scroll"><table>
          <thead><tr><th>Fecha</th><th>Usuario</th><th>Acción</th><th>Entidad</th><th>Resultado</th><th>Detalle</th></tr></thead>
          <tbody>{lista.datos?.map((a) => (
            <tr key={a.id}><td className="small mono">{fmt.fechaHora(a.fecha)}</td><td>{a.username ?? '—'}</td><td>{a.accion}</td><td>{a.entidad ? `${a.entidad} ${a.entidad_id ?? ''}` : '—'}</td>
              <td><span className={`pill ${a.resultado === 'ok' ? 'ok' : a.resultado === 'denegado' ? 'err' : 'warn'}`}>{a.resultado}</span></td>
              <td className="small mono" style={{ maxWidth: 380, wordBreak: 'break-word' }}>{a.detalle ? JSON.stringify(a.detalle) : ''}</td></tr>
          ))}</tbody>
        </table></div>
      )}
    </div>
  )
}

function Respaldo() {
  const { puede } = useAuth()
  const env = useEnvio()
  const descargar = () => env.enviar(async () => {
    const r = await fetch('/api/admin/respaldo', { headers: { Authorization: `Bearer ${token.get()}` } })
    if (!r.ok) throw new Error('No se pudo generar el respaldo.')
    const url = URL.createObjectURL(await r.blob())
    const a = document.createElement('a')
    a.href = url
    a.download = `sigpa-respaldo-${new Date().toISOString().slice(0, 10)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }, 'Respaldo descargado (las contraseñas no se incluyen).')
  return (
    <div className="card">
      <h2>Respaldo del entorno de prueba</h2>
      <p className="muted">Exporta todas las tablas en JSON. Para un respaldo completo de PostgreSQL use también <code>pg_dump</code> (ver README).</p>
      <button onClick={descargar} disabled={env.enviando}>Descargar respaldo JSON</button>
      <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
      {puede('demo.reiniciar') && <ReiniciarDemo />}
    </div>
  )
}

function ReiniciarDemo() {
  const { salir } = useAuth()
  const [abierto, setAbierto] = useState(false)
  const [txt, setTxt] = useState('')
  const env = useEnvio()
  const reiniciar = async (e: FormEvent) => {
    e.preventDefault()
    if (await env.enviar(() => api('/admin/reiniciar-demo', { body: { confirmar: txt } }), 'ok')) {
      alert('Datos de demostración regenerados. Vuelva a iniciar sesión.')
      salir()
    }
  }
  return (
    <>
      <hr style={{ margin: '22px 0', border: 0, borderTop: '1px solid var(--borde)' }} />
      <h2>Reiniciar la demostración</h2>
      <p className="muted">Borra todos los registros y vuelve a cargar los datos iniciales de demostración (semilla 2026). Útil antes de una presentación o tras pruebas. Las cuentas vuelven a la contraseña de demostración.</p>
      <button className="peligro" onClick={() => setAbierto(true)}>Reiniciar datos de demostración…</button>
      {abierto && (
        <Modal titulo="¿Reiniciar la demostración?" onCerrar={() => setAbierto(false)}>
          <form onSubmit={reiniciar}>
            <Alerta tipo="warn">Se perderán todos los registros hechos desde la última carga. Esta acción no se puede deshacer (descargue antes un respaldo si lo necesita).</Alerta>
            <Campo label="Escriba REINICIAR para confirmar"><input value={txt} onChange={(e) => setTxt(e.target.value)} autoFocus autoComplete="off" /></Campo>
            <Alerta>{env.error}</Alerta>
            <div className="fila"><button className="peligro" disabled={txt !== 'REINICIAR' || env.enviando}>{env.enviando ? 'Regenerando… (puede tardar unos segundos)' : 'Reiniciar ahora'}</button><button type="button" className="sec" onClick={() => setAbierto(false)}>Cancelar</button></div>
          </form>
        </Modal>
      )}
    </>
  )
}
