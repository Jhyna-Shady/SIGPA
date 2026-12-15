import { Baby, ClipboardCheck, Minus, Scissors, Syringe, TrendingDown, TrendingUp, type LucideIcon } from 'lucide-react'
import { fmt, type Kpi } from '../api'

export const ORDEN_KPI = ['cobertura_vacunacion', 'natalidad', 'fibra_promedio', 'conformidad_registros'] as const
export type ClaveKpi = (typeof ORDEN_KPI)[number]

export const KPI_INFO: Record<ClaveKpi, { corto: string; unidad: string; Icono: LucideIcon; importa: string }> = {
  cobertura_vacunacion: { corto: 'Cobertura de vacunación', unidad: '%', Icono: Syringe, importa: 'Protección sanitaria del hato: qué parte de las alpacas elegibles tiene la vacuna registrada.' },
  natalidad: { corto: 'Natalidad', unidad: '%', Icono: Baby, importa: 'Eficiencia reproductiva: partos logrados frente a las hembras empadradas.' },
  fibra_promedio: { corto: 'Fibra promedio', unidad: 'kg/alpaca', Icono: Scissors, importa: 'Rendimiento productivo: kilos de fibra por alpaca esquilada, principal ingreso del productor.' },
  conformidad_registros: { corto: 'Calidad del registro', unidad: '%', Icono: ClipboardCheck, importa: 'Trazabilidad: registros sanitarios con lote, responsable y dosis completos.' },
}

/** Tarjeta de un indicador MIS: valor, fracción, medidor (si es %), variación y ficha técnica. */
export default function KpiCard({ clave, k, anterior, etiquetaAnterior, ficha = true }: {
  clave: ClaveKpi
  k: Kpi
  anterior?: Kpi
  etiquetaAnterior?: string
  ficha?: boolean
}) {
  const info = KPI_INFO[clave]
  const esPct = info.unidad === '%'
  const delta = k.valor !== null && anterior?.valor !== null && anterior?.valor !== undefined ? k.valor - anterior.valor : null
  const Tend = delta === null || Math.abs(delta) < 0.005 ? Minus : delta > 0 ? TrendingUp : TrendingDown
  return (
    <div className="card kpi" style={{ marginBottom: 0 }}>
      <div className="cab"><span className="icono"><info.Icono size={18} aria-hidden /></span>{k.nombre}</div>
      {k.valor === null ? <div className="nc">{k.mensaje ?? 'No calculable'}</div> : (
        <div className="valor">{fmt.num(k.valor, esPct ? 1 : 2)}<small>{k.unidad}</small></div>
      )}
      {esPct && k.valor !== null && <div className="medidor" aria-hidden><span style={{ width: `${Math.min(100, Math.max(0, k.valor))}%` }} /></div>}
      <div className="fila" style={{ gap: 8, alignItems: 'center' }}>
        <span className="small mono muted">{fmt.num(k.numerador)} / {fmt.num(k.denominador, 0)}</span>
        {delta !== null && (
          <span className="delta" title={`${etiquetaAnterior}: ${fmt.num(anterior!.valor, 2)} ${k.unidad}`}>
            <Tend size={13} aria-hidden />{delta > 0 ? '+' : ''}{fmt.num(delta, esPct ? 1 : 2)} {esPct ? 'pp' : 'kg'} <span style={{ fontWeight: 400 }}>vs. {etiquetaAnterior}</span>
          </span>
        )}
      </div>
      <div className="que">{info.importa}</div>
      {ficha && (
        <details>
          <summary>Ficha del indicador</summary>
          <p><strong>Fórmula:</strong> {k.formula}</p>
          <p><strong>Universo:</strong> {k.universo}</p>
          {k.advertencias.length > 0 && <ul>{k.advertencias.map((a) => <li key={a}>{a}</li>)}</ul>}
        </details>
      )}
    </div>
  )
}
