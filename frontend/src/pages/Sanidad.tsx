import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, fmt, hoy } from '../api'
import { useAuth } from '../auth'
import { Alerta, Campo, Cargando, useCarga, useEnvio } from '../components/ui'

interface Ev {
  id: number; alpaca_id: number; alpaca_codigo: string; tipo: string; producto: string | null; dosis: string | null
  lote: string | null; responsable: string | null; descripcion: string | null; fecha_evento: string; anulado: boolean
  motivo_anulacion: string | null; registrado_por: number | null
}

const TIPOS: Record<string, string> = { vacunacion: 'Vacunación', desparasitacion: 'Desparasitación', tratamiento: 'Tratamiento', diagnostico: 'Diagnóstico', incidencia: 'Incidencia' }

export default function Sanidad() {
  const { puede, usuario } = useAuth()
  const [sp] = useSearchParams()
  const [filtro, setFiltro] = useState({ codigo: sp.get('codigo') ?? '', tipo: '' })
  const lista = useCarga(() => api<Ev[]>('/sanidad', { params: { ...filtro, limite: 100 } }), [filtro])
  const esProductor = usuario?.rol === 'productor'
  const puedeAnular = (e: Ev) => puede('sanidad.anular') && (!esProductor || (e.tipo === 'incidencia' && e.registrado_por === usuario?.id))
  const vacio = { alpaca_codigo: sp.get('codigo') ?? '', tipo: esProductor ? 'incidencia' : 'vacunacion', producto: '', dosis: '', lote: '', responsable: esProductor ? '' : usuario?.nombre ?? '', descripcion: '', fecha_evento: hoy() }
  const [f, setF] = useState(vacio)
  const env = useEnvio()
  const set = (k: string, v: string) => setF({ ...f, [k]: v })

  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    const body = Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v === '' ? null : v]))
    if (await env.enviar(() => api('/sanidad', { body }), `Evento registrado para ${f.alpaca_codigo}.`)) {
      setF({ ...vacio, alpaca_codigo: f.alpaca_codigo, tipo: f.tipo, producto: f.producto, dosis: f.dosis, lote: f.lote })
      lista.recargar()
    }
  }
  const anular = (ev: Ev) => {
    const motivo = prompt(`Motivo de anulación del evento #${ev.id} (${ev.alpaca_codigo}):`)
    if (!motivo) return
    env.enviar(() => api(`/sanidad/${ev.id}/anular`, { body: { motivo } }).then(lista.recargar), 'Evento anulado; permanece en el historial.')
  }

  return (
    <>
      <h1>Sanidad</h1>
      <p className="sub">Registro sanitario trazable. Los eventos no se editan: se anulan con motivo y quedan en el historial.</p>
      {puede('sanidad.registrar') && (
        <form className="card" onSubmit={guardar}>
          <h2>Registrar evento sanitario</h2>
          {esProductor && <Alerta tipo="info">Como productor puede registrar incidencias. Vacunas, tratamientos y diagnósticos los registra el técnico.</Alerta>}
          <div className="grid g4">
            <Campo label="Código de alpaca *"><input value={f.alpaca_codigo} onChange={(e) => set('alpaca_codigo', e.target.value.toUpperCase())} required /></Campo>
            <Campo label="Tipo *">
              <select value={f.tipo} onChange={(e) => set('tipo', e.target.value)}>
                {Object.entries(TIPOS).filter(([k]) => !esProductor || k === 'incidencia').map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </Campo>
            <Campo label="Fecha del evento *"><input type="date" max={hoy()} value={f.fecha_evento} onChange={(e) => set('fecha_evento', e.target.value)} required /></Campo>
            <Campo label={f.tipo === 'vacunacion' ? 'Vacuna *' : 'Producto'}><input value={f.producto} onChange={(e) => set('producto', e.target.value)} required={f.tipo === 'vacunacion'} list="productos" /></Campo>
            <Campo label="Dosis"><input value={f.dosis} onChange={(e) => set('dosis', e.target.value)} /></Campo>
            <Campo label="Lote"><input value={f.lote} onChange={(e) => set('lote', e.target.value)} /></Campo>
            <Campo label="Responsable"><input value={f.responsable} onChange={(e) => set('responsable', e.target.value)} /></Campo>
            <Campo label="Descripción"><input value={f.descripcion} onChange={(e) => set('descripcion', e.target.value)} /></Campo>
          </div>
          <datalist id="productos"><option>Enterotoxemia</option><option>Ivermectina 1 %</option><option>Clostridiosis</option></datalist>
          <p className="muted small">Lote y responsable se recomiendan: su ausencia reduce el indicador de conformidad de registros.</p>
          <Alerta>{env.error}</Alerta>
          <Alerta tipo="ok">{env.ok}</Alerta>
          <button disabled={env.enviando}>Registrar</button>
        </form>
      )}
      <div className="card">
        <div className="fila" style={{ marginBottom: 12 }}>
          <Campo label="Código"><input value={filtro.codigo} onChange={(e) => setFiltro({ ...filtro, codigo: e.target.value.toUpperCase() })} /></Campo>
          <Campo label="Tipo"><select value={filtro.tipo} onChange={(e) => setFiltro({ ...filtro, tipo: e.target.value })}><option value="">Todos</option>{Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Campo>
          <span className="muted small">Últimos 100 eventos</span>
        </div>
        {lista.cargando && !lista.datos ? <Cargando /> : (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Fecha</th><th>Alpaca</th><th>Tipo</th><th>Producto / descripción</th><th>Dosis</th><th>Lote</th><th>Responsable</th><th></th></tr></thead>
            <tbody>
              {lista.datos?.map((e) => (
                <tr key={e.id} className={e.anulado ? 'anulado' : ''} title={e.motivo_anulacion ?? ''}>
                  <td className="mono">{fmt.fecha(e.fecha_evento)}</td>
                  <td><Link to={`/alpacas/${e.alpaca_id}`}>{e.alpaca_codigo}</Link></td>
                  <td>{TIPOS[e.tipo]}</td><td>{e.producto ?? e.descripcion ?? '—'}</td><td>{e.dosis ?? '—'}</td>
                  <td>{e.lote ?? <span className="pill warn">falta</span>}</td>
                  <td>{e.responsable ?? <span className="pill warn">falta</span>}</td>
                  <td>{!e.anulado && puedeAnular(e) && <button className="link" onClick={() => anular(e)}>Anular</button>}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        )}
      </div>
    </>
  )
}
