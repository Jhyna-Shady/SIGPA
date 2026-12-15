import { Syringe } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, fmt, hoy } from '../api'
import { useAuth } from '../auth'
import AlpacaInput from '../components/AlpacaInput'
import { Alerta, Campo, Cargando, Grupo, Modal, useCarga, useEnvio } from '../components/ui'

interface Ev {
  id: number; alpaca_id: number; alpaca_codigo: string; alpaca_grupo: string; tipo: string; producto: string | null; dosis: string | null
  lote: string | null; responsable: string | null; descripcion: string | null; fecha_evento: string; anulado: boolean
  motivo_anulacion: string | null; registrado_por: number | null; incompleto: boolean; campos_faltantes: string[]
}
interface Pendientes { total: number; por_grupo: Record<string, number>; items: Ev[] }

const TIPOS: Record<string, string> = { vacunacion: 'Vacunación', desparasitacion: 'Desparasitación', tratamiento: 'Tratamiento', diagnostico: 'Diagnóstico', incidencia: 'Incidencia' }
const CAMPO_TXT: Record<string, string> = { producto: 'Vacuna/producto', dosis: 'Dosis', lote: 'Lote', responsable: 'Responsable' }

export default function Sanidad() {
  const { puede, usuario } = useAuth()
  const [sp, setSp] = useSearchParams()
  const vista = sp.get('vista') === 'pendientes' && puede('sanidad.completar') ? 'pendientes' : 'historial'
  const esProductor = usuario?.rol === 'productor'

  return (
    <>
      <span className="nivel"><Syringe size={13} /> Nivel 1 · TPS</span>
      <h1>Sanidad</h1>
      <p className="sub">Registro sanitario trazable. Los eventos no se editan ni se borran: se anulan con motivo y los datos faltantes se completan con sustento.</p>
      {puede('sanidad.registrar') && <FormularioEvento esProductor={esProductor} codigoInicial={sp.get('codigo') ?? ''} nombre={usuario?.nombre ?? ''} />}
      {puede('sanidad.completar') && (
        <div className="tabs" role="tablist">
          <button role="tab" aria-selected={vista === 'historial'} className={vista === 'historial' ? 'on' : ''} onClick={() => setSp({})}>Historial</button>
          <button role="tab" aria-selected={vista === 'pendientes'} className={vista === 'pendientes' ? 'on' : ''} onClick={() => setSp({ vista: 'pendientes' })}>Por completar</button>
        </div>
      )}
      {vista === 'pendientes' ? <ColaPendientes /> : <Historial codigoInicial={sp.get('codigo') ?? ''} />}
    </>
  )
}

