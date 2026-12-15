import { HeartPulse } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, fmt, hoy } from '../api'
import { useAuth } from '../auth'
import AlpacaInput from '../components/AlpacaInput'
import { Alerta, Campo, Cargando, useCarga, useEnvio } from '../components/ui'

interface Emp { id: number; hembra_id: number; hembra_codigo: string; macho_codigo: string; fecha_empadre: string; diagnostico_prenez: string | null; fecha_diagnostico: string | null; anulado: boolean }
interface Nac { id: number; madre_id: number; madre_codigo: string; padre_codigo: string | null; empadre_id: number | null; fecha_nacimiento: string; vivo: boolean; sexo_cria: string | null; cria_id: number | null; cria_codigo: string | null; anulado: boolean }

export default function Reproduccion() {
  const { puede } = useAuth()
  const [sp] = useSearchParams()
  const [tab, setTab] = useState<'empadres' | 'nacimientos'>('empadres')
  const [codigo, setCodigo] = useState(sp.get('codigo') ?? '')
  const emp = useCarga(() => api<Emp[]>('/empadres', { params: { codigo, limite: 100 } }), [codigo])
  const nac = useCarga(() => api<Nac[]>('/nacimientos', { params: { codigo, limite: 100 } }), [codigo])
  return (
    <>
      <span className="nivel"><HeartPulse size={13} /> Nivel 1 · TPS</span>
      <h1>Reproducción</h1>
      <p className="sub">Empadres, diagnóstico de preñez y nacimientos. Gestación aceptada: 300–380 días tras el empadre.</p>
      <div className="tabs">
        <button className={tab === 'empadres' ? 'on' : ''} onClick={() => setTab('empadres')}>Empadres</button>
        <button className={tab === 'nacimientos' ? 'on' : ''} onClick={() => setTab('nacimientos')}>Nacimientos</button>
      </div>
      {tab === 'empadres' && puede('reproduccion.registrar') && <FormEmpadre codigo={sp.get('codigo') ?? ''} onOk={emp.recargar} />}
      {tab === 'nacimientos' && puede('reproduccion.registrar') && <FormNacimiento codigo={sp.get('codigo') ?? ''} onOk={nac.recargar} />}
      <div className="card">
        <div className="fila" style={{ marginBottom: 12 }}>
          <Campo label="Código de la hembra / madre"><input value={codigo} onChange={(e) => setCodigo(e.target.value.toUpperCase())} /></Campo>
        </div>
        {tab === 'empadres' ? <TablaEmpadres l={emp.datos} cargando={emp.cargando} onDiag={emp.recargar} /> : (
          nac.cargando && !nac.datos ? <Cargando /> : (
            <div className="tabla-scroll"><table>
              <thead><tr><th>Fecha</th><th>Madre</th><th>Padre</th><th>Resultado</th><th>Sexo</th><th>Cría registrada</th><th>Empadre</th></tr></thead>
              <tbody>{nac.datos?.map((n) => (
                <tr key={n.id} className={n.anulado ? 'anulado' : ''}>
                  <td className="mono">{fmt.fecha(n.fecha_nacimiento)}</td><td><Link to={`/alpacas/${n.madre_id}`}>{n.madre_codigo}</Link></td>
                  <td>{n.padre_codigo ?? '—'}</td><td>{n.vivo ? <span className="pill ok">Vivo</span> : <span className="pill err">Muerto</span>}</td>
                  <td>{n.sexo_cria ?? '—'}</td><td>{n.cria_id ? <Link to={`/alpacas/${n.cria_id}`}>{n.cria_codigo}</Link> : '—'}</td><td>{n.empadre_id ? `#${n.empadre_id}` : '—'}</td>
                </tr>))}</tbody>
            </table></div>
          )
        )}
      </div>
    </>
  )
}

function TablaEmpadres({ l, cargando, onDiag }: { l: Emp[] | null; cargando: boolean; onDiag: () => void }) {
  const { puede } = useAuth()
  const env = useEnvio()
  if (cargando && !l) return <Cargando />
  const diagnosticar = (e: Emp, d: 'positivo' | 'negativo') =>
    env.enviar(() => api(`/empadres/${e.id}/diagnostico`, { body: { diagnostico_prenez: d, fecha_diagnostico: hoy() } }).then(onDiag), 'Diagnóstico registrado.')
  return (
    <>
      <Alerta>{env.error}</Alerta>
      <div className="tabla-scroll"><table>
        <thead><tr><th>#</th><th>Fecha</th><th>Hembra</th><th>Macho</th><th>Diagnóstico de preñez</th></tr></thead>
        <tbody>{l?.map((e) => (
          <tr key={e.id} className={e.anulado ? 'anulado' : ''}>
            <td className="muted">{e.id}</td><td className="mono">{fmt.fecha(e.fecha_empadre)}</td>
            <td><Link to={`/alpacas/${e.hembra_id}`}>{e.hembra_codigo}</Link></td><td>{e.macho_codigo}</td>
            <td>{e.diagnostico_prenez ? <><span className={`pill ${e.diagnostico_prenez === 'positivo' ? 'ok' : ''}`}>{e.diagnostico_prenez}</span> <span className="muted small">{fmt.fecha(e.fecha_diagnostico)}</span></>
              : puede('reproduccion.registrar') ? <span className="fila"><span className="pill warn">pendiente</span><button className="link" onClick={() => diagnosticar(e, 'positivo')}>positivo</button><button className="link" onClick={() => diagnosticar(e, 'negativo')}>negativo</button></span> : 'pendiente'}</td>
          </tr>))}</tbody>
      </table></div>
    </>
  )
}

