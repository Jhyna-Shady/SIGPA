import { Scale } from 'lucide-react'
import { useMemo, useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, fmt, hoy, type Configuracion, type Escenario } from '../api'
import { useAuth } from '../auth'
import { BarrasApiladas, type Segmento } from '../components/charts'
import { Alerta, Ayuda, Campo, Cargando, Estado, Grupo, GRUPO_COLOR, useCarga, useEnvio } from '../components/ui'

const CRITERIOS: Segmento[] = [
  { clave: 'B', etiqueta: 'B · sin registro válido', color: 'var(--series-1)' },
  { clave: 'Q', etiqueta: 'Q · registros incompletos', color: 'var(--series-2)' },
  { clave: 'V', etiqueta: 'V · volumen pendiente', color: 'var(--series-3)' },
]
const pct = (v: number) => `${fmt.num(v * 100, 1)} %`

export default function DSS() {
  const { puede } = useAuth()
  const [sp] = useSearchParams()
  const [tab, setTab] = useState(sp.get('vista') ?? (puede('dss.ejecutar') ? 'analizar' : 'guardados'))
  return (
    <>
      <span className="nivel"><Scale size={13} /> Nivel 3 · DSS</span>
      <h1>Soporte a decisiones (DSS)</h1>
      <p className="sub">¿Qué grupos conviene revisar primero para verificar la documentación sanitaria pendiente con la capacidad de horas disponible?</p>
      <Ayuda titulo="¿Cómo funciona esta herramienta? (explicación sencilla)">
        <ol>
          <li><strong>Usted define cuántas horas tiene</strong> el equipo técnico para revisar documentación (por ejemplo 8 h o 16 h).</li>
          <li><strong>El sistema mira cada grupo</strong> y calcula tres cosas, todas entre 0 y 1:
            <ul>
              <li><strong>B</strong>: qué parte de las alpacas no tiene registro válido de la vacuna.</li>
              <li><strong>Q</strong>: qué parte de los registros sanitarios está incompleta (sin lote, responsable o dosis).</li>
              <li><strong>V</strong>: cuántos casos pendientes tiene el grupo comparado con el que más tiene.</li>
            </ul></li>
          <li><strong>Puntaje</strong> P = 0,5·B + 0,3·Q + 0,2·V (los pesos se pueden cambiar y quedan versionados). Más puntaje = conviene revisar antes.</li>
          <li><strong>Plan factible</strong>: se toman los grupos de mayor puntaje mientras quepan en las horas disponibles.</li>
          <li><strong>Sensibilidad</strong>: se mueven los pesos un poco para ver si el orden cambia. Si no cambia, la recomendación es robusta.</li>
          <li><strong>Usted decide</strong> y escribe la justificación; el sistema solo recomienda.</li>
          <li>Es una priorización de <strong>revisión documental</strong>, no de riesgo clínico: «sin registro de vacunación» no significa «animal no vacunado».</li>
        </ol>
      </Ayuda>
      <div className="tabs">
        {puede('dss.ejecutar') && <button className={tab === 'analizar' ? 'on' : ''} onClick={() => setTab('analizar')}>Analizar escenarios</button>}
        <button className={tab === 'guardados' ? 'on' : ''} onClick={() => setTab('guardados')}>Escenarios guardados</button>
        <button className={tab === 'pesos' ? 'on' : ''} onClick={() => setTab('pesos')}>Pesos (versiones)</button>
        <button className={tab === 'decisiones' ? 'on' : ''} onClick={() => setTab('decisiones')}>Decisiones registradas</button>
      </div>
      {tab === 'analizar' && <Analizar />}
      {tab === 'guardados' && <Guardados />}
      {tab === 'pesos' && <Pesos />}
      {tab === 'decisiones' && <Decisiones />}
    </>
  )
}

