import { useState } from 'react'
import { fmt } from '../api'

const SERIES = ['var(--series-1)', 'var(--series-2)', 'var(--series-3)']

export interface Serie {
  nombre: string
  valores: (number | null)[]
}

/** Gráfico de líneas con crosshair y tooltip. Los valores nulos («no calculable») cortan la línea. */
export function Lineas({ titulo, unidad, etiquetas, series, alto = 190 }: {
  titulo: string
  unidad: string
  etiquetas: string[]
  series: Serie[]
  alto?: number
}) {
  const [hover, setHover] = useState<number | null>(null)
  const ancho = 420
  const m = { t: 12, r: 26, b: 26, l: 40 }
  const vals = series.flatMap((s) => s.valores.filter((v): v is number => v !== null))
  const maxV = vals.length ? Math.max(...vals) : 1
  const techo = niceMax(maxV)
  const x = (i: number) => m.l + (etiquetas.length === 1 ? 0 : (i * (ancho - m.l - m.r)) / (etiquetas.length - 1))
  const y = (v: number) => m.t + (1 - v / techo) * (alto - m.t - m.b)
  const ticks = [0, techo / 2, techo]

  const tramos = (vs: (number | null)[]) => {
    const out: string[] = []
    let actual = ''
    vs.forEach((v, i) => {
      if (v === null) {
        if (actual) out.push(actual)
        actual = ''
      } else actual += `${actual ? 'L' : 'M'}${x(i)},${y(v)}`
    })
    if (actual) out.push(actual)
    return out
  }

  return (
    <div className="chart-wrap">
      <h3>{titulo} <span className="muted small">({unidad})</span></h3>
      <svg viewBox={`0 0 ${ancho} ${alto}`} width="100%" role="img" aria-label={`${titulo} por año y grupo`}
        onMouseLeave={() => setHover(null)}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={m.l} x2={ancho - m.r} y1={y(t)} y2={y(t)} stroke="var(--grid)" />
            <text x={m.l - 6} y={y(t) + 4} textAnchor="end" fontSize="11" fill="var(--text-secondary)">{fmt.num(t, 1)}</text>
          </g>
        ))}
        {etiquetas.map((e, i) => (
          <text key={e} x={x(i)} y={alto - 8} textAnchor="middle" fontSize="11" fill="var(--text-secondary)">{e}</text>
        ))}
        {hover !== null && <line x1={x(hover)} x2={x(hover)} y1={m.t} y2={alto - m.b} stroke="#9a958b" strokeDasharray="3 3" />}
        {series.map((s, si) => (
          <g key={s.nombre}>
            {tramos(s.valores).map((d, k) => <path key={k} d={d} fill="none" stroke={SERIES[si]} strokeWidth={2} strokeLinejoin="round" />)}
            {s.valores.map((v, i) => v !== null && (
              <circle key={i} cx={x(i)} cy={y(v)} r={hover === i ? 5 : 4} fill={SERIES[si]} stroke="var(--surface-1)" strokeWidth={2} />
            ))}
          </g>
        ))}
        {etiquetasFinales(series, y).map((l) => (
          <text key={l.nombre} x={x(etiquetas.length - 1) + 8} y={l.y + 4} fontSize="11" fill="var(--text-primary)">{l.nombre}</text>
        ))}
        {etiquetas.map((_, i) => {
          const w = (ancho - m.l - m.r) / Math.max(etiquetas.length - 1, 1)
          return <rect key={i} x={x(i) - w / 2} y={0} width={w} height={alto} fill="transparent" onMouseEnter={() => setHover(i)} />
        })}
      </svg>
      {hover !== null && (
        <div className="tooltip" style={{ left: `${(x(hover) / ancho) * 100}%`, top: 30, transform: x(hover) > ancho * 0.6 ? 'translateX(-105%)' : 'translateX(8px)' }}>
          <strong>{etiquetas[hover]}</strong>
          {series.map((s, si) => (
            <div key={s.nombre}><span className="swatch" style={{ background: SERIES[si] }} />{s.nombre}: {s.valores[hover] === null ? 'No calculable' : `${fmt.num(s.valores[hover])} ${unidad}`}</div>
          ))}
        </div>
      )}
    </div>
  )
}

/** Etiquetas directas al final de cada línea, separadas al menos 13 px para no superponerse. */
function etiquetasFinales(series: Serie[], y: (v: number) => number) {
  const ls = series
    .map((s) => ({ nombre: s.nombre.replace('Grupo ', ''), v: s.valores[s.valores.length - 1] }))
    .filter((l): l is { nombre: string; v: number } => l.v !== null)
    .map((l) => ({ nombre: l.nombre, y: y(l.v) }))
    .sort((a, b) => a.y - b.y)
  for (let i = 1; i < ls.length; i++) if (ls[i].y - ls[i - 1].y < 13) ls[i].y = ls[i - 1].y + 13
  return ls
}

function niceMax(v: number) {
  if (v <= 0) return 1
  const p = 10 ** Math.floor(Math.log10(v))
  for (const f of [1, 2, 2.5, 5, 10]) if (f * p >= v * 1.05) return f * p
  return 10 * p
}

export interface Segmento { clave: string; etiqueta: string; color: string }

