import { Link } from 'react-router-dom'
import { api, fmt } from '../api'
import { useAuth } from '../auth'
import { Grupo, useCarga } from '../components/ui'

interface Resumen {
  alpacas_activas: number
  alpacas_baja: number
  por_grupo: Record<string, { M: number; H: number }>
  eventos: Record<string, number>
}

export default function Inicio() {
  const { usuario, puede } = useAuth()
  const verResumen = puede('reportes.ver')
  const { datos } = useCarga(() => (verResumen ? api<Resumen>('/reportes/resumen') : Promise.resolve(null)), [verResumen])
  const accesos: [string, string, string, string][] = [
    ['alpaca.crear', '/alpacas?nueva=1', 'Registrar alpaca', 'Alta con código único y validaciones'],
    ['sanidad.registrar', '/sanidad', 'Registrar evento sanitario', 'Vacunas, tratamientos, incidencias'],
    ['reproduccion.registrar', '/reproduccion', 'Registrar empadre o parto', 'Con reglas temporales de gestación'],
    ['produccion.registrar', '/produccion', 'Registrar esquila', 'Fibra en kg, control de duplicados'],
    ['reportes.ver', '/reportes', 'Ver indicadores (MIS)', 'KPI con universo y fórmula'],
    ['dss.ver', '/dss', 'Priorizar verificaciones (DSS)', 'Escenarios, sensibilidad y decisión'],
    ['usuarios.gestionar', '/admin', 'Administrar cuentas', 'Usuarios, auditoría y respaldo'],
  ]
  return (
    <>
      <h1>Bienvenido(a), {usuario?.nombre}</h1>
      <p className="sub">Elija una tarea. Solo se muestran las opciones permitidas para su rol.</p>
      {datos && (
        <div className="grid g4" style={{ marginBottom: 18 }}>
          <div className="card kpi"><div className="muted small">Alpacas activas</div><div className="valor">{datos.alpacas_activas}</div><div className="muted small">{datos.alpacas_baja} dadas de baja</div></div>
          {(['A', 'B', 'C'] as const).map((g) => (
            <div key={g} className="card kpi"><div className="muted small"><Grupo g={g} /></div>
              <div className="valor">{datos.por_grupo[g].H + datos.por_grupo[g].M}</div>
              <div className="muted small">{datos.por_grupo[g].H} hembras · {datos.por_grupo[g].M} machos</div></div>
          ))}
        </div>
      )}
      <div className="grid g3">
        {accesos.filter(([p]) => puede(p)).map(([, to, t, d]) => (
          <Link key={to} to={to} className="card" style={{ textDecoration: 'none', color: 'inherit', marginBottom: 0 }}>
            <h3 style={{ color: 'var(--acento)' }}>{t} →</h3>
            <div className="muted small">{d}</div>
          </Link>
        ))}
      </div>
      {datos && (
        <p className="muted small" style={{ marginTop: 18 }}>
          Registros vigentes: {fmt.num(datos.eventos.sanitarios, 0)} sanitarios · {fmt.num(datos.eventos.empadres, 0)} empadres ·{' '}
          {fmt.num(datos.eventos.nacimientos, 0)} nacimientos · {fmt.num(datos.eventos.esquilas, 0)} esquilas
        </p>
      )}
    </>
  )
}