function FormularioEvento({ esProductor, codigoInicial, nombre }: { esProductor: boolean; codigoInicial: string; nombre: string }) {
  const vacio = { alpaca_codigo: codigoInicial, tipo: esProductor ? 'incidencia' : 'vacunacion', producto: '', dosis: '', lote: '', responsable: esProductor ? '' : nombre, descripcion: '', fecha_evento: hoy() }
  const [f, setF] = useState(vacio)
  const env = useEnvio()
  const set = (k: string, v: string) => setF({ ...f, [k]: v })
  const faltan = esProductor ? [] : [
    ...(f.tipo === 'vacunacion' && !f.dosis ? ['dosis'] : []), ...(!f.lote ? ['lote'] : []), ...(!f.responsable ? ['responsable'] : []),
  ]

  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    const body = Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v === '' ? null : v]))
    if (await env.enviar(() => api('/sanidad', { body }), `Evento registrado para ${f.alpaca_codigo}. Puede registrar la siguiente alpaca con los mismos datos.`)) {
      // Se conservan vacuna, dosis, lote y responsable para registrar campañas rápidamente.
      setF({ ...f, alpaca_codigo: '', descripcion: '' })
      window.dispatchEvent(new Event('sigpa:sanidad'))
    }
  }

  return (
    <form className="card" onSubmit={guardar}>
      <h2>{esProductor ? 'Reportar una incidencia' : 'Registrar evento sanitario'}</h2>
      {esProductor && <Alerta tipo="info">Describa lo que observó (cojera, diarrea, tos…). El técnico revisará el caso. Vacunas y tratamientos los registra el técnico.</Alerta>}
      <div className="grid g4">
        <AlpacaInput label="Alpaca *" value={f.alpaca_codigo} onChange={(v) => set('alpaca_codigo', v)} required />
        {!esProductor && (
          <Campo label="Tipo *">
            <select value={f.tipo} onChange={(e) => set('tipo', e.target.value)}>
              {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Campo>
        )}
        <Campo label="Fecha del evento *"><input type="date" max={hoy()} value={f.fecha_evento} onChange={(e) => set('fecha_evento', e.target.value)} required /></Campo>
        {!esProductor && <>
          <Campo label={f.tipo === 'vacunacion' ? 'Vacuna *' : 'Producto'}><input value={f.producto} onChange={(e) => set('producto', e.target.value)} required={f.tipo === 'vacunacion'} list="productos" /></Campo>
          <Campo label="Dosis"><input value={f.dosis} onChange={(e) => set('dosis', e.target.value)} placeholder="p. ej. 2 ml" /></Campo>
          <Campo label="Lote"><input value={f.lote} onChange={(e) => set('lote', e.target.value)} placeholder="Del frasco o caja" /></Campo>
          <Campo label="Responsable"><input value={f.responsable} onChange={(e) => set('responsable', e.target.value)} /></Campo>
        </>}
        <Campo label={esProductor ? '¿Qué observó? *' : 'Descripción'} className={esProductor ? 'span2' : ''}>
          <input value={f.descripcion} onChange={(e) => set('descripcion', e.target.value)} required={esProductor} />
        </Campo>
      </div>
      <datalist id="productos"><option>Enterotoxemia</option><option>Ivermectina 1 %</option><option>Clostridiosis</option></datalist>
      {faltan.length > 0 && <p className="small" style={{ color: 'var(--warn-fg, #8a5a00)' }}>Se guardará como <strong>incompleto</strong> (falta {faltan.map((c) => CAMPO_TXT[c].toLowerCase()).join(', ')}). Podrá completarse después, pero baja el indicador de calidad de registros.</p>}
      <Alerta>{env.error}</Alerta>
      <Alerta tipo="ok">{env.ok}</Alerta>
      <button disabled={env.enviando}>{env.enviando ? 'Guardando…' : 'Registrar'}</button>
    </form>
  )
}