function FormEmpadre({ codigo, onOk }: { codigo: string; onOk: () => void }) {
  const [f, setF] = useState({ hembra_codigo: codigo, macho_codigo: '', fecha_empadre: hoy() })
  const env = useEnvio()
  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    if (await env.enviar(() => api('/empadres', { body: f }), 'Empadre registrado.')) onOk()
  }
  return (
    <form className="card" onSubmit={guardar}>
      <h2>Registrar empadre</h2>
      <div className="fila" style={{ alignItems: 'flex-start' }}>
        <AlpacaInput label="Hembra *" sexo="H" value={f.hembra_codigo} onChange={(v) => setF({ ...f, hembra_codigo: v })} required />
        <AlpacaInput label="Macho *" sexo="M" value={f.macho_codigo} onChange={(v) => setF({ ...f, macho_codigo: v })} required />
        <Campo label="Fecha *"><input type="date" max={hoy()} value={f.fecha_empadre} onChange={(e) => setF({ ...f, fecha_empadre: e.target.value })} required /></Campo>
        <button disabled={env.enviando}>Registrar</button>
      </div>
      <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
    </form>
  )
}

function FormNacimiento({ codigo, onOk }: { codigo: string; onOk: () => void }) {
  const [f, setF] = useState({ madre_codigo: codigo, padre_codigo: '', empadre_id: '', fecha_nacimiento: hoy(), vivo: 'si', sexo_cria: 'H', codigo_cria: '' })
  const env = useEnvio()
  const set = (k: string, v: string) => setF({ ...f, [k]: v })
  const guardar = async (e: FormEvent) => {
    e.preventDefault()
    const vivo = f.vivo === 'si'
    const body = {
      madre_codigo: f.madre_codigo, padre_codigo: f.padre_codigo || null, empadre_id: f.empadre_id ? Number(f.empadre_id) : null,
      fecha_nacimiento: f.fecha_nacimiento, vivo, sexo_cria: f.sexo_cria || null, codigo_cria: vivo && f.codigo_cria ? f.codigo_cria : null,
    }
    if (await env.enviar(() => api('/nacimientos', { body }), 'Nacimiento registrado.')) onOk()
  }
  return (
    <form className="card" onSubmit={guardar}>
      <h2>Registrar nacimiento</h2>
      <div className="grid g4">
        <AlpacaInput label="Madre *" sexo="H" value={f.madre_codigo} onChange={(v) => set('madre_codigo', v)} required />
        <Campo label="N.º de empadre (opcional)"><input type="number" value={f.empadre_id} onChange={(e) => set('empadre_id', e.target.value)} /></Campo>
        <AlpacaInput label="Padre (si no hay empadre)" sexo="M" value={f.padre_codigo} onChange={(v) => set('padre_codigo', v)} />
        <Campo label="Fecha *"><input type="date" max={hoy()} value={f.fecha_nacimiento} onChange={(e) => set('fecha_nacimiento', e.target.value)} required /></Campo>
        <Campo label="Resultado"><select value={f.vivo} onChange={(e) => set('vivo', e.target.value)}><option value="si">Cría viva</option><option value="no">Cría muerta</option></select></Campo>
        <Campo label="Sexo de la cría"><select value={f.sexo_cria} onChange={(e) => set('sexo_cria', e.target.value)}><option value="H">Hembra</option><option value="M">Macho</option><option value="">Sin dato</option></select></Campo>
        <Campo label="Código para registrar la cría"><input value={f.codigo_cria} disabled={f.vivo !== 'si'} onChange={(e) => set('codigo_cria', e.target.value.toUpperCase())} placeholder="opcional" /></Campo>
      </div>
      <Alerta>{env.error}</Alerta><Alerta tipo="ok">{env.ok}</Alerta>
      <button style={{ marginTop: 10 }} disabled={env.enviando}>Registrar</button>
    </form>
  )
}