// ---------------------------------------------------------------------------------- analizar
function Analizar() {
  const anio = new Date().getFullYear()
  const configs = useCarga(() => api<Configuracion[]>('/dss/configuraciones'), [])
  const [f, setF] = useState({
    nombre: `Verificación ${anio}`, fecha_corte: hoy(), periodo_inicio: `${anio}-01-01`, periodo_fin: `${anio}-12-31`,
    vacuna: 'Enterotoxemia', edad_min_meses: '6', horas_por_pendiente: '0.15', cap1: '8', cap2: '16',
    hA: '', hB: '', hC: '', configuracion_id: '',
  })
  const [res, setRes] = useState<Escenario[]>([])
  const env = useEnvio()
  const set = (k: string, v: string) => setF({ ...f, [k]: v })

  const ejecutar = (e: FormEvent) => {
    e.preventDefault()
    const hpg = Object.fromEntries((['A', 'B', 'C'] as const).filter((g) => f[`h${g}`] !== '').map((g) => [g, Number(f[`h${g}`])]))
    const base = {
      fecha_corte: f.fecha_corte, periodo_inicio: f.periodo_inicio, periodo_fin: f.periodo_fin, vacuna: f.vacuna,
      edad_min_meses: Number(f.edad_min_meses), horas_por_pendiente: Number(f.horas_por_pendiente),
      horas_por_grupo: Object.keys(hpg).length ? hpg : null, configuracion_id: f.configuracion_id ? Number(f.configuracion_id) : null,
    }
    const caps = [f.cap1, f.cap2].filter(Boolean).map(Number)
    env.enviar(async () => {
      const out: Escenario[] = []
      for (const c of caps) out.push(await api<Escenario>('/dss/escenarios', { body: { ...base, nombre: `${f.nombre} · ${c} h`, capacidad_horas: c } }))
      setRes(out)
    }, 'Escenarios calculados y guardados con el mismo corte de datos.')
  }

  return (
    <>
      <form className="card" onSubmit={ejecutar}>
        <h2>1. Definir escenarios</h2>
        <div className="grid g4">
          <Campo label="Nombre"><input value={f.nombre} onChange={(e) => set('nombre', e.target.value)} required minLength={3} /></Campo>
          <Campo label="Fecha de corte de datos"><input type="date" value={f.fecha_corte} onChange={(e) => set('fecha_corte', e.target.value)} required /></Campo>
          <Campo label="Periodo desde"><input type="date" value={f.periodo_inicio} onChange={(e) => set('periodo_inicio', e.target.value)} required /></Campo>
          <Campo label="Periodo hasta"><input type="date" value={f.periodo_fin} onChange={(e) => set('periodo_fin', e.target.value)} required /></Campo>
          <Campo label="Vacuna de referencia"><input value={f.vacuna} onChange={(e) => set('vacuna', e.target.value)} required /></Campo>
          <Campo label="Edad mínima elegible (meses)"><input type="number" min={0} max={240} value={f.edad_min_meses} onChange={(e) => set('edad_min_meses', e.target.value)} /></Campo>
          <Campo label="Horas por pendiente"><input type="number" step="0.01" min="0.01" value={f.horas_por_pendiente} onChange={(e) => set('horas_por_pendiente', e.target.value)} /></Campo>
          <Campo label="Pesos a usar">
            <select value={f.configuracion_id} onChange={(e) => set('configuracion_id', e.target.value)}>
              <option value="">Versión activa</option>
              {configs.datos?.map((c) => <option key={c.id} value={c.id}>v{c.version} · B {pct(c.peso_b)} · Q {pct(c.peso_q)} · V {pct(c.peso_v)}</option>)}
            </select>
          </Campo>
          <Campo label="Capacidad escenario 1 (h)"><input type="number" step="0.5" min="0.5" value={f.cap1} onChange={(e) => set('cap1', e.target.value)} required /></Campo>
          <Campo label="Capacidad escenario 2 (h)"><input type="number" step="0.5" min="0.5" value={f.cap2} onChange={(e) => set('cap2', e.target.value)} /></Campo>
        </div>
        <details style={{ marginTop: 10 }}>
          <summary className="small">Fijar esfuerzo por grupo (opcional; reemplaza pendientes × horas por pendiente)</summary>
          <div className="fila" style={{ marginTop: 8 }}>
            {(['A', 'B', 'C'] as const).map((g) => <Campo key={g} label={`Horas grupo ${g}`}><input type="number" step="0.5" min="0" value={f[`h${g}`]} onChange={(e) => set(`h${g}`, e.target.value)} style={{ width: 100 }} /></Campo>)}
          </div>
        </details>
        <Alerta>{env.error}</Alerta>
        <button style={{ marginTop: 12 }} disabled={env.enviando}>{env.enviando ? 'Calculando…' : 'Ejecutar y comparar'}</button>
      </form>
      {res.length > 0 && <Resultados escenarios={res} />}
    </>
  )
}

