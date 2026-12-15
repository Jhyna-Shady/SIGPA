import { Scissors } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, fmt, hoy } from '../api'
import { useAuth } from '../auth'
import AlpacaInput from '../components/AlpacaInput'
import { Alerta, Campo, Cargando, useCarga, useEnvio } from '../components/ui'

interface Esq { id: number; alpaca_id: number; alpaca_codigo: string; fecha_esquila: string; peso_vellon_kg: number; tipo_fibra: string; observacion: string | null; anulado: boolean }

export default function Produccion() {
  const { puede } = useAuth()
  const [sp] = useSearchParams()
  const [codigo, setCodigo] = useState(sp.get('codigo') ?? '')
  const lista = useCarga(() => api<Esq[]>('/esquilas', { params: { codigo, limite: 100 } }), [codigo])
  const [f, setF] = useState({ alpaca_codigo: sp.get('codigo') ?? '', fecha_esquila: hoy(), cantidad: '', unidad: 'kg', tipo_fibra: 'bruta', observacion: '' })
  const env = useEnvio()
  const set = (k: string, v: string) => setF({ ...f, [k]: v })
  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    const body = { ...f, cantidad: Number(f.cantidad), observacion: f.observacion || null }
    if (await env.enviar(() => api('/esquilas', { body }), `Esquila registrada para ${f.alpaca_codigo}.`)) {
      setF({ ...f, alpaca_codigo: '', cantidad: '', observacion: '' })
      lista.recargar()
    }
  }
  return (
    <>
      <span className="nivel"><Scissors size={13} /> Nivel 1 · TPS</span>
      <h1>Producción de fibra</h1>
      <p className="sub">Registro de esquilas. La cantidad se guarda en kg; g y lb se convierten automáticamente.</p>
      {puede('produccion.registrar') && (
        <form className="card" onSubmit={guardar}>
          <h2>Registrar esquila</h2>
          <div className="fila" style={{ alignItems: 'flex-start' }}>
            <AlpacaInput label="Alpaca *" value={f.alpaca_codigo} onChange={(v) => set('alpaca_codigo', v)} required />
            <Campo label="Fecha *"><input type="date" max={hoy()} value={f.fecha_esquila} onChange={(e) => set('fecha_esquila', e.target.value)} required /></Campo>
            <Campo label="Cantidad *"><input type="number" step="0.01" value={f.cantidad} onChange={(e) => set('cantidad', e.target.value)} required style={{ width: 110 }} /></Campo>
            <Campo label="Unidad"><select value={f.unidad} onChange={(e) => set('unidad', e.target.value)}><option>kg</option><option>g</option><option>lb</option></select></Campo>
            <Campo label="Fibra"><select value={f.tipo_fibra} onChange={(e) => set('tipo_fibra', e.target.value)}><option value="bruta">Bruta</option><option value="limpia">Limpia</option></select></Campo>
            <Campo label="Observación"><input value={f.observacion} onChange={(e) => set('observacion', e.target.value)} /></Campo>
            <button disabled={env.enviando} style={{ marginTop: 22 }}>Registrar</button>
          </div>
          <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
        </form>
      )}
      <div className="card">
        <div className="fila" style={{ marginBottom: 12 }}><Campo label="Código"><input value={codigo} onChange={(e) => setCodigo(e.target.value.toUpperCase())} /></Campo></div>
        {lista.cargando && !lista.datos ? <Cargando /> : (
          <div className="tabla-scroll"><table>
            <thead><tr><th>Fecha</th><th>Alpaca</th><th className="num">Fibra (kg)</th><th>Tipo</th><th>Observación</th></tr></thead>
            <tbody>{lista.datos?.map((e) => (
              <tr key={e.id} className={e.anulado ? 'anulado' : ''}>
                <td className="mono">{fmt.fecha(e.fecha_esquila)}</td><td><Link to={`/alpacas/${e.alpaca_id}`}>{e.alpaca_codigo}</Link></td>
                <td className="num">{fmt.num(e.peso_vellon_kg)}</td><td>{e.tipo_fibra}</td><td>{e.observacion ?? '—'}</td>
              </tr>))}</tbody>
          </table></div>
        )}
      </div>
    </>
  )
}
