import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, fmt, hoy, type AlpacaDetalle } from '../api'
import { useAuth } from '../auth'
import { Alerta, Campo, Cargando, Estado, Grupo, useCarga, useEnvio } from '../components/ui'

interface Evento { fecha: string; modulo: string; tipo: string; detalle: string; responsable?: string; anulado: boolean }

const MODULO: Record<string, string> = { alpacas: 'Registro', sanidad: 'Sanidad', reproduccion: 'Reproducción', produccion: 'Producción' }

export default function Ficha() {
  const { id } = useParams()
  const { puede } = useAuth()
  const ficha = useCarga(() => api<AlpacaDetalle>(`/alpacas/${id}`), [id])
  const hist = useCarga(() => api<{ eventos: Evento[] }>(`/alpacas/${id}/historial`), [id])
  const [filtroMod, setFiltroMod] = useState('')
  const a = ficha.datos
  if (ficha.error) return <Alerta>{ficha.error}</Alerta>
  if (!a) return <Cargando />
  const recargar = () => { ficha.recargar(); hist.recargar() }
  const eventos = (hist.datos?.eventos ?? []).filter((e) => !filtroMod || e.modulo === filtroMod)
  const q = `?codigo=${a.codigo}`

  return (
    <>
      <p className="small"><Link to="/alpacas">← Alpacas</Link></p>
      <div className="fila entre">
        <div>
          <h1>{a.codigo} <Estado estado={a.estado} /></h1>
          <p className="sub">{a.sexo === 'H' ? 'Hembra' : 'Macho'} {a.raza} · {a.edad_meses} meses · <Grupo g={a.grupo} /> · {a.productor_nombre}</p>
        </div>
        <div className="fila">
          {puede('sanidad.registrar') && <Link to={`/sanidad${q}`}><button className="sec">+ Evento sanitario</button></Link>}
          {puede('reproduccion.registrar') && <Link to={`/reproduccion${q}`}><button className="sec">+ Reproducción</button></Link>}
          {puede('produccion.registrar') && <Link to={`/produccion${q}`}><button className="sec">+ Esquila</button></Link>}
        </div>
      </div>
      <div className="grid g3">
        <div className="card">
          <h2>Ficha individual</h2>
          <table><tbody>
            <tr><th>Nacimiento</th><td>{fmt.fecha(a.fecha_nacimiento)}{a.fecha_estimada && ' (estimada)'}</td></tr>
            <tr><th>Color</th><td>{a.color ?? '—'}</td></tr>
            <tr><th>Peso</th><td>{a.peso_kg ? `${fmt.num(a.peso_kg, 1)} kg` : <span className="muted">Sin dato</span>}</td></tr>
            <tr><th>Madre</th><td>{a.madre_id ? <Link to={`/alpacas/${a.madre_id}`}>{a.madre_codigo}</Link> : '—'}</td></tr>
            <tr><th>Padre</th><td>{a.padre_id ? <Link to={`/alpacas/${a.padre_id}`}>{a.padre_codigo}</Link> : '—'}</td></tr>
            {a.estado === 'baja' && <tr><th>Baja</th><td>{fmt.fecha(a.fecha_baja)} – {a.motivo_baja}</td></tr>}
          </tbody></table>
        </div>
        <div className="card" style={{ gridColumn: 'span 2' }}>
          <div className="fila entre">
            <h2>Historial integrado</h2>
            <select value={filtroMod} onChange={(e) => setFiltroMod(e.target.value)} aria-label="Filtrar por módulo">
              <option value="">Todos los módulos</option>
              {Object.entries(MODULO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          {hist.cargando && !hist.datos ? <Cargando /> : (
            <ul className="timeline">
              {eventos.map((e, i) => (
                <li key={i} className={e.anulado ? 'anulado' : ''}>
                  <span className="mono">{fmt.fecha(e.fecha)}</span>
                  <span><span className="pill">{MODULO[e.modulo]}</span></span>
                  <span><strong>{e.tipo}</strong> · {e.detalle}{e.responsable && <span className="muted"> · {e.responsable}</span>}{e.anulado && ' (anulado)'}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
      {a.estado === 'activa' && (puede('alpaca.editar') || puede('alpaca.baja') || puede('alpaca.cambiar_codigo')) && (
        <Acciones a={a} onCambio={recargar} />
      )}
    </>
  )
}

function Acciones({ a, onCambio }: { a: AlpacaDetalle; onCambio: () => void }) {
  const { puede } = useAuth()
  const [peso, setPeso] = useState(a.peso_kg ? String(a.peso_kg) : '')
  const [color, setColor] = useState(a.color ?? '')
  const [baja, setBaja] = useState({ fecha_baja: hoy(), motivo: '' })
  const [cod, setCod] = useState({ nuevo_codigo: '', motivo: '' })
  const env = useEnvio()
  return (
    <div className="card">
      <h2>Acciones</h2>
      <div className="grid g3">
        {puede('alpaca.editar') && (
          <form onSubmit={(e) => { e.preventDefault(); env.enviar(() => api(`/alpacas/${a.id}`, { method: 'PATCH', body: { peso_kg: peso ? Number(peso) : null, color: color || null } }).then(onCambio), 'Datos actualizados (queda en auditoría).') }}>
            <h3>Actualizar datos</h3>
            <Campo label="Peso (kg)"><input type="number" step="0.1" min="0.1" max="120" value={peso} onChange={(e) => setPeso(e.target.value)} /></Campo>
            <Campo label="Color"><input value={color} onChange={(e) => setColor(e.target.value)} /></Campo>
            <button style={{ marginTop: 8 }} disabled={env.enviando}>Guardar</button>
          </form>
        )}
        {puede('alpaca.baja') && (
          <form onSubmit={(e) => { e.preventDefault(); if (confirm(`¿Dar de baja a ${a.codigo}?`)) env.enviar(() => api(`/alpacas/${a.id}/baja`, { body: baja }).then(onCambio), 'Baja registrada.') }}>
            <h3>Dar de baja</h3>
            <Campo label="Fecha"><input type="date" max={hoy()} value={baja.fecha_baja} onChange={(e) => setBaja({ ...baja, fecha_baja: e.target.value })} required /></Campo>
            <Campo label="Motivo"><input value={baja.motivo} onChange={(e) => setBaja({ ...baja, motivo: e.target.value })} required minLength={3} /></Campo>
            <button style={{ marginTop: 8 }} className="sec" disabled={env.enviando}>Registrar baja</button>
          </form>
        )}
        {puede('alpaca.cambiar_codigo') && (
          <form onSubmit={(e) => { e.preventDefault(); env.enviar(() => api(`/alpacas/${a.id}/cambiar-codigo`, { body: cod }).then(onCambio), 'Código cambiado mediante procedimiento controlado.') }}>
            <h3>Cambiar código (controlado)</h3>
            <Campo label="Nuevo código"><input value={cod.nuevo_codigo} onChange={(e) => setCod({ ...cod, nuevo_codigo: e.target.value.toUpperCase() })} required /></Campo>
            <Campo label="Motivo (mín. 10 caracteres)"><input value={cod.motivo} onChange={(e) => setCod({ ...cod, motivo: e.target.value })} required minLength={10} /></Campo>
            <button style={{ marginTop: 8 }} className="sec" disabled={env.enviando}>Cambiar código</button>
          </form>
        )}
      </div>
      <Alerta>{env.error}</Alerta>
      <Alerta tipo="ok">{env.ok}</Alerta>
    </div>
  )
}