export function Resultados({ escenarios }: { escenarios: Escenario[] }) {
  const { puede } = useAuth()
  const e0 = escenarios[0]
  return (
    <>
      <div className="card">
        <h2>2. Puntaje multicriterio y contribución de cada criterio</h2>
        <p className="muted small">
          P = {fmt.num(e0.pesos.B)}·B + {fmt.num(e0.pesos.Q)}·Q + {fmt.num(e0.pesos.V)}·V (pesos versión {e0.pesos.version}) · corte {fmt.fecha(e0.fecha_corte)} · periodo {fmt.fecha(e0.periodo_inicio)}–{fmt.fecha(e0.periodo_fin)} · vacuna {e0.vacuna}
        </p>
        <div className="grid g2">
          <BarrasApiladas segmentos={CRITERIOS} filas={[...e0.alternativas].sort((a, b) => (a.posicion ?? 9) - (b.posicion ?? 9)).map((a) => ({
            etiqueta: `Grupo ${a.grupo}`, valores: a.contribuciones, total: a.puntaje, nota: 'Datos insuficientes: requiere verificación',
          }))} />
          <div className="tabla-scroll"><table>
            <thead><tr><th>Grupo</th><th className="num">Elegibles</th><th className="num">Sin registro</th><th className="num">Incompletos / evaluados</th><th className="num">Pendientes</th><th className="num">B</th><th className="num">Q</th><th className="num">V</th></tr></thead>
            <tbody>{e0.alternativas.map((a) => (
              <tr key={a.grupo}><td><Grupo g={a.grupo} /></td><td className="num">{a.elegibles}</td><td className="num">{a.sin_registro}</td>
                <td className="num">{a.registros_incompletos} / {a.registros_evaluados}</td><td className="num">{a.pendientes}</td>
                <td className="num">{fmt.num(a.b, 4)}</td><td className="num">{fmt.num(a.q, 4)}</td><td className="num">{fmt.num(a.v, 4)}</td></tr>
            ))}</tbody>
          </table></div>
        </div>
      </div>
      <div className={`grid ${escenarios.length > 1 ? 'g2' : ''}`}>
        {escenarios.map((e) => <TarjetaEscenario key={e.id} e={e} />)}
      </div>
      <Sensibilidad e={e0} />
      {puede('dss.decidir') && <FormDecision escenarios={escenarios} />}
    </>
  )
}

