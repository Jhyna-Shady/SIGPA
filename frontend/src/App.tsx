import { Navigate, NavLink, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Admin from './pages/Admin'
import Alpacas from './pages/Alpacas'
import DSS from './pages/DSS'
import Ficha from './pages/Ficha'
import Inicio from './pages/Inicio'
import Login from './pages/Login'
import Produccion from './pages/Produccion'
import Reportes from './pages/Reportes'
import Reproduccion from './pages/Reproduccion'
import Sanidad from './pages/Sanidad'

const ROL_TXT: Record<string, string> = {
  productor: 'Productor', tecnico: 'Técnico veterinario', administrador: 'Administrador',
  directivo: 'Directivo', sistemas: 'Responsable del sistema',
}

export default function App() {
  const { usuario, cargando, salir, puede } = useAuth()
  if (cargando) return <p style={{ padding: 24 }}>Cargando…</p>
  if (!usuario) return (
    <Routes>
      <Route path="*" element={<Login />} />
    </Routes>
  )
  const enlaces: [string, string, string][] = [
    ['/', 'Inicio', ''],
    ['/alpacas', 'Alpacas', 'alpaca.ver'],
    ['/sanidad', 'Sanidad', 'sanidad.ver'],
    ['/reproduccion', 'Reproducción', 'reproduccion.ver'],
    ['/produccion', 'Producción de fibra', 'produccion.ver'],
  ]
  const gestion: [string, string, string][] = [
    ['/reportes', 'Reportes MIS', 'reportes.ver'],
    ['/dss', 'Soporte a decisiones', 'dss.ver'],
    ['/admin', 'Administración', 'auditoria.ver'],
  ]
  const nav = (items: [string, string, string][]) => items.filter(([, , p]) => !p || puede(p))
    .map(([to, txt]) => <NavLink key={to} to={to} end={to === '/'}>{txt}</NavLink>)
  const navGestion = nav(gestion)
  return (
    <div className="layout">
      <aside className="side">
        <div className="marca">SIGPA<small>Asociación Alpaquera Simulada de Puno</small></div>
        <nav>
          <div className="sec">Operación (TPS)</div>
          {nav(enlaces)}
          {navGestion.length > 0 && <div className="sec">Gestión</div>}
          {navGestion}
        </nav>
        <div className="pie">
          <div><strong>{usuario.nombre}</strong></div>
          <div className="small" style={{ color: '#c9bba9' }}>{ROL_TXT[usuario.rol]} · {usuario.username}</div>
          <button onClick={salir}>Cerrar sesión</button>
        </div>
      </aside>
      <main>
        <div className="banda">Prototipo académico con datos sintéticos. No realiza diagnósticos veterinarios ni representa una asociación real.</div>
        <Routes>
          <Route path="/" element={<Inicio />} />
          <Route path="/alpacas" element={<Alpacas />} />
          <Route path="/alpacas/:id" element={<Ficha />} />
          <Route path="/sanidad" element={<Sanidad />} />
          <Route path="/reproduccion" element={<Reproduccion />} />
          <Route path="/produccion" element={<Produccion />} />
          <Route path="/reportes" element={<Reportes />} />
          <Route path="/dss" element={<DSS />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </main>
    </div>
  )
}
