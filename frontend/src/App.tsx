import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ArrowLeftRight, ArrowUpRight, Bell, Boxes, ChartNoAxesCombined, ChevronDown, CircleHelp, LayoutDashboard, LogOut, Menu, Package, Users, Truck, ClipboardList, Settings, ShieldCheck, Shirt, Sparkles, X } from 'lucide-react'
import { api, type User } from './api'

import { CatalogAdmin, UserAdmin } from './CatalogAdmin'
import { InventoryPanel } from './InventoryPanel'
import { DashboardPanel,ReportsPanel,SupplierPanel,AuditPanel,NotificationPanel } from './BusinessPanels'

type Page = 'overview' | 'products' | 'inventory' | 'movements' | 'alerts' | 'reports' | 'settings' | 'users' | 'suppliers' | 'audit' | 'notifications'
const TOKEN_KEY = 'modastock_access_token'
function App() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(TOKEN_KEY))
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
  const [unread,setUnread]=useState(0)
  const loadNotifications=useCallback(async(accessToken:string)=>{try{const result=await api.notifications(accessToken,'limit=1');setUnread(result.unread)}catch{setUnread(0)}},[])
  const logout = useCallback(()=>{sessionStorage.removeItem(TOKEN_KEY);setToken(null);setUser(null);setUnread(0);setPage('overview')},[])
  useEffect(() => {
    if (!token) { setAuthLoading(false); return }
    let active = true
    api.me(token).then(profile => { if (active) { setUser(profile); void loadNotifications(token) } })
      .catch(() => { if (active) logout() }).finally(() => { if (active) setAuthLoading(false) })
    return () => { active = false }
  }, [token, loadNotifications, logout])

  useEffect(()=>{if(!token)return;void loadNotifications(token);const timer=setInterval(()=>void loadNotifications(token),30000);return()=>clearInterval(timer)},[page,token,loadNotifications])
  const doAuth = async (event: FormEvent) => {
    event.preventDefault(); setAuthError(''); setAuthLoading(true)
    try {
      if (registerMode) await api.register(fullName, email, password)
      const result = await api.login(email, password)
      sessionStorage.setItem(TOKEN_KEY, result.access_token); setToken(result.access_token)
      const profile = await api.me(result.access_token); setUser(profile); await loadNotifications(result.access_token)
    } catch (error) { setAuthError(error instanceof Error ? error.message : 'No se pudo iniciar sesión') }
    finally { setAuthLoading(false) }
  }
  if (authLoading) return <div className="splash"><div className="brand-mark"><Shirt size={24}/></div><span>Preparando tu espacio de trabajo…</span></div>
  if (!token || !user) return <main className="auth-shell"><section className="auth-visual"><div className="auth-brand"><div className="brand-mark"><Shirt size={23}/></div><span>modastock</span></div><div className="auth-copy"><span className="eyebrow light">CONTROL DE INVENTARIO, CON ESTILO</span><h1>Tu inventario.<br/>En perfecto orden.</h1><p>Una visión clara de cada prenda, cada variante y cada movimiento de tu negocio.</p><div className="auth-stat"><div className="stat-icon"><Boxes size={19}/></div><div><strong>Todo en un solo lugar</strong><small>Productos · Tallas · Colores · Existencias</small></div></div></div><div className="auth-foot">MODASTOCK © 2026</div></section><section className="auth-form-wrap"><form className="auth-card" onSubmit={doAuth}><span className="eyebrow">BIENVENIDO A MODASTOCK</span><h2>{registerMode ? 'Crea tu cuenta' : 'Qué bueno verte de nuevo'}</h2><p className="muted">{registerMode ? 'Registra tu acceso al espacio de inventario.' : 'Ingresa tus datos para continuar.'}</p>{registerMode && <label>Nombre completo<input required minLength={2} value={fullName} onChange={e=>setFullName(e.target.value)} placeholder="Tu nombre"/></label>}<label>Correo electrónico<input required type="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="nombre@tienda.com"/></label><label>Contraseña<input required minLength={registerMode ? 12 : 1} type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder={registerMode ? 'Mínimo 12 caracteres' : 'Tu contraseña'}/></label>{authError && <div className="alert error">{authError}</div>}<button className="btn primary full" disabled={authLoading}>{authLoading ? 'Procesando…' : registerMode ? 'Crear cuenta' : 'Iniciar sesión'}<ArrowUpRight size={17}/></button><button type="button" className="text-button" onClick={()=>{setRegisterMode(!registerMode);setAuthError('')}}>{registerMode ? 'Ya tengo una cuenta · Iniciar sesión' : '¿Primera vez aquí? Crear una cuenta'}</button><div className="secure-note"><ShieldCheck size={15}/> Acceso protegido con autenticación segura</div></form></section></main>

  const nav = [{ id:'overview' as Page, label:'Resumen', icon:LayoutDashboard },{ id:'products' as Page,label:'Productos',icon:Package },{ id:'inventory' as Page,label:'Inventario',icon:Boxes },{ id:'movements' as Page,label:'Movimientos',icon:ArrowLeftRight },{ id:'alerts' as Page,label:'Alertas',icon:Bell },{ id:'reports' as Page,label:'Reportes',icon:ChartNoAxesCombined },{ id:'notifications' as Page,label:'Notificaciones',icon:Bell },...(['ADMIN','MANAGER'].includes(user.role)?[{id:'suppliers' as Page,label:'Proveedores',icon:Truck}]:[]),...(user.role==='ADMIN'?[{id:'users' as Page,label:'Usuarios y roles',icon:Users},{id:'audit' as Page,label:'Auditoría',icon:ClipboardList}]:[])]
  const title = ({overview:'Resumen general',products:'Productos',inventory:'Inventario',alerts:'Alertas de inventario',movements:'Movimientos de inventario',reports:'Reportes',settings:'Configuración',users:'Usuarios y roles',suppliers:'Proveedores',audit:'Eventos administrativos',notifications:'Centro de notificaciones'} as Record<Page,string>)[page]
  return <div className="app-shell"><aside className={`sidebar ${mobileOpen?'open':''}`}><div className="side-brand"><div className="brand-mark"><Shirt size={22}/></div><span>modastock</span><button className="icon-button mobile-close" onClick={()=>setMobileOpen(false)}><X size={18}/></button></div><div className="workspace"><div className="workspace-avatar">M</div><div><strong>Mi tienda</strong><small>Plan de inventario</small></div><ChevronDown size={15}/></div><div className="nav-label">MENÚ PRINCIPAL</div><nav>{nav.map(item=><button key={item.id} className={`nav-item ${page===item.id?'active':''}`} onClick={()=>{setPage(item.id);setMobileOpen(false)}}><item.icon size={18}/>{item.label}</button>)}</nav><div className="nav-label secondary-label">PREFERENCIAS</div><button className={`nav-item ${page==='settings'?'active':''}`} onClick={()=>setPage('settings')}><Settings size={18}/>Configuración</button><div className="sidebar-bottom"><div className="help-card"><div className="help-icon"><CircleHelp size={17}/></div><strong>¿Necesitas ayuda?</strong><p>Consulta la guía de uso de ModaStock.</p><button onClick={()=>setNotice('La documentación de usuario estará disponible en la fase de documentación.')}>Ver guía <ArrowUpRight size={13}/></button></div><div className="profile-row"><div className="profile-avatar">{user.full_name.slice(0,1).toUpperCase()}</div><div className="profile-info"><strong>{user.full_name}</strong><small>{user.role}</small></div><button className="icon-button" title="Cerrar sesión" onClick={logout}><LogOut size={17}/></button></div></div></aside><div className="main-area"><header className="topbar"><button className="icon-button menu-toggle" onClick={()=>setMobileOpen(true)}><Menu size={20}/></button><div className="breadcrumb">ModaStock <span>/</span> <strong>{title}</strong></div><div className="top-actions"><div className="status-pill"><span/> Sistema conectado</div><button className="icon-button notification" title={`Notificaciones sin leer: ${unread}`} aria-label={`Notificaciones sin leer: ${unread}`} onClick={()=>setPage('notifications')}><Bell size={18}/>{unread>0&&<span className="notification-count">{unread>99?'99+':unread}</span>}</button><div className="top-avatar">{user.full_name.slice(0,1).toUpperCase()}</div></div></header><main className="content"><div className="page-heading"><div><span className="eyebrow">PANEL DE CONTROL</span><h1>{title}</h1><p className="muted">{page==='overview'?'Una mirada rápida al estado de tu tienda.':page==='products'?'Administra las prendas y referencias de tu catálogo.':page==='movements'?'Consulta el historial trazable de operaciones.':page==='inventory'?'Controla el stock y registra movimientos por variante.':page==='alerts'?'Consulta productos agotados y con stock bajo.':page==='reports'?'Indicadores disponibles a partir de los datos registrados.':'Preferencias de tu espacio de trabajo.'}</p></div></div>{notice && <div className="alert info">{notice}<button onClick={()=>setNotice('')}><X size={15}/></button></div>}
  {page==='overview' && <><div className="welcome-banner"><div><span className="eyebrow light">TU NEGOCIO, BAJO CONTROL</span><h2>Hola, {user.full_name.split(' ')[0]} <Sparkles size={20}/></h2><p>Todo empieza con un inventario organizado. Aquí tienes el estado actual de tu catálogo.</p><button className="banner-link" onClick={()=>setPage('products')}>Explorar productos <ArrowUpRight size={15}/></button></div><div className="banner-art"><div className="art-circle"><Shirt size={68} strokeWidth={1.1}/></div><div className="art-tag">NEW<br/>COLLECTION</div></div></div><DashboardPanel token={token} onProducts={()=>setPage('products')} onReports={()=>setPage('reports')}/></>}
  {page==='products' && <CatalogAdmin token={token} user={user} onChanged={()=>void loadNotifications(token)}/>}
  {page==='users' && <UserAdmin token={token} user={user}/>}
  {(['inventory','movements','alerts'] as Page[]).includes(page)&&<InventoryPanel token={token} user={user} initialTab={page==='movements'?'history':page==='alerts'?'alerts':'stock'} onChanged={()=>void loadNotifications(token)}/>}
  {page==='reports'&&<ReportsPanel token={token} user={user}/>}
  {page==='suppliers'&&['ADMIN','MANAGER'].includes(user.role)&&<SupplierPanel token={token}/>}
  {page==='audit'&&user.role==='ADMIN'&&<AuditPanel token={token}/>}
  {page==='notifications'&&<NotificationPanel token={token} onChanged={()=>void loadNotifications(token)} onInventory={()=>setPage('alerts')}/>}
  {page==='settings' && <section className="panel settings-panel"><div className="panel-head"><div><h3>Cuenta y seguridad</h3><p>Información de tu sesión actual</p></div><ShieldCheck size={21}/></div><div className="setting-line"><span>Nombre</span><strong>{user.full_name}</strong></div><div className="setting-line"><span>Correo</span><strong>{user.email}</strong></div><div className="setting-line"><span>Rol</span><strong className="role-tag">{user.role}</strong></div><div className="setting-line"><span>Estado</span><strong className="active-tag">Activo</strong></div><button className="btn outline" onClick={logout}><LogOut size={16}/> Cerrar sesión</button></section>}
  <footer className="footer"><span>© 2026 ModaStock</span><span>Hecho para gestionar mejor.</span></footer></main></div></div>
}
export default App