/** Barras horizontales apiladas (contribución de cada criterio al puntaje DSS). */
export function BarrasApiladas({ filas, segmentos, max = 1 }: {
  filas: { etiqueta: string; valores: Record<string, number> | null; total: number | null; nota?: string }[]
  segmentos: Segmento[]
  max?: number
}) {
  const [tip, setTip] = useState<{ x: number; y: number; texto: string } | null>(null)
  const ancho = 520
  const izq = 70
  const der = 60
  const fila = 34
  const alto = filas.length * fila + 8
  const escala = (v: number) => (v / max) * (ancho - izq - der)
  return (
    <div className="chart-wrap">
      <div className="leyenda">
        {segmentos.map((s) => <span key={s.clave}><span className="swatch" style={{ background: s.color }} />{s.etiqueta}</span>)}
      </div>
      <svg viewBox={`0 0 ${ancho} ${alto}`} width="100%" role="img" aria-label="Contribución de cada criterio al puntaje"
        onMouseLeave={() => setTip(null)}>
        {filas.map((f, i) => {
          let acc = izq
          const yy = i * fila + 6
          return (
            <g key={f.etiqueta}>
              <text x={0} y={yy + 15} fontSize="12" fill="var(--text-primary)">{f.etiqueta}</text>
              {f.valores === null ? (
                <text x={izq} y={yy + 15} fontSize="12" fill="var(--warn)">{f.nota ?? 'Sin puntaje'}</text>
              ) : (
                segmentos.map((s) => {
                  const w = escala(f.valores![s.clave] ?? 0)
                  const x0 = acc
                  acc += w
                  if (w <= 0) return null
                  return (
                    <rect key={s.clave} x={x0} y={yy} width={Math.max(w - 2, 1)} height={20} rx={2} fill={s.color}
                      onMouseMove={(e) => {
                        const r = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect()
                        setTip({ x: e.clientX - r.left, y: e.clientY - r.top, texto: `${f.etiqueta} · ${s.etiqueta}: ${fmt.num(f.valores![s.clave], 4)}` })
                      }} />
                  )
                })
              )}
              {f.total !== null && <text x={acc + 6} y={yy + 15} fontSize="12" fill="var(--text-primary)" className="mono">{fmt.num(f.total, 4)}</text>}
            </g>
          )
        })}
      </svg>
      {tip && <div className="tooltip" style={{ left: tip.x + 12, top: tip.y - 10 }}>{tip.texto}</div>}
    </div>
  )
}

/** Columnas de un solo color (conteos mensuales). Un único tono: la serie ya está nombrada en el título. */
export function Columnas({ titulo, etiquetas, valores, alto = 130 }: { titulo: string; etiquetas: string[]; valores: number[]; alto?: number }) {
  const [hover, setHover] = useState<number | null>(null)
  const ancho = 300
  const m = { t: 16, r: 6, b: 20, l: 6 }
  const techo = Math.max(1, ...valores)
  const paso = (ancho - m.l - m.r) / Math.max(1, valores.length)
  const anchoBarra = Math.max(2, paso * 0.72)
  const y = (v: number) => m.t + (1 - v / techo) * (alto - m.t - m.b)
  const total = valores.reduce((a, b) => a + b, 0)
  const iMax = valores.indexOf(Math.max(...valores))
  const mesCorto = (e: string) => ['E', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'][Number(e.slice(5, 7)) - 1] ?? e
  const mesLargo = (e: string) => new Date(e + '-15').toLocaleDateString('es-PE', { month: 'long', year: 'numeric' })
  return (
    <div className="chart-wrap">
      <h3>{titulo} <span className="muted small">· {fmt.num(total, 0)} en el periodo</span></h3>
      <svg viewBox={`0 0 ${ancho} ${alto}`} width="100%" role="img" aria-label={`${titulo}: registros por mes`} onMouseLeave={() => setHover(null)}>
        <line x1={m.l} x2={ancho - m.r} y1={alto - m.b} y2={alto - m.b} stroke="var(--grid)" />
        {valores.map((v, i) => {
          const x = m.l + i * paso + (paso - anchoBarra) / 2
          return (
            <g key={etiquetas[i]} onMouseEnter={() => setHover(i)}>
              <rect x={m.l + i * paso} y={m.t} width={paso} height={alto - m.t - m.b} fill="transparent" />
              <rect x={x} y={y(v)} width={anchoBarra} height={alto - m.b - y(v)} rx={2} fill="var(--acento)" opacity={hover === null || hover === i ? 1 : 0.45} />
              {(i === iMax && v > 0 && hover === null) && <text x={x + anchoBarra / 2} y={y(v) - 4} textAnchor="middle" fontSize="10" fill="var(--text-primary)">{v}</text>}
              {valores.length <= 24 && <text x={x + anchoBarra / 2} y={alto - 6} textAnchor="middle" fontSize="9" fill="var(--text-secondary)">{mesCorto(etiquetas[i])}</text>}
            </g>
          )
        })}
        {hover !== null && (
          <text x={Math.min(ancho - 90, Math.max(m.l, m.l + hover * paso))} y={11} fontSize="11" fill="var(--text-primary)" fontWeight={600}>
            {mesLargo(etiquetas[hover])}: {valores[hover]}
          </text>
        )}
      </svg>
    </div>
  )
}
