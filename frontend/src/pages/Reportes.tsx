import { useState } from 'react'
import { api, fmt, type Kpi } from '../api'
import { ChartColumn } from 'lucide-react'
import { Columnas, Lineas } from '../components/charts'
import KpiCard from '../components/KpiCard'
import { Alerta, Campo, Cargando, Grupo, useCarga } from '../components/ui'

const ORDEN = ['cobertura_vacunacion', 'natalidad', 'fibra_promedio', 'conformidad_registros'] as const
type Clave = (typeof ORDEN)[number]
const CORTO: Record<Clave, string> = {
  cobertura_vacunacion: 'Cobertura de vacunación', natalidad: 'Natalidad', fibra_promedio: 'Fibra promedio', conformidad_registros: 'Conformidad de registros',
}
const UNIDAD: Record<Clave, string> = { cobertura_vacunacion: '%', natalidad: '%', fibra_promedio: 'kg/alpaca', conformidad_registros: '%' }

interface Evolucion { meses: string[]; series: Record<string, number[]> }
interface Tendencia { series: ({ anio: number; grupo: string } & Record<Clave, number | null>)[] }

export default function Reportes() {
  const anio = new Date().getFullYear()
  const [f, setF] = useState({ inicio: `${anio}-01-01`, fin: `${anio}-12-31`, grupo: '', vacuna: 'Enterotoxemia', edad_min_meses: '6' })
  const [aplicado, setAplicado] = useState(f)
  const kpis = useCarga(() => api<{ kpis: Record<Clave, Kpi> }>('/reportes/kpis', { params: aplicado }), [aplicado])
  const porGrupo = useCarga(() => api<Record<string, Record<Clave, Kpi>>>('/reportes/kpis-por-grupo', { params: { inicio: aplicado.inicio, fin: aplicado.fin, vacuna: aplicado.vacuna, edad_min_meses: aplicado.edad_min_meses } }), [aplicado])
  const tend = useCarga(() => api<Tendencia>('/reportes/tendencias', { params: { desde: anio - 3, hasta: anio, vacuna: aplicado.vacuna } }), [aplicado.vacuna])
  const evo = useCarga(() => api<Evolucion>('/reportes/evolucion-mensual', { params: { desde: aplicado.inicio, hasta: aplicado.fin, grupo: aplicado.grupo } }), [aplicado])
  const [verTabla, setVerTabla] = useState(false)
  const [verTablaEvo, setVerTablaEvo] = useState(false)
  const set = (k: string, v: string) => setF({ ...f, [k]: v })

  const anios = [...new Set(tend.datos?.series.map((s) => s.anio))].sort()
  const serie = (k: Clave) => (['A', 'B', 'C'] as const).map((g) => ({
    nombre: `Grupo ${g}`,
    valores: anios.map((a) => tend.datos?.series.find((s) => s.anio === a && s.grupo === g)?.[k] ?? null),
  }))

  return (
    <>
      <span className="nivel"><ChartColumn size={13} /> Nivel 2 · MIS</span>
      <h1>Tablero de indicadores</h1>
      <p className="sub">Cada indicador declara su fórmula, universo, filtros y advertencias. Si no hay denominador se informa «No calculable», nunca 0 %.</p>
      <form className="card fila" onSubmit={(e) => { e.preventDefault(); setAplicado(f) }}>
        <Campo label="Desde"><input type="date" value={f.inicio} onChange={(e) => set('inicio', e.target.value)} required /></Campo>
        <Campo label="Hasta"><input type="date" value={f.fin} onChange={(e) => set('fin', e.target.value)} required /></Campo>
        <Campo label="Grupo"><select value={f.grupo} onChange={(e) => set('grupo', e.target.value)}><option value="">Todos</option><option>A</option><option>B</option><option>C</option></select></Campo>
        <Campo label="Vacuna"><input value={f.vacuna} onChange={(e) => set('vacuna', e.target.value)} required /></Campo>
        <Campo label="Edad mínima (meses)"><input type="number" min={0} max={240} value={f.edad_min_meses} onChange={(e) => set('edad_min_meses', e.target.value)} style={{ width: 90 }} /></Campo>
        <button>Aplicar</button>
        <span className="muted small">Periodo aplicado: {fmt.fecha(aplicado.inicio)} – {fmt.fecha(aplicado.fin)}{aplicado.grupo && ` · grupo ${aplicado.grupo}`}</span>
      </form>
      <Alerta>{kpis.error}</Alerta>
      {kpis.cargando && !kpis.datos ? <Cargando /> : kpis.datos && (
        <div className="grid g4" style={{ marginBottom: 20 }}>
          {ORDEN.map((k) => <KpiCard key={k} clave={k} k={kpis.datos!.kpis[k]} />)}
        </div>
      )}

      <div className="card">
        <h2>Comparación por grupo</h2>
        {porGrupo.datos ? (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Indicador</th>{['A', 'B', 'C'].map((g) => <th key={g} className="num"><Grupo g={g} /></th>)}<th className="num">Total</th></tr></thead>
            <tbody>{ORDEN.map((k) => (
              <tr key={k}><td>{CORTO[k]} <span className="muted small">({UNIDAD[k]})</span></td>
                {['A', 'B', 'C', 'Total'].map((g) => {
                  const v = porGrupo.datos![g][k]
                  return <td key={g} className="num" title={`${v.numerador} / ${v.denominador}`}>{v.valor === null ? <span className="pill warn">No calculable</span> : fmt.num(v.valor)}
                    <div className="muted small">{fmt.num(v.numerador)} / {fmt.num(v.denominador, 0)}</div></td>
                })}</tr>
            ))}</tbody>
          </table></div>
        ) : <Cargando />}
      </div>

      <div className="card">
        <div className="fila entre">
          <h2>Actividad de registro por mes{aplicado.grupo && ` · grupo ${aplicado.grupo}`}</h2>
          <button className="sec" onClick={() => setVerTablaEvo(!verTablaEvo)}>{verTablaEvo ? 'Ver gráficos' : 'Ver tabla'}</button>
        </div>
        <p className="muted small">Cuántos eventos se registraron cada mes del periodo. Sirve para ver campañas (vacunación, esquila) y meses sin registro.</p>
        {!evo.datos ? <Cargando /> : verTablaEvo ? (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Mes</th>{Object.keys(evo.datos.series).map((k) => <th key={k} className="num">{k}</th>)}</tr></thead>
            <tbody>{evo.datos.meses.map((m, i) => (
              <tr key={m}><td className="mono">{m}</td>{Object.values(evo.datos!.series).map((v, j) => <td key={j} className="num">{v[i]}</td>)}</tr>
            ))}</tbody>
          </table></div>
        ) : (
          <div className="grid g4">
            {Object.entries(evo.datos.series).map(([k, v]) => <Columnas key={k} titulo={k} etiquetas={evo.datos!.meses} valores={v} />)}
          </div>
        )}
      </div>

      <div className="card">
        <div className="fila entre">
          <h2>Tendencias anuales por grupo ({anio - 3}–{anio})</h2>
          <button className="sec" onClick={() => setVerTabla(!verTabla)}>{verTabla ? 'Ver gráficos' : 'Ver tabla'}</button>
        </div>
        {!verTabla && <div className="leyenda">{['A', 'B', 'C'].map((g) => <Grupo key={g} g={g} />)}</div>}
        {tend.cargando && !tend.datos ? <Cargando /> : verTabla ? (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Año</th><th>Grupo</th>{ORDEN.map((k) => <th key={k} className="num">{CORTO[k]} ({UNIDAD[k]})</th>)}</tr></thead>
            <tbody>{tend.datos?.series.map((s) => (
              <tr key={`${s.anio}${s.grupo}`}><td>{s.anio}</td><td>{s.grupo}</td>{ORDEN.map((k) => <td key={k} className="num">{s[k] === null ? 'No calc.' : fmt.num(s[k])}</td>)}</tr>
            ))}</tbody>
          </table></div>
        ) : (
          <div className="grid g2">
            {ORDEN.map((k) => <Lineas key={k} titulo={CORTO[k]} unidad={UNIDAD[k]} etiquetas={anios.map(String)} series={serie(k)} />)}
          </div>
        )}
        <p className="muted small">El año en curso puede estar incompleto (fecha de corte: hoy). Natalidad del año = partos ocurridos ese año.</p>
      </div>
    </>
  )
}
