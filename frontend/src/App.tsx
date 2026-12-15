import { useEffect, useState } from 'react'
import { Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { ChartColumn, HeartPulse, House, LogOut, Menu, PawPrint, Scale, Scissors, ShieldCheck, Syringe, X, type LucideIcon } from 'lucide-react'
import { useAuth } from './auth'
import { ROL_TXT } from './roles'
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

type Item = { to: string; txt: string; desc: string; permiso: string; Icono: LucideIcon }

const OPERACION: Item[] = [
  { to: '/', txt: 'Inicio', desc: 'Tareas e indicadores clave', permiso: '', Icono: House },
  { to: '/alpacas', txt: 'Alpacas', desc: 'Nivel 1 · TPS · Fichas', permiso: 'alpaca.ver', Icono: PawPrint },
  { to: '/sanidad', txt: 'Sanidad', desc: 'Nivel 1 · TPS · Vacunas', permiso: 'sanidad.ver', Icono: Syringe },
  { to: '/reproduccion', txt: 'Reproducción', desc: 'Nivel 1 · TPS · Empadres', permiso: 'reproduccion.ver', Icono: HeartPulse },
  { to: '/produccion', txt: 'Producción de fibra', desc: 'Nivel 1 · TPS · Esquilas', permiso: 'produccion.ver', Icono: Scissors },
]
const GESTION: Item[] = [
  { to: '/reportes', txt: 'Tablero de indicadores', desc: 'Nivel 2 · MIS · KPI', permiso: 'reportes.ver', Icono: ChartColumn },
  { to: '/dss', txt: 'Priorizar revisiones', desc: 'Nivel 3 · DSS · Multicriterio', permiso: 'dss.ver', Icono: Scale },
  { to: '/admin', txt: 'Administración', desc: 'Usuarios y auditoría', permiso: 'auditoria.ver', Icono: ShieldCheck },
]

export default function App() {
  const { usuario, cargando, salir, puede } = useAuth()
  const [menu, setMenu] = useState(false)
  const loc = useLocation()
  useEffect(() => setMenu(false), [loc.pathname])

  if (cargando) return <p style={{ padding: 24 }}>Cargando…</p>
  if (!usuario) return <Routes><Route path="*" element={<Login />} /></Routes>

  const nav = (items: Item[]) => items.filter((i) => !i.permiso || puede(i.permiso)).map((i) => (
    <NavLink key={i.to} to={i.to} end={i.to === '/'}><i.Icono size={18} aria-hidden /><span>{i.txt}<span className="nav-desc">{i.desc}</span></span></NavLink>
  ))
  const navGestion = nav(GESTION)
  const titulo = [...OPERACION, ...GESTION].find((i) => i.to !== '/' && loc.pathname.startsWith(i.to))?.txt ?? 'Inicio'

  return (
    <>
      <header className="topbar">
        <strong>SIGPA · {titulo}</strong>
        <button onClick={() => setMenu(!menu)} aria-expanded={menu} aria-controls="menu-principal" aria-label={menu ? 'Cerrar menú' : 'Abrir menú'}>{menu ? <X size={20} /> : <Menu size={20} />}</button>
      </header>
      <div className="layout">
        <aside className={`side ${menu ? 'abierto' : ''}`} id="menu-principal">
          <div className="marca"><div className="logo"><PawPrint size={22} /></div><div><strong>SIGPA · AASP</strong><small>Gestión alpaquera · Puno</small></div></div>
          <nav>
            <div className="sec">Trabajo diario</div>
            {nav(OPERACION)}
            {navGestion.length > 0 && <div className="sec">Gestión</div>}
            {navGestion}
          </nav>
          <div className="pie">
            <div className="quien">
              <div className="avatar" aria-hidden>{usuario.nombre.split(' ').map((p) => p[0]).slice(0, 2).join('')}</div>
              <div style={{ minWidth: 0 }}><strong style={{ color: '#fff', display: 'block', fontSize: '.84rem' }}>{usuario.nombre}</strong>
                <span className="rol-chip">{ROL_TXT[usuario.rol]}</span></div>
            </div>
            <button onClick={salir}><LogOut size={16} /> Cerrar sesión</button>
          </div>
        </aside>
        <main>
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
    </>
  )
}
