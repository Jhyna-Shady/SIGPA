import { PawPrint } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, fmt, hoy, type Alpaca, type Productor } from '../api'
import { useAuth } from '../auth'
import AlpacaInput from '../components/AlpacaInput'
import { Alerta, Campo, Cargando, Estado, Grupo, useCarga, useEnvio } from '../components/ui'

const POR_PAGINA = 25

export default function Alpacas() {
  const { puede, usuario } = useAuth()
  const nav = useNavigate()
  const [sp, setSp] = useSearchParams()
  const [filtro, setFiltro] = useState({ q: '', grupo: '', sexo: '', estado: 'activa' })
  const [pagina, setPagina] = useState(0)
  const lista = useCarga(
    () => api<{ total: number; items: Alpaca[] }>('/alpacas', { params: { ...filtro, limite: POR_PAGINA, desde: pagina * POR_PAGINA } }),
    [filtro, pagina],
  )
  const mostrarForm = sp.get('nueva') === '1'
  const total = lista.datos?.total ?? 0
  const set = (k: keyof typeof filtro, v: string) => { setFiltro({ ...filtro, [k]: v }); setPagina(0) }

  return (
    <>
      <div className="fila entre">
        <div>
          <span className="nivel"><PawPrint size={13} /> Nivel 1 · TPS</span>
      <h1>Alpacas</h1>
          <p className="sub">Registro maestro del hato{usuario?.rol === 'productor' ? ' (solo su hato)' : ''}.</p>
        </div>
        {puede('alpaca.crear') && !mostrarForm && <button onClick={() => setSp({ nueva: '1' })}>+ Nueva alpaca</button>}
      </div>
      {mostrarForm && <NuevaAlpaca onCerrar={() => setSp({})} onCreada={(a) => nav(`/alpacas/${a.id}`)} />}
      <div className="card">
        <div className="fila" style={{ marginBottom: 12 }}>
          <Campo label="Buscar código o color"><input value={filtro.q} onChange={(e) => set('q', e.target.value)} placeholder="AASP-0001" /></Campo>
          <Campo label="Grupo"><select value={filtro.grupo} onChange={(e) => set('grupo', e.target.value)}><option value="">Todos</option><option>A</option><option>B</option><option>C</option></select></Campo>
          <Campo label="Sexo"><select value={filtro.sexo} onChange={(e) => set('sexo', e.target.value)}><option value="">Todos</option><option value="H">Hembra</option><option value="M">Macho</option></select></Campo>
          <Campo label="Estado"><select value={filtro.estado} onChange={(e) => set('estado', e.target.value)}><option value="">Todos</option><option value="activa">Activa</option><option value="baja">Baja</option></select></Campo>
          <span className="muted small" style={{ marginLeft: 'auto' }}>{total} resultado(s)</span>
        </div>
        <Alerta>{lista.error}</Alerta>
        {lista.cargando && !lista.datos ? <Cargando /> : (
          <div className="tabla-scroll">
            <table>
              <thead><tr><th>Código</th><th>Sexo</th><th>Raza</th><th>Color</th><th>Nacimiento</th><th className="num">Peso (kg)</th><th>Grupo</th><th>Estado</th></tr></thead>
              <tbody>
                {lista.datos?.items.map((a) => (
                  <tr key={a.id} className="clic" onClick={() => nav(`/alpacas/${a.id}`)}>
                    <td><strong>{a.codigo}</strong></td><td>{a.sexo === 'H' ? 'Hembra' : 'Macho'}</td><td>{a.raza}</td><td>{a.color ?? '—'}</td>
                    <td>{fmt.fecha(a.fecha_nacimiento)}{a.fecha_estimada && <span className="muted small"> (est.)</span>}</td>
                    <td className="num">{fmt.num(a.peso_kg, 1)}</td><td><Grupo g={a.grupo} /></td><td><Estado estado={a.estado} /></td>
                  </tr>
                ))}
                {lista.datos?.items.length === 0 && <tr><td colSpan={8} className="muted">Sin resultados.</td></tr>}
              </tbody>
            </table>
          </div>
        )}
        <div className="fila" style={{ marginTop: 12 }}>
          <button className="sec" disabled={pagina === 0} onClick={() => setPagina(pagina - 1)}>← Anterior</button>
          <span className="muted small">Página {pagina + 1} de {Math.max(1, Math.ceil(total / POR_PAGINA))}</span>
          <button className="sec" disabled={(pagina + 1) * POR_PAGINA >= total} onClick={() => setPagina(pagina + 1)}>Siguiente →</button>
        </div>
      </div>
    </>
  )
}

