import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  ArrowLeftRight,
  ArrowUpRight,
  Bell,
  Boxes,
  ChartNoAxesCombined,
  CircleHelp,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Users,
  Truck,
  ClipboardList,
  Settings,
  ShieldCheck,
  Shirt,
  X,
} from 'lucide-react'
import { api, type User } from './api'

import { CatalogAdmin, UserAdmin } from './CatalogAdmin'
import { DashboardPanel } from './DashboardPanel'
import { InventoryPanel } from './InventoryPanel'
import {
  ReportsPanel,
  SupplierPanel,
  AuditPanel,
  NotificationPanel,
} from './BusinessPanels'

type Page =
  | 'overview'
  | 'products'
  | 'inventory'
  | 'movements'
  | 'alerts'
  | 'reports'
  | 'settings'
  | 'users'
  | 'suppliers'
  | 'audit'
  | 'notifications'
  | 'guide'
const TOKEN_KEY = 'modastock_access_token'
function App() {
  const [token, setToken] = useState<string | null>(() =>
    sessionStorage.getItem(TOKEN_KEY),
  )
  const [user, setUser] = useState<User | null>(null)
  const [page, setPage] = useState<Page>('overview')
  const [mobileOpen, setMobileOpen] = useState(false)
  const [authLoading, setAuthLoading] = useState(Boolean(token))
  const [authError, setAuthError] = useState('')
  const [notice, setNotice] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [registerMode, setRegisterMode] = useState(false)
  const [unread, setUnread] = useState(0)
  const loadNotifications = useCallback(async (accessToken: string) => {
    try {
      const result = await api.notifications(accessToken, 'limit=1')
      setUnread(result.unread)
    } catch {
      setUnread(0)
    }
  }, [])
  const logout = useCallback(() => {
    sessionStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
    setUnread(0)
    setPage('overview')
  }, [])
  useEffect(() => {
    if (!token) {
      setAuthLoading(false)
      return
    }
    let active = true
    api
      .me(token)
      .then((profile) => {
        if (active) {
          setUser(profile)
          void loadNotifications(token)
        }
      })
      .catch(() => {
        if (active) logout()
      })
      .finally(() => {
        if (active) setAuthLoading(false)
      })
    return () => {
      active = false
    }
  }, [token, loadNotifications, logout])

  useEffect(() => {
    if (!token) return
    void loadNotifications(token)
    const timer = setInterval(() => void loadNotifications(token), 30000)
    return () => clearInterval(timer)
  }, [page, token, loadNotifications])
  const doAuth = async (event: FormEvent) => {
    event.preventDefault()
    setAuthError('')
    setAuthLoading(true)
    try {
      if (registerMode) await api.register(fullName, email, password)
      const result = await api.login(email, password)
      sessionStorage.setItem(TOKEN_KEY, result.access_token)
      setToken(result.access_token)
      const profile = await api.me(result.access_token)
      setUser(profile)
      await loadNotifications(result.access_token)
    } catch (error) {
      setAuthError(
        error instanceof Error ? error.message : 'No se pudo iniciar sesión',
      )
    } finally {
      setAuthLoading(false)
    }
  }
  useEffect(() => {
    if (!mobileOpen) return
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileOpen(false)
        document.querySelector<HTMLButtonElement>('.menu-toggle')?.focus()
      }
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [mobileOpen])
  if (authLoading && token && !user)
    return (
      <div className="splash" role="status">
        <div className="brand-mark">
          <Shirt />
        </div>
        Preparando tu espacio de trabajo…
      </div>
    )
  if (!token || !user)
    return (
      <main className="auth-shell">
        <section className="auth-visual">
          <div className="auth-brand">
            <span className="brand-mark">
              <Shirt size={23} />
            </span>
            ModaStock
          </div>
          <div className="auth-copy">
            <h1>
              Tu inventario.
              <br />
              <em>En perfecto orden.</em>
            </h1>
            <p>
              Cada prenda, cada talla y cada movimiento de tu tienda en un solo
              lugar.
            </p>
          </div>
        </section>
        <section className="auth-form-wrap">
          <form className="auth-card" onSubmit={doAuth}>
            <h2>
              {registerMode ? 'Crea tu cuenta' : 'Qué bueno verte de nuevo'}
            </h2>
            <p className="muted">
              {registerMode
                ? 'Registra tu acceso al inventario de tu tienda.'
                : 'Ingresa a tu espacio de inventario.'}
            </p>
            {registerMode && (
              <label>
                Nombre completo
                <input
                  autoComplete="name"
                  required
                  minLength={2}
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Tu nombre"
                />
              </label>
            )}
            <label>
              Correo electrónico
              <input
                required
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="nombre@tienda.com"
              />
            </label>
            <label>
              Contraseña
              <input
                required
                minLength={registerMode ? 12 : 1}
                type="password"
                autoComplete={
                  registerMode ? 'new-password' : 'current-password'
                }
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={
                  registerMode ? 'Mínimo 12 caracteres' : 'Tu contraseña'
                }
              />
            </label>
            {authError && (
              <div className="alert error" role="alert">
                {authError}
              </div>
            )}
            <button className="btn primary full" disabled={authLoading}>
              {authLoading
                ? 'Procesando…'
                : registerMode
                  ? 'Crear cuenta'
                  : 'Iniciar sesión'}
              <ArrowUpRight size={17} />
            </button>
            <button
              type="button"
              className="text-button"
              disabled={authLoading}
              onClick={() => {
                setRegisterMode(!registerMode)
                setAuthError('')
              }}
            >
              {registerMode
                ? 'Ya tengo una cuenta · Iniciar sesión'
                : '¿Primera vez aquí? Crear una cuenta'}
            </button>
          </form>
        </section>
      </main>
    )

  const nav = [
    { id: 'overview' as Page, label: 'Resumen', icon: LayoutDashboard },
    { id: 'products' as Page, label: 'Productos', icon: Package },
    { id: 'inventory' as Page, label: 'Inventario', icon: Boxes },
    { id: 'movements' as Page, label: 'Movimientos', icon: ArrowLeftRight },
    { id: 'alerts' as Page, label: 'Alertas', icon: Bell },
    { id: 'reports' as Page, label: 'Reportes', icon: ChartNoAxesCombined },
    { id: 'notifications' as Page, label: 'Notificaciones', icon: Bell },
    ...(['ADMIN', 'MANAGER'].includes(user.role)
      ? [{ id: 'suppliers' as Page, label: 'Proveedores', icon: Truck }]
      : []),
    ...(user.role === 'ADMIN'
      ? [
          { id: 'users' as Page, label: 'Usuarios y roles', icon: Users },
          { id: 'audit' as Page, label: 'Auditoría', icon: ClipboardList },
        ]
      : []),
  ]
  const title = (
    {
      overview: 'Resumen general',
      products: 'Productos',
      inventory: 'Inventario',
      alerts: 'Alertas de inventario',
      movements: 'Movimientos de inventario',
      reports: 'Reportes',
      settings: 'Configuración',
      users: 'Usuarios y roles',
      suppliers: 'Proveedores',
      audit: 'Eventos administrativos',
      notifications: 'Centro de notificaciones',
      guide: 'Guía de usuario',
    } as Record<Page, string>
  )[page]
  return (
    <div className="app-shell">
      {mobileOpen && (
        <button
          className="drawer-shade"
          aria-label="Cerrar navegación"
          onClick={() => setMobileOpen(false)}
        />
      )}
      <aside id="navigation" className={`sidebar ${mobileOpen ? 'open' : ''}`}>
        <div className="side-brand">
          <div className="brand-mark">
            <Shirt size={22} />
          </div>
          <span>ModaStock</span>
          <button
            className="icon-button mobile-close"
            aria-label="Cerrar menú"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>
        <div className="workspace">
          <div className="workspace-avatar">M</div>
          <div>
            <strong>Mi tienda</strong>
            <small>Plan de inventario</small>
          </div>
        </div>
        <div className="nav-label">MENÚ PRINCIPAL</div>
        <nav>
          {nav.map((item) => (
            <button
              key={item.id}
              aria-current={page === item.id ? 'page' : undefined}
              className={`nav-item ${page === item.id ? 'active' : ''}`}
              onClick={() => {
                setPage(item.id)
                setMobileOpen(false)
              }}
            >
              <item.icon size={18} />
              {item.label}
            </button>
          ))}
        </nav>
        <div className="nav-label secondary-label">PREFERENCIAS</div>
        <button
          className={`nav-item ${page === 'settings' ? 'active' : ''}`}
          onClick={() => {
            setPage('settings')
            setMobileOpen(false)
          }}
        >
          <Settings size={18} />
          Configuración
        </button>
        <div className="sidebar-bottom">
          <div className="help-card">
            <div className="help-icon">
              <CircleHelp size={17} />
            </div>
            <button
              onClick={() => {
                setPage('guide')
                setMobileOpen(false)
              }}
            >
              Ver guía <ArrowUpRight size={13} />
            </button>
          </div>
          <div className="profile-row">
            <div className="profile-avatar">
              {user.full_name.slice(0, 1).toUpperCase()}
            </div>
            <div className="profile-info">
              <strong>{user.full_name}</strong>
              <small>{user.role}</small>
            </div>
            <button
              className="icon-button"
              aria-label="Cerrar sesión"
              title="Cerrar sesión"
              onClick={logout}
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <button
            className="icon-button menu-toggle"
            aria-label="Abrir menú"
            aria-expanded={mobileOpen}
            aria-controls="navigation"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={20} />
          </button>
          <div className="breadcrumb">
            ModaStock <span>/</span> <strong>{title}</strong>
          </div>
          <div className="top-actions">
            <div className="status-pill">
              <span /> Sesión activa
            </div>
            <button
              className="icon-button notification"
              title={`Notificaciones sin leer: ${unread}`}
              aria-label={`Notificaciones sin leer: ${unread}`}
              onClick={() => setPage('notifications')}
            >
              <Bell size={18} />
              {unread > 0 && (
                <span className="notification-count">
                  {unread > 99 ? '99+' : unread}
                </span>
              )}
            </button>
            <div className="top-avatar">
              {user.full_name.slice(0, 1).toUpperCase()}
            </div>
          </div>
        </header>
        <main className="content">
          <div key={page} className="page-heading">
            <div>
              <h1>{title}</h1>
              <p className="muted">
                {page === 'overview'
                  ? 'Una mirada rápida al estado de tu tienda.'
                  : page === 'products'
                    ? 'Administra las prendas y referencias de tu catálogo.'
                    : page === 'movements'
                      ? 'Consulta el historial trazable de operaciones.'
                      : page === 'inventory'
                        ? 'Controla el stock y registra movimientos por variante.'
                        : page === 'alerts'
                          ? 'Consulta productos agotados y con stock bajo.'
                          : page === 'reports'
                            ? 'Indicadores disponibles a partir de los datos registrados.'
                            : {
                                settings: 'Revisa los datos de tu cuenta.',
                                users: 'Administra el acceso de tu equipo.',
                                suppliers:
                                  'Consulta y gestiona los proveedores de tu tienda.',
                                audit:
                                  'Revisa la actividad administrativa registrada.',
                                notifications:
                                  'Revisa los avisos de tu tienda.',
                                guide:
                                  'Consulta los pasos para gestionar tu inventario.',
                              }[page]}
              </p>
            </div>
          </div>
          {notice && (
            <div className="alert info">
              {notice}
              <button aria-label="Cerrar aviso" onClick={() => setNotice('')}>
                <X size={15} />
              </button>
            </div>
          )}
          {page === 'overview' && (
            <>
              <div className="welcome-banner">
                <div>
                  <h2>
                    Hola, <em>{user.full_name.split(' ')[0]}.</em>
                  </h2>
                  <p>
                    Consulta las existencias y la actividad reciente de tu
                    tienda.
                  </p>
                  <button
                    className="banner-link"
                    onClick={() => setPage('products')}
                  >
                    Explorar productos <ArrowUpRight size={16} />
                  </button>
                </div>
              </div>
              <DashboardPanel
                token={token}
                onProducts={() => setPage('products')}
                onReports={() => setPage('reports')}
                onAlerts={() => setPage('alerts')}
                onMovements={() => setPage('movements')}
              />
            </>
          )}
          {page === 'products' && (
            <CatalogAdmin
              token={token}
              user={user}
              onChanged={() => void loadNotifications(token)}
            />
          )}
          {page === 'users' && <UserAdmin token={token} user={user} />}
          {(['inventory', 'movements', 'alerts'] as Page[]).includes(page) && (
            <InventoryPanel
              token={token}
              user={user}
              initialTab={
                page === 'movements'
                  ? 'history'
                  : page === 'alerts'
                    ? 'alerts'
                    : 'stock'
              }
              onChanged={() => void loadNotifications(token)}
            />
          )}
          {page === 'reports' && <ReportsPanel token={token} user={user} />}
          {page === 'suppliers' && ['ADMIN', 'MANAGER'].includes(user.role) && (
            <SupplierPanel token={token} />
          )}
          {page === 'audit' && user.role === 'ADMIN' && (
            <AuditPanel token={token} />
          )}
          {page === 'notifications' && (
            <NotificationPanel
              token={token}
              onChanged={() => void loadNotifications(token)}
              onInventory={() => setPage('alerts')}
            />
          )}
          {page === 'guide' && (
            <section className="panel admin-panel">
              <h2>Cómo usar ModaStock</h2>
              <ol className="user-guide">
                <li>
                  En Productos, registra la referencia, talla y color. Los
                  administradores y gestores pueden editar el catálogo.
                </li>
                <li>
                  En Inventario, busca el SKU, elige Movimiento, indica cantidad
                  y motivo y confirma. Revisa el historial antes de repetir una
                  operación con resultado incierto.
                </li>
                <li>
                  Los gestores pueden registrar conteos físicos, configurar
                  mínimos y conciliar el historial con el saldo.
                </li>
                <li>
                  En Reportes, consulta existencias y movimientos; ADMIN y
                  MANAGER pueden descargar PDF y CSV.
                </li>
                <li>
                  Consulta el centro de notificaciones para stock bajo o
                  agotado. Los proveedores y auditoría aparecen según tu rol.
                </li>
              </ol>
              <a
                href="https://github.com/Shajs23224224/ModaStock/blob/main/docs/fase-14/07-validacion-actas-guia.md"
                target="_blank"
                rel="noopener noreferrer"
              >
                Manual completo de uso
              </a>
            </section>
          )}
          {page === 'settings' && (
            <section className="panel settings-panel">
              <div className="panel-head">
                <div>
                  <h3>Cuenta y seguridad</h3>
                  <p>Información de tu sesión actual</p>
                </div>
                <ShieldCheck size={21} />
              </div>
              <div className="setting-line">
                <span>Nombre</span>
                <strong>{user.full_name}</strong>
              </div>
              <div className="setting-line">
                <span>Correo</span>
                <strong>{user.email}</strong>
              </div>
              <div className="setting-line">
                <span>Rol</span>
                <strong className="role-tag">{user.role}</strong>
              </div>
              <div className="setting-line">
                <span>Estado</span>
                <strong className="active-tag">Activo</strong>
              </div>
              <button className="btn outline" onClick={logout}>
                <LogOut size={16} /> Cerrar sesión
              </button>
            </section>
          )}
          <footer className="footer">
            <span>© 2026 ModaStock</span>
          </footer>
        </main>
      </div>
    </div>
  )
}
export default App
