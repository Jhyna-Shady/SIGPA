import { Link } from 'react-router-dom'
import {
  ArrowRight, Baby, ChartColumn, ClipboardCheck, FileCheck, Gauge, HeartPulse, Layers, Lock, PawPrint,
  Scale, Scissors, ShieldCheck, Syringe, TriangleAlert, Users, type LucideIcon,
} from 'lucide-react'
import { api, fmt, hoy, type Kpi } from '../api'
import { ROL_TXT } from '../roles'
import { useAuth } from '../auth'
import KpiCard, { ORDEN_KPI, type ClaveKpi } from '../components/KpiCard'
import { Cargando, Grupo, useCarga } from '../components/ui'

interface Resumen {
  rol: string
  hato?: { total: number; por_grupo: Record<string, { M: number; H: number }> }
  empadres_sin_diagnostico?: number
  ultimos_sanitarios?: { id: number; alpaca_id: number; alpaca: string; tipo: string; fecha: string; incompleto: boolean }[]
  esquilas_anio?: number
  pendientes_sanitarios?: number
  ultima_decision?: { fecha: string; grupos: string[]; usuario: string; justificacion: string; horas: number } | null
  denegados_24h?: number
  usuarios_activos?: number
}
type Kpis = { kpis: Record<ClaveKpi, Kpi> }

const TIPO_TXT: Record<string, string> = { vacunacion: 'Vacunación', desparasitacion: 'Desparasitación', tratamiento: 'Tratamiento', diagnostico: 'Diagnóstico', incidencia: 'Incidencia' }

const INTRO: Record<string, string> = {
  productor: 'Aquí ve su hato y registra lo que pasa con sus alpacas.',
  tecnico: 'Revise los registros sanitarios por completar y registre las atenciones.',
  administrador: 'Supervise los indicadores y priorice las revisiones con el DSS.',
  directivo: 'Consulte los indicadores consolidados y las decisiones tomadas.',
  sistemas: 'Gestione las cuentas, revise la auditoría y prepare la demostración.',
}