function NuevaAlpaca({ onCerrar, onCreada }: { onCerrar: () => void; onCreada: (a: Alpaca) => void }) {
  const { usuario } = useAuth()
  const productores = useCarga(() => api<Productor[]>('/productores'), [])
  const [f, setF] = useState({ codigo: '', sexo: 'H', raza: 'Huacaya', color: '', fecha_nacimiento: '', fecha_estimada: false, peso_kg: '', grupo: 'A', productor_id: usuario?.productor_id ? String(usuario.productor_id) : '', madre: '', padre: '' })
  const { error, enviando, enviar } = useEnvio()
  const set = (k: string, v: string | boolean) => setF({ ...f, [k]: v })

  const guardar = (e: FormEvent) => {
    e.preventDefault()
    enviar(async () => {
      const buscar = async (c: string) => (c ? (await api<Alpaca>(`/alpacas/codigo/${encodeURIComponent(c)}`).catch(() => { throw new Error(`No existe la alpaca progenitora '${c}'.`) })).id : null)
      const a = await api<Alpaca>('/alpacas', {
        body: {
          codigo: f.codigo, sexo: f.sexo, raza: f.raza, color: f.color || null, fecha_nacimiento: f.fecha_nacimiento,
          fecha_estimada: f.fecha_estimada, peso_kg: f.peso_kg ? Number(f.peso_kg) : null, grupo: f.grupo,
          productor_id: Number(f.productor_id), madre_id: await buscar(f.madre), padre_id: await buscar(f.padre),
        },
      })
      onCreada(a)
    }, 'Alpaca registrada')
  }
  return (
    <form className="card" onSubmit={guardar}>
      <h2>Nueva alpaca</h2>
      <div className="grid g4">
        <Campo label="Código único *"><input value={f.codigo} onChange={(e) => set('codigo', e.target.value.toUpperCase())} placeholder="AASP-0999" required pattern="[A-Z0-9\-]{3,20}" /></Campo>
        <Campo label="Sexo *"><select value={f.sexo} onChange={(e) => set('sexo', e.target.value)}><option value="H">Hembra</option><option value="M">Macho</option></select></Campo>
        <Campo label="Raza *"><select value={f.raza} onChange={(e) => set('raza', e.target.value)}><option>Huacaya</option><option>Suri</option></select></Campo>
        <Campo label="Color"><input value={f.color} onChange={(e) => set('color', e.target.value)} /></Campo>
        <Campo label="Fecha de nacimiento *"><input type="date" max={hoy()} value={f.fecha_nacimiento} onChange={(e) => set('fecha_nacimiento', e.target.value)} required /></Campo>
        <Campo label="Peso (kg)"><input type="number" step="0.1" min="0.1" max="120" value={f.peso_kg} onChange={(e) => set('peso_kg', e.target.value)} /></Campo>
        <Campo label="Grupo *"><select value={f.grupo} onChange={(e) => set('grupo', e.target.value)}><option>A</option><option>B</option><option>C</option></select></Campo>
        <Campo label="Productor *">
          <select value={f.productor_id} onChange={(e) => set('productor_id', e.target.value)} required>
            <option value="">Seleccione…</option>
            {productores.datos?.map((p) => <option key={p.id} value={p.id}>{p.codigo} – {p.nombre}</option>)}
          </select>
        </Campo>
        <AlpacaInput label="Madre (opcional)" sexo="H" value={f.madre} onChange={(v) => set('madre', v)} />
        <AlpacaInput label="Padre (opcional)" sexo="M" value={f.padre} onChange={(v) => set('padre', v)} />
        <label className="campo check"><input type="checkbox" checked={f.fecha_estimada} onChange={(e) => set('fecha_estimada', e.target.checked)} /> Fecha de nacimiento estimada</label>
      </div>
      <Alerta>{error}</Alerta>
      <div className="fila" style={{ marginTop: 12 }}>
        <button disabled={enviando}>Guardar</button>
        <button type="button" className="sec" onClick={onCerrar}>Cancelar</button>
      </div>
    </form>
  )
}