function TarjetaEscenario({ e }: { e: Escenario }) {
  const r = e.resumen
  const ranking = [...e.alternativas].sort((a, b) => (a.posicion ?? 9) - (b.posicion ?? 9))
  return (
    <div className="card">
      <h2>{e.nombre} <span className="muted small">#{e.id}</span></h2>
      <div style={{ marginBottom: 8 }}>
        <strong>Plan factible: </strong>{r.plan.length ? r.plan.map((g, i) => <span key={g} className="plan-chip">{i + 1}. Grupo {g}</span>) : <span className="pill warn">Ningún grupo cabe en la capacidad</span>}
      </div>
      <div className="barra-cap" role="img" aria-label={`${r.horas_usadas} de ${e.capacidad_horas} horas usadas`}>
        {ranking.filter((a) => a.en_plan).map((a) => <span key={a.grupo} title={`Grupo ${a.grupo}: ${a.esfuerzo_horas} h`} style={{ width: `${(a.esfuerzo_horas / e.capacidad_horas) * 100}%`, background: GRUPO_COLOR[a.grupo] }} />)}
      </div>
      <p className="small mono">{fmt.num(r.horas_usadas)} h usadas de {fmt.num(e.capacidad_horas)} h · {fmt.num(r.horas_restantes)} h libres</p>
      {r.grupos_no_cubiertos.length > 0 && <Alerta tipo="warn">Necesidades no cubiertas: grupos {r.grupos_no_cubiertos.join(', ')} · {r.pendientes_no_cubiertos} pendientes · {fmt.num(r.horas_no_cubiertas)} h</Alerta>}
      <table>
        <thead><tr><th>#</th><th>Grupo</th><th className="num">Puntaje</th><th className="num">Esfuerzo</th><th>Estado</th><th>Observación</th></tr></thead>
        <tbody>{ranking.map((a) => (
          <tr key={a.grupo}>
            <td>{a.posicion ?? '—'}</td><td><Grupo g={a.grupo} /></td><td className="num">{fmt.num(a.puntaje, 4)}</td><td className="num">{fmt.num(a.esfuerzo_horas)} h</td>
            <td>{a.estado !== 'ok' ? <Estado estado={a.estado} /> : a.en_plan ? <span className="pill ok">En el plan</span> : <span className="pill">Fuera</span>}</td>
            <td className="small">{a.advertencias?.join(' ') || '—'}</td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  )
}

interface ResSens {
  base: { pesos: Record<string, number>; ranking: string[]; plan: string[] }
  variantes: { etiqueta: string; pesos: Record<string, number>; ranking: string[]; plan: string[]; puntajes: Record<string, number | null>; cambia_ranking: boolean; cambia_plan: boolean }[]
  ranking_estable: boolean
}

function Sensibilidad({ e }: { e: Escenario }) {
  const [delta, setDelta] = useState('0.2')
  const [p, setP] = useState({ b: '', q: '', v: '' })
  const [res, setRes] = useState<ResSens | null>(null)
  const env = useEnvio()
  const correr = (custom: boolean) => env.enviar(async () => {
    const body = custom ? { pesos: [{ peso_b: Number(p.b) / 100, peso_q: Number(p.q) / 100, peso_v: Number(p.v) / 100 }] } : { delta: Number(delta) }
    setRes(await api<ResSens>(`/dss/escenarios/${e.id}/sensibilidad`, { body }))
  }, '')
  const suma = Number(p.b || 0) + Number(p.q || 0) + Number(p.v || 0)
  return (
    <div className="card">
      <h2>3. Análisis de sensibilidad <span className="muted small">(sobre «{e.nombre}», mismo corte de datos)</span></h2>
      <div className="fila">
        <Campo label="Variación de cada peso"><select value={delta} onChange={(ev) => setDelta(ev.target.value)}><option value="0.1">± 10 pp</option><option value="0.2">± 20 pp</option><option value="0.3">± 30 pp</option></select></Campo>
        <button type="button" className="sec" onClick={() => correr(false)} disabled={env.enviando}>Probar variaciones automáticas</button>
        <span className="muted">o pesos propios (%):</span>
        {(['b', 'q', 'v'] as const).map((k) => <Campo key={k} label={k.toUpperCase()}><input type="number" min={0} max={100} value={p[k]} onChange={(ev) => setP({ ...p, [k]: ev.target.value })} style={{ width: 70 }} /></Campo>)}
        <button type="button" className="sec" onClick={() => correr(true)} disabled={env.enviando || Math.abs(suma - 100) > 1e-6}>Probar ({fmt.num(suma)} %)</button>
      </div>
      <Alerta>{env.error}</Alerta>
      {res && (
        <>
          <Alerta tipo={res.ranking_estable ? 'ok' : 'warn'}>
            {res.ranking_estable ? 'El ranking se mantiene en todas las variaciones probadas: resultado robusto.' : 'El ranking cambia en al menos una variación: la priorización es sensible a los pesos; justifique la elección.'}
          </Alerta>
          <div className="tabla-scroll"><table>
            <thead><tr><th>Variante</th><th className="num">B</th><th className="num">Q</th><th className="num">V</th><th>Ranking</th><th>Plan</th><th>Puntajes A / B / C</th></tr></thead>
            <tbody>
              <tr><td><strong>Base</strong></td><td className="num">{pct(res.base.pesos.B)}</td><td className="num">{pct(res.base.pesos.Q)}</td><td className="num">{pct(res.base.pesos.V)}</td><td>{res.base.ranking.join(' › ')}</td><td>{res.base.plan.join(', ') || '—'}</td><td></td></tr>
              {res.variantes.map((v) => (
                <tr key={v.etiqueta}><td>{v.etiqueta}</td><td className="num">{pct(v.pesos.B)}</td><td className="num">{pct(v.pesos.Q)}</td><td className="num">{pct(v.pesos.V)}</td>
                  <td>{v.ranking.join(' › ')} {v.cambia_ranking && <span className="pill warn">cambia</span>}</td>
                  <td>{v.plan.join(', ') || '—'} {v.cambia_plan && <span className="pill warn">cambia</span>}</td>
                  <td className="mono small">{['A', 'B', 'C'].map((g) => fmt.num(v.puntajes[g], 3)).join(' / ')}</td></tr>
              ))}
            </tbody>
          </table></div>
        </>
      )}
    </div>
  )
}

function FormDecision({ escenarios }: { escenarios: Escenario[] }) {
  const [escId, setEscId] = useState(escenarios[escenarios.length - 1].id)
  const e = escenarios.find((x) => x.id === escId)!
  const [grupos, setGrupos] = useState<string[]>(e.resumen.plan)
  const [just, setJust] = useState('')
  const [verif, setVerif] = useState(false)
  const env = useEnvio()
  const horas = useMemo(() => grupos.reduce((s, g) => s + (e.alternativas.find((a) => a.grupo === g)?.esfuerzo_horas ?? 0), 0), [grupos, e])
  const hayAdvertencia = e.resumen.grupos_datos_insuficientes.length > 0 || e.alternativas.some((a) => grupos.includes(a.grupo) && a.advertencias?.some((x) => x.includes('pequeña')))
  const cambiarEsc = (id: number) => { setEscId(id); setGrupos(escenarios.find((x) => x.id === id)!.resumen.plan) }
  const toggle = (g: string) => setGrupos(grupos.includes(g) ? grupos.filter((x) => x !== g) : [...grupos, g])
  const guardar = (ev: FormEvent) => {
    ev.preventDefault()
    env.enviar(() => api('/dss/decisiones', { body: { escenario_id: e.id, grupos, justificacion: just, verificacion_confirmada: verif } }),
      'Decisión registrada con usuario, fecha, escenario y versión de pesos.')
  }
  return (
    <form className="card" onSubmit={guardar}>
      <h2>4. Registrar la decisión</h2>
      <div className="fila">
        <Campo label="Escenario"><select value={escId} onChange={(ev) => cambiarEsc(Number(ev.target.value))}>{escenarios.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}</select></Campo>
        <fieldset className="fila" style={{ border: 'none', padding: 0, margin: 0 }}>
          <legend className="muted small">Grupos a revisar (en orden de selección)</legend>
          {e.alternativas.map((a) => <label key={a.grupo} className="campo check"><input type="checkbox" checked={grupos.includes(a.grupo)} onChange={() => toggle(a.grupo)} /> {a.grupo} ({fmt.num(a.esfuerzo_horas)} h)</label>)}
        </fieldset>
        <span className={`pill ${horas > e.capacidad_horas ? 'err' : 'ok'}`}>{fmt.num(horas)} h de {fmt.num(e.capacidad_horas)} h</span>
      </div>
      <Campo label="Justificación (mín. 15 caracteres) *"><textarea value={just} onChange={(ev) => setJust(ev.target.value)} required minLength={15} /></Campo>
      {hayAdvertencia && (
        <label className="campo check" style={{ marginTop: 8 }}><input type="checkbox" checked={verif} onChange={(ev) => setVerif(ev.target.checked)} /> Confirmo que el técnico verificará la información insuficiente antes de actuar.</label>
      )}
      <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
      <button style={{ marginTop: 10 }} disabled={env.enviando || grupos.length === 0 || horas > e.capacidad_horas}>Guardar decisión</button>
    </form>
  )
}

// ---------------------------------------------------------------------------------- guardados / pesos / decisiones
function Guardados() {
  const lista = useCarga(() => api<Escenario[]>('/dss/escenarios'), [])
  const [sel, setSel] = useState<number[]>([])
  if (lista.cargando && !lista.datos) return <Cargando />
  const elegidos = (lista.datos ?? []).filter((e) => sel.includes(e.id))
  const toggle = (id: number) => setSel(sel.includes(id) ? sel.filter((x) => x !== id) : [...sel, id].slice(-2))
  return (
    <>
      <div className="card">
        <h2>Escenarios guardados</h2>
        <p className="muted small">Seleccione uno o dos escenarios para ver o comparar sus resultados.</p>
        <div className="tabla-scroll"><table>
          <thead><tr><th></th><th>#</th><th>Nombre</th><th>Corte</th><th className="num">Capacidad</th><th>Pesos</th><th>Plan</th><th>Creado</th></tr></thead>
          <tbody>{lista.datos?.map((e) => (
            <tr key={e.id} className="clic" onClick={() => toggle(e.id)}>
              <td><input type="checkbox" readOnly checked={sel.includes(e.id)} aria-label={`Seleccionar ${e.nombre}`} /></td>
              <td>{e.id}</td><td>{e.nombre}</td><td>{fmt.fecha(e.fecha_corte)}</td><td className="num">{fmt.num(e.capacidad_horas)} h</td>
              <td>v{e.pesos.version}</td><td>{e.resumen.plan.join(', ') || '—'}</td><td className="small">{fmt.fechaHora(e.creado_en)}</td>
            </tr>))}
            {lista.datos?.length === 0 && <tr><td colSpan={8} className="muted">Aún no hay escenarios.</td></tr>}
          </tbody>
        </table></div>
      </div>
      {elegidos.length > 0 && <Resultados key={sel.join('-')} escenarios={elegidos} />}
    </>
  )
}

function Pesos() {
  const { puede } = useAuth()
  const lista = useCarga(() => api<Configuracion[]>('/dss/configuraciones'), [])
  const [p, setP] = useState({ b: '50', q: '30', v: '20', nota: '' })
  const env = useEnvio()
  const suma = Number(p.b || 0) + Number(p.q || 0) + Number(p.v || 0)
  const crear = async (e: FormEvent) => {
    e.preventDefault()
    if (await env.enviar(() => api('/dss/configuraciones', { body: { peso_b: Number(p.b) / 100, peso_q: Number(p.q) / 100, peso_v: Number(p.v) / 100, nota: p.nota || null } }), 'Nueva versión de pesos creada y activada.')) lista.recargar()
  }
  const activar = (c: Configuracion) => env.enviar(() => api(`/dss/configuraciones/${c.id}/activar`, { method: 'POST' }).then(lista.recargar), `Versión ${c.version} activada.`)
  return (
    <div className="grid g2">
      <div className="card">
        <h2>Versiones de pesos</h2>
        <table>
          <thead><tr><th>Versión</th><th className="num">B</th><th className="num">Q</th><th className="num">V</th><th>Nota</th><th></th></tr></thead>
          <tbody>{lista.datos?.map((c) => (
            <tr key={c.id}><td>v{c.version}</td><td className="num">{pct(c.peso_b)}</td><td className="num">{pct(c.peso_q)}</td><td className="num">{pct(c.peso_v)}</td><td className="small">{c.nota ?? '—'}<div className="muted">{fmt.fechaHora(c.creado_en)}</div></td>
              <td>{c.activa ? <span className="pill ok">Activa</span> : puede('dss.configurar') && <button className="link" onClick={() => activar(c)}>Activar</button>}</td></tr>
          ))}</tbody>
        </table>
      </div>
      {puede('dss.configurar') && (
        <form className="card" onSubmit={crear}>
          <h2>Nueva versión</h2>
          <p className="muted small">Los pesos deben sumar 100 %. Cada versión queda registrada y los escenarios guardan la versión usada.</p>
          <div className="fila">
            <Campo label="B – sin registro (%)"><input type="number" min={0} max={100} step="any" value={p.b} onChange={(e) => setP({ ...p, b: e.target.value })} /></Campo>
            <Campo label="Q – incompletos (%)"><input type="number" min={0} max={100} step="any" value={p.q} onChange={(e) => setP({ ...p, q: e.target.value })} /></Campo>
            <Campo label="V – volumen (%)"><input type="number" min={0} max={100} step="any" value={p.v} onChange={(e) => setP({ ...p, v: e.target.value })} /></Campo>
          </div>
          <Campo label="Nota / motivo"><input value={p.nota} onChange={(e) => setP({ ...p, nota: e.target.value })} /></Campo>
          <p className={`small ${Math.abs(suma - 100) > 1e-6 ? '' : 'muted'}`} style={{ color: Math.abs(suma - 100) > 1e-6 ? 'var(--err)' : undefined }}>Suma: {fmt.num(suma)} %</p>
          <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
          <button disabled={env.enviando}>Crear y activar</button>
        </form>
      )}
    </div>
  )
}

interface Dec { id: number; escenario: string; escenario_id: number; grupos: string[]; horas_comprometidas: number; capacidad_horas: number; justificacion: string; con_advertencia: boolean; verificacion_confirmada: boolean; usuario: string; fecha: string; version_pesos: number }

function Decisiones() {
  const lista = useCarga(() => api<Dec[]>('/dss/decisiones'), [])
  if (lista.cargando && !lista.datos) return <Cargando />
  return (
    <div className="card">
      <h2>Decisiones registradas</h2>
      <div className="tabla-scroll"><table>
        <thead><tr><th>Fecha</th><th>Responsable</th><th>Escenario</th><th>Grupos</th><th className="num">Horas</th><th>Pesos</th><th>Justificación</th><th>Verificación</th></tr></thead>
        <tbody>{lista.datos?.map((d) => (
          <tr key={d.id}><td className="small">{fmt.fechaHora(d.fecha)}</td><td>{d.usuario}</td><td>{d.escenario} <span className="muted">#{d.escenario_id}</span></td>
            <td>{d.grupos.join(' › ')}</td><td className="num">{fmt.num(d.horas_comprometidas)} / {fmt.num(d.capacidad_horas)}</td><td>v{d.version_pesos}</td>
            <td className="small">{d.justificacion}</td><td>{d.con_advertencia ? <span className="pill warn">Con advertencia · confirmada</span> : <span className="pill ok">Sin advertencias</span>}</td></tr>
        ))}
          {lista.datos?.length === 0 && <tr><td colSpan={8} className="muted">Sin decisiones registradas.</td></tr>}
        </tbody>
      </table></div>
    </div>
  )
}
