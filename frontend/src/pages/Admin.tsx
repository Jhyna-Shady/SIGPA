import { useState, type FormEvent } from 'react'
import { api, fmt, token, type Productor, type Usuario } from '../api'
import { useAuth } from '../auth'
import { Alerta, Campo, Cargando, useCarga, useEnvio } from '../components/ui'

interface Aud { id: number; fecha: string; username: string | null; accion: string; entidad: string | null; entidad_id: number | null; resultado: string; detalle: unknown }

export default function Admin() {
  const { puede } = useAuth()
  const [tab, setTab] = useState(puede('usuarios.gestionar') ? 'usuarios' : 'auditoria')
  return (
    <>
      <h1>Administración</h1>
      <p className="sub">Cuentas, auditoría de operaciones y respaldo del entorno de prueba.</p>
      <div className="tabs">
        {puede('usuarios.gestionar') && <button className={tab === 'usuarios' ? 'on' : ''} onClick={() => setTab('usuarios')}>Usuarios</button>}
        <button className={tab === 'auditoria' ? 'on' : ''} onClick={() => setTab('auditoria')}>Auditoría</button>
        {puede('respaldo.generar') && <button className={tab === 'respaldo' ? 'on' : ''} onClick={() => setTab('respaldo')}>Respaldo</button>}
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
              <tr key={u.id}><td>{u.username}</td><td>{u.nombre}</td><td>{u.rol}</td><td>{u.activo ? <span className="pill ok">Activa</span> : <span className="pill err">Inactiva</span>}</td>
                <td className="fila">{u.id !== yo?.id && <>
                  <button className="link" onClick={() => cambiar(u, { activo: !u.activo }, u.activo ? 'Cuenta desactivada.' : 'Cuenta activada.')}>{u.activo ? 'Desactivar' : 'Activar'}</button>
                  <button className="link" onClick={() => { const p = prompt(`Nueva contraseña para ${u.username} (mín. 8):`); if (p) cambiar(u, { password: p }, 'Contraseña restablecida.') }}>Restablecer contraseña</button>
                </>}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </div>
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
    </div>
  )
}