function Historial({ codigoInicial }: { codigoInicial: string }) {
  const { puede, usuario } = useAuth()
  const [filtro, setFiltro] = useState({ codigo: codigoInicial, tipo: '' })
  const lista = useCarga(() => api<Ev[]>('/sanidad', { params: { ...filtro, limite: 100 } }), [filtro])
  const [anulando, setAnulando] = useState<Ev | null>(null)
  const esProductor = usuario?.rol === 'productor'
  const puedeAnular = (e: Ev) => puede('sanidad.anular') && (!esProductor || (e.tipo === 'incidencia' && e.registrado_por === usuario?.id))
  useRecarga(lista.recargar)

  return (
    <div className="card">
      <div className="fila" style={{ marginBottom: 12 }}>
        <Campo label="Buscar por código"><input value={filtro.codigo} onChange={(e) => setFiltro({ ...filtro, codigo: e.target.value.toUpperCase() })} placeholder="AASP-…" /></Campo>
        <Campo label="Tipo"><select value={filtro.tipo} onChange={(e) => setFiltro({ ...filtro, tipo: e.target.value })}><option value="">Todos</option>{Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Campo>
        <span className="muted small">Últimos 100 eventos</span>
      </div>
      {lista.cargando && !lista.datos ? <Cargando /> : lista.datos?.length === 0 ? <p className="muted">No hay eventos con esos filtros.</p> : (
        <div className="tabla-scroll"><table>
          <thead><tr><th>Fecha</th><th>Alpaca</th><th>Tipo</th><th>Producto / descripción</th><th>Dosis</th><th>Lote</th><th>Responsable</th><th></th></tr></thead>
          <tbody>
            {lista.datos?.map((e) => (
              <tr key={e.id} className={e.anulado ? 'anulado' : ''} title={e.motivo_anulacion ? `Anulado: ${e.motivo_anulacion}` : ''}>
                <td className="mono">{fmt.fecha(e.fecha_evento)}</td>
                <td><Link to={`/alpacas/${e.alpaca_id}`}>{e.alpaca_codigo}</Link></td>
                <td>{TIPOS[e.tipo]}{e.anulado && <span className="pill err" style={{ marginLeft: 6 }}>anulado</span>}</td>
                <td>{e.producto ?? e.descripcion ?? '—'}</td>
                <td>{e.dosis ?? (e.campos_faltantes.includes('dosis') ? <span className="pill warn">falta</span> : '—')}</td>
                <td>{e.lote ?? <span className="pill warn">falta</span>}</td>
                <td>{e.responsable ?? <span className="pill warn">falta</span>}</td>
                <td>{!e.anulado && puedeAnular(e) && <button className="link" onClick={() => setAnulando(e)}>Anular</button>}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      )}
      {anulando && <ModalAnular ev={anulando} onCerrar={() => setAnulando(null)} onHecho={() => { setAnulando(null); lista.recargar() }} />}
    </div>
  )
}

function ModalAnular({ ev, onCerrar, onHecho }: { ev: Ev; onCerrar: () => void; onHecho: () => void }) {
  const [motivo, setMotivo] = useState('')
  const env = useEnvio()
  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    if (await env.enviar(() => api(`/sanidad/${ev.id}/anular`, { body: { motivo } }), 'Anulado')) onHecho()
  }
  return (
    <Modal titulo="Anular evento sanitario" onCerrar={onCerrar}>
      <form onSubmit={enviar}>
        <p>{TIPOS[ev.tipo]} de <strong>{ev.alpaca_codigo}</strong> del {fmt.fecha(ev.fecha_evento)}{ev.producto ? ` (${ev.producto})` : ''}.</p>
        <p className="muted small">El evento no se borra: queda en el historial marcado como anulado y deja de contar en los indicadores.</p>
        <Campo label="Motivo de la anulación *"><textarea value={motivo} onChange={(e) => setMotivo(e.target.value)} minLength={5} maxLength={200} required autoFocus rows={3} placeholder="p. ej. Registrado en la alpaca equivocada" /></Campo>
        <Alerta>{env.error}</Alerta>
        <div className="fila"><button className="peligro" disabled={env.enviando}>Anular evento</button><button type="button" className="sec" onClick={onCerrar}>Cancelar</button></div>
      </form>
    </Modal>
  )
}

function ColaPendientes() {
  const [grupo, setGrupo] = useState('')
  const cola = useCarga(() => api<Pendientes>('/sanidad/pendientes', { params: { grupo, limite: 15 } }), [grupo])
  const [abierto, setAbierto] = useState<Ev | null>(null)
  const [ok, setOk] = useState('')
  useRecarga(cola.recargar)
  const d = cola.datos

  return (
    <div className="card">
      <h2>Registros por completar</h2>
      <p className="muted small">Eventos vigentes a los que les falta lote, responsable o (en vacunas) producto y dosis. Completarlos mejora el indicador de conformidad y la priorización del DSS. Solo se rellenan campos vacíos; nunca se sobrescribe un dato.</p>
      <Alerta>{cola.error}</Alerta>
      <Alerta tipo="ok">{ok}</Alerta>
      {d && (
        <div className="fila" style={{ margin: '10px 0' }}>
          <button className={grupo === '' ? '' : 'sec'} onClick={() => setGrupo('')}>Todos ({d.por_grupo.A + d.por_grupo.B + d.por_grupo.C})</button>
          {(['A', 'B', 'C'] as const).map((g) => <button key={g} className={grupo === g ? '' : 'sec'} onClick={() => setGrupo(g)}>Grupo {g} ({grupo && grupo !== g ? '·' : d.por_grupo[g]})</button>)}
        </div>
      )}
      {!d ? <Cargando /> : d.total === 0 ? <Alerta tipo="ok">No hay registros pendientes. ¡Todo completo!</Alerta> : (
        <>
          <div className="tabla-scroll"><table>
            <thead><tr><th>Fecha</th><th>Alpaca</th><th>Tipo</th><th>Producto</th><th>Falta</th><th></th></tr></thead>
            <tbody>{d.items.map((e) => (
              <tr key={e.id}>
                <td className="mono">{fmt.fecha(e.fecha_evento)}</td>
                <td><Link to={`/alpacas/${e.alpaca_id}`}>{e.alpaca_codigo}</Link> <Grupo g={e.alpaca_grupo} /></td>
                <td>{TIPOS[e.tipo]}</td><td>{e.producto ?? '—'}</td>
                <td>{e.campos_faltantes.map((c) => <span key={c} className="pill warn" style={{ marginRight: 4 }}>{CAMPO_TXT[c]}</span>)}</td>
                <td><button className="sec" onClick={() => { setOk(''); setAbierto(e) }}>Completar</button></td>
              </tr>
            ))}</tbody>
          </table></div>
          {d.total > d.items.length && <p className="muted small">Mostrando {d.items.length} de {d.total}. Complete estos para ver los siguientes.</p>}
        </>
      )}
      {abierto && <ModalCompletar ev={abierto} onCerrar={() => setAbierto(null)} onHecho={(m) => { setAbierto(null); setOk(m); cola.recargar() }} />}
    </div>
  )
}

function ModalCompletar({ ev, onCerrar, onHecho }: { ev: Ev; onCerrar: () => void; onHecho: (m: string) => void }) {
  const [f, setF] = useState<Record<string, string>>({ sustento: '' })
  const env = useEnvio()
  const enviar = async (e: FormEvent) => {
    e.preventDefault()
    const body = Object.fromEntries(Object.entries(f).filter(([, v]) => v.trim() !== ''))
    if (await env.enviar(() => api(`/sanidad/${ev.id}/completar`, { method: 'PATCH', body }), 'ok'))
      onHecho(`Registro de ${ev.alpaca_codigo} actualizado.`)
  }
  return (
    <Modal titulo={`Completar registro de ${ev.alpaca_codigo}`} onCerrar={onCerrar}>
      <form onSubmit={enviar}>
        <p className="muted small">{TIPOS[ev.tipo]} del {fmt.fecha(ev.fecha_evento)}{ev.producto ? ` · ${ev.producto}` : ''}. Llene lo que sepa; lo que deje vacío seguirá pendiente.</p>
        <div className="grid g2">
          {ev.campos_faltantes.map((c, i) => (
            <Campo key={c} label={CAMPO_TXT[c]}><input value={f[c] ?? ''} onChange={(e) => setF({ ...f, [c]: e.target.value })} autoFocus={i === 0} /></Campo>
          ))}
        </div>
        <Campo label="Sustento *"><input value={f.sustento} onChange={(e) => setF({ ...f, sustento: e.target.value })} minLength={5} maxLength={200} required placeholder="p. ej. Cuaderno de campo del 12/10" /></Campo>
        <p className="muted small">El sustento queda en la auditoría junto con su usuario.</p>
        <Alerta>{env.error}</Alerta>
        <div className="fila"><button disabled={env.enviando}>Guardar</button><button type="button" className="sec" onClick={onCerrar}>Cancelar</button></div>
      </form>
    </Modal>
  )
}

/** Recarga una lista cuando el formulario de la misma página registra un evento. */
function useRecarga(fn: () => void) {
  useEffect(() => {
    window.addEventListener('sigpa:sanidad', fn)
    return () => window.removeEventListener('sigpa:sanidad', fn)
  }, [fn])
}