export default function Inicio() {
  const { usuario, puede } = useAuth()
  const { datos: d } = useCarga(() => api<Resumen>('/inicio'), [])
  const anio = new Date().getFullYear()
  const corte = hoy()
  const corteAnt = `${anio - 1}${corte.slice(4)}`
  const verKpi = puede('reportes.ver')
  const kpis = useCarga(() => (verKpi ? Promise.all([
    api<Kpis>('/reportes/kpis', { params: { inicio: `${anio}-01-01`, fin: corte } }),
    api<Kpis>('/reportes/kpis', { params: { inicio: `${anio - 1}-01-01`, fin: corteAnt } }),
  ]) : Promise.resolve(null)), [verKpi])
  if (!usuario) return null

  type Tarea = { to: string; t: string; n?: number | string; d: string; tono?: 'alerta-t' | 'ok-t'; Icono: LucideIcon }
  const tareas: Tarea[] = []
  if (d?.pendientes_sanitarios !== undefined)
    tareas.push({ to: '/sanidad?vista=pendientes', t: 'Registros por completar', n: d.pendientes_sanitarios, d: 'Eventos sanitarios sin lote, responsable o dosis', tono: d.pendientes_sanitarios ? 'alerta-t' : 'ok-t', Icono: ClipboardCheck })
  if (d?.empadres_sin_diagnostico !== undefined && puede('reproduccion.registrar'))
    tareas.push({ to: '/reproduccion', t: 'Empadres sin diagnóstico', n: d.empadres_sin_diagnostico, d: 'Con más de 30 días; registre si hay preñez', tono: d.empadres_sin_diagnostico ? 'alerta-t' : 'ok-t', Icono: HeartPulse })
  if (puede('sanidad.registrar')) tareas.push({ to: '/sanidad', t: usuario.rol === 'productor' ? 'Reportar una incidencia' : 'Registrar evento sanitario', d: usuario.rol === 'productor' ? 'Cojera, diarrea u otra observación' : 'Vacunas, tratamientos, diagnósticos', Icono: Syringe })
  if (puede('reproduccion.registrar')) tareas.push({ to: '/reproduccion', t: 'Registrar empadre o parto', d: 'La cría puede quedar registrada al instante', Icono: Baby })
  if (puede('produccion.registrar')) tareas.push({ to: '/produccion', t: 'Registrar esquila', n: d?.esquilas_anio, d: `Esquilas registradas en ${anio}`, Icono: Scissors })
  if (puede('alpaca.crear')) tareas.push({ to: '/alpacas?nueva=1', t: 'Registrar alpaca', d: 'Alta con código único', Icono: PawPrint })
  if (puede('dss.ejecutar')) tareas.push({ to: '/dss', t: 'Priorizar revisiones', d: 'Comparar capacidades y registrar la decisión', Icono: Scale })
  else if (puede('dss.ver')) tareas.push({ to: '/dss?vista=decisiones', t: 'Decisiones tomadas', d: 'Historial del DSS', Icono: Scale })
  if (d?.usuarios_activos !== undefined) tareas.push({ to: '/admin', t: 'Cuentas activas', n: d.usuarios_activos, d: 'Gestionar usuarios y contraseñas', Icono: Users })
  if (d?.denegados_24h !== undefined) tareas.push({ to: '/admin?vista=auditoria', t: 'Accesos denegados (24 h)', n: d.denegados_24h, d: 'Intentos sin permiso registrados', tono: d.denegados_24h ? 'alerta-t' : 'ok-t', Icono: ShieldCheck })

  const [actual, previo] = kpis.datos ?? []

  return (
    <>
      <section className="portada">
        <div>
          <h1>Hola, {usuario.nombre.split(' ')[0]}</h1>
          <p>{ROL_TXT[usuario.rol]} · {INTRO[usuario.rol]}</p>
        </div>
        <div className="fecha">Fecha de corte<strong>{fmt.fecha(corte)}</strong>{d?.hato && <span>{d.hato.total} alpacas activas {usuario.rol === 'productor' ? 'en su hato' : 'en la AASP'}</span>}</div>
      </section>

      {verKpi && (
        <>
          <div className="seccion-t"><Gauge size={16} /> Indicadores clave (KPI) · 1 de enero a hoy<Link to="/reportes">Ver tablero completo <ArrowRight size={14} style={{ verticalAlign: -2 }} /></Link></div>
          <Alertas k={actual?.kpis} />
          {!actual ? <Cargando /> : (
            <div className="grid g4" style={{ marginBottom: 24 }}>
              {ORDEN_KPI.map((c) => <KpiCard key={c} clave={c} k={actual.kpis[c]} anterior={previo?.kpis[c]} etiquetaAnterior={String(anio - 1)} ficha={false} />)}
            </div>
          )}
        </>
      )}

      <div className="seccion-t"><ClipboardCheck size={16} /> Qué puede hacer ahora</div>
      {!d ? <Cargando /> : (
        <div className="tareas" style={{ marginBottom: 24 }}>
          {tareas.map((x) => (
            <Link key={x.t} to={x.to} className={`tarea ${x.tono ?? ''}`}>
              <span className="ico"><x.Icono size={18} aria-hidden /></span>
              {x.n !== undefined && <div className="n">{x.n}</div>}
              <strong>{x.t}</strong>
              <div className="muted small">{x.d}</div>
            </Link>
          ))}
        </div>
      )}

      <div className="grid g2">
        <PuntosClave />
        <div>
          {d?.hato && (
            <div className="card">
              <h2>{usuario.rol === 'productor' ? 'Mi hato' : 'Hato de la asociación'} <span className="muted small">({d.hato.total} activas)</span></h2>
              <table><thead><tr><th>Grupo</th><th className="num">Hembras</th><th className="num">Machos</th><th className="num">Total</th></tr></thead>
                <tbody>{(['A', 'B', 'C'] as const).filter((g) => d.hato!.por_grupo[g].H + d.hato!.por_grupo[g].M > 0).map((g) => (
                  <tr key={g}><td><Grupo g={g} /></td><td className="num">{d.hato!.por_grupo[g].H}</td><td className="num">{d.hato!.por_grupo[g].M}</td><td className="num"><strong>{d.hato!.por_grupo[g].H + d.hato!.por_grupo[g].M}</strong></td></tr>
                ))}</tbody></table>
            </div>
          )}
          {d?.ultima_decision !== undefined && (
            <div className="card">
              <h2>Última decisión de priorización</h2>
              {d.ultima_decision ? (
                <>
                  <p style={{ margin: '0 0 6px' }}>{d.ultima_decision.grupos.map((g, i) => <span key={g} className="plan-chip">{i + 1}. Grupo {g}</span>)} <span className="muted small">{fmt.num(d.ultima_decision.horas)} h</span></p>
                  <p className="muted small" style={{ margin: '4px 0' }}>{d.ultima_decision.usuario} · {fmt.fechaHora(d.ultima_decision.fecha)}</p>
                  <p className="small" style={{ margin: 0 }}>«{d.ultima_decision.justificacion}»</p>
                </>
              ) : <p className="muted" style={{ margin: 0 }}>Todavía no se ha registrado ninguna decisión.</p>}
            </div>
          )}
          {d?.ultimos_sanitarios && (
            <div className="card">
              <h2>Últimos registros sanitarios</h2>
              {d.ultimos_sanitarios.length === 0 ? <p className="muted">Aún no hay registros.</p> : (
                <ul className="timeline">{d.ultimos_sanitarios.map((e) => (
                  <li key={e.id}><span className="mono">{fmt.fecha(e.fecha)}</span><Link to={`/alpacas/${e.alpaca_id}`}>{e.alpaca}</Link>
                    <span>{TIPO_TXT[e.tipo] ?? e.tipo} {e.incompleto && <span className="pill warn">incompleto</span>}</span></li>
                ))}</ul>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  )
}

/** Señala en lenguaje sencillo los indicadores que merecen atención. */
function Alertas({ k }: { k?: Record<ClaveKpi, Kpi> }) {
  if (!k) return null
  const avisos: string[] = []
  for (const c of ORDEN_KPI) if (k[c].valor === null) avisos.push(`${k[c].nombre}: no calculable en el periodo (${k[c].mensaje ?? 'sin datos'}).`)
  const conf = k.conformidad_registros.valor
  if (conf !== null && conf < 90) avisos.push(`Calidad del registro en ${fmt.num(conf, 1)} %: hay registros sanitarios incompletos que conviene completar.`)
  if (!avisos.length) return null
  return <div className="alerta warn" style={{ display: 'flex', gap: 8 }}><TriangleAlert size={16} style={{ flex: 'none', marginTop: 2 }} /><div>{avisos.map((a) => <div key={a}>{a}</div>)}</div></div>
}

function PuntosClave() {
  const puntos: { Icono: LucideIcon; t: string; d: string }[] = [
    { Icono: Layers, t: 'Tres niveles integrados', d: 'Lo que se registra a diario (TPS) alimenta los indicadores (MIS) y estos la priorización (DSS).' },
    { Icono: ChartColumn, t: '4 indicadores con fórmula declarada', d: 'Cobertura de vacunación, natalidad, fibra promedio y calidad del registro. Sin datos se muestra «No calculable», nunca 0 %.' },
    { Icono: Scale, t: 'Priorización explicable', d: 'Cada grupo recibe un puntaje y se arma un plan que no excede las horas disponibles. La decisión final la toma una persona y queda justificada.' },
    { Icono: FileCheck, t: 'Registros que no se borran', d: 'Un error se anula con motivo y un dato faltante se completa con sustento; el historial se conserva.' },
    { Icono: Lock, t: 'Acceso por rol y auditoría', d: 'Cada rol ve solo lo que le corresponde; los intentos sin permiso también quedan registrados.' },
  ]
  return (
    <div className="card">
      <h2>Puntos clave del sistema</h2>
      <div className="arquitectura" aria-label="Arquitectura">
        <div><b>NIVEL 1 · TPS</b><span>Alpacas, sanidad, reproducción y esquila</span></div>
        <div><b>NIVEL 2 · MIS</b><span>4 KPI por periodo y grupo</span></div>
        <div><b>NIVEL 3 · DSS</b><span>Qué grupo revisar primero</span></div>
      </div>
      <div className="formula">P = 0,5·B + 0,3·Q + 0,2·V</div>
      <p className="muted small" style={{ margin: '0 0 14px' }}>B: alpacas sin registro válido de vacuna · Q: registros incompletos · V: volumen de casos pendientes. Pesos iniciales del plan; se pueden ajustar y quedan versionados.</p>
      <ul className="claves">
        {puntos.map((p) => <li key={p.t}><p.Icono size={18} aria-hidden /><div><strong>{p.t}</strong><span className="muted">{p.d}</span></div></li>)}
      </ul>
    </div>
  )
}
