import { useEffect, useId, useRef, useState } from 'react'
import { api, type Alpaca } from '../api'

/**
 * Campo de código de alpaca con sugerencias mientras se escribe.
 * Evita errores de digitación: muestra sexo, raza y grupo de la alpaca encontrada.
 */
export default function AlpacaInput({ label, value, onChange, sexo, required, autoFocus }: {
  label: string
  value: string
  onChange: (codigo: string) => void
  sexo?: 'H' | 'M'
  required?: boolean
  autoFocus?: boolean
}) {
  const [sug, setSug] = useState<Alpaca[]>([])
  const [abierto, setAbierto] = useState(false)
  const [activo, setActivo] = useState(-1)
  const [exacta, setExacta] = useState<Alpaca | null | undefined>(undefined)
  const id = useId()
  const t = useRef<number | undefined>(undefined)

  useEffect(() => {
    window.clearTimeout(t.current)
    const q = value.trim()
    if (q.length < 2) {
      setSug([])
      setExacta(undefined)
      return
    }
    t.current = window.setTimeout(() => {
      api<{ items: Alpaca[] }>('/alpacas', { params: { q, limite: 8, estado: 'activa', sexo } })
        .then((r) => {
          setSug(r.items)
          setExacta(r.items.find((a) => a.codigo === q.toUpperCase()) ?? (r.items.length === 0 && q.length >= 4 ? null : undefined))
        })
        .catch(() => setSug([]))
    }, 220)
    return () => window.clearTimeout(t.current)
  }, [value, sexo])

  const elegir = (a: Alpaca) => {
    onChange(a.codigo)
    setAbierto(false)
    setActivo(-1)
  }
  const teclado = (e: React.KeyboardEvent) => {
    if (!abierto || !sug.length) return
    if (e.key === 'ArrowDown') { e.preventDefault(); setActivo((activo + 1) % sug.length) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActivo((activo - 1 + sug.length) % sug.length) }
    else if (e.key === 'Enter' && activo >= 0) { e.preventDefault(); elegir(sug[activo]) }
    else if (e.key === 'Escape') setAbierto(false)
  }
  const sexoTxt = (s: string) => (s === 'H' ? 'Hembra' : 'Macho')

  return (
    <label className="campo autocompletar">
      {label}
      <input
        value={value}
        onChange={(e) => { onChange(e.target.value.toUpperCase()); setAbierto(true); setActivo(-1) }}
        onFocus={() => setAbierto(true)}
        onBlur={() => window.setTimeout(() => setAbierto(false), 150)}
        onKeyDown={teclado}
        required={required}
        autoFocus={autoFocus}
        autoComplete="off"
        placeholder="Escriba el código, p. ej. AASP-0012"
        role="combobox"
        aria-expanded={abierto && sug.length > 0}
        aria-controls={id}
        aria-autocomplete="list"
      />
      {abierto && sug.length > 0 && !(sug.length === 1 && sug[0].codigo === value) && (
        <ul className="sugerencias" id={id} role="listbox">
          {sug.map((a, i) => (
            <li key={a.id} role="option" aria-selected={i === activo} className={i === activo ? 'activo' : ''}
              onMouseDown={(e) => { e.preventDefault(); elegir(a) }}>
              <strong>{a.codigo}</strong> <span className="muted">{sexoTxt(a.sexo)} · {a.raza} · Grupo {a.grupo}</span>
            </li>
          ))}
        </ul>
      )}
      {exacta && <span className="pista ok">✓ {sexoTxt(exacta.sexo)} {exacta.raza} · Grupo {exacta.grupo}</span>}
      {exacta === null && <span className="pista err">No hay una alpaca activa{sexo ? ` (${sexoTxt(sexo).toLowerCase()})` : ''} con ese código.</span>}
    </label>
  )
}
