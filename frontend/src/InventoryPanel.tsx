import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { api, ApiError, type VariantInventory, type MovementHistory, type MovementWrite, type StockSummary, type Reconciliation, type CatalogOption, type User } from './api'
import { SupplierPicker } from "./BusinessPanels"
import { countAdjustment, dateBoundary, makePending, MAX_STOCK, type PendingMovement } from './inventoryLogic'

type Tab = 'stock'|'history'|'reconciliation'|'alerts'
type MoveKind = 'IN'|'OUT'|'INCREASE'|'DECREASE'|'COUNT'
const PAGE_SIZE=20
const messageOf=(e:unknown)=>e instanceof Error?e.message:'No se pudo completar la operación.'
const typeLabel=(m:{movement_type:string;adjustment_direction?:string|null})=>m.movement_type==='IN'?'Entrada':m.movement_type==='OUT'?'Salida':m.adjustment_direction==='INCREASE'?'Ajuste +':'Ajuste −'
const number=(n:number)=>n.toLocaleString('es-CO')

function Modal({title,children,onClose}:{title:string;children:ReactNode;onClose:()=>void}){return <div className="modal-backdrop"><section className="modal admin-modal" role="dialog" aria-modal="true" aria-label={title}><div className="modal-head"><h2>{title}</h2><button className="btn outline" onClick={onClose}>Cerrar</button></div>{children}</section></div>}
function Pager({page,count,onChange}:{page:number;count:number;onChange:(n:number)=>void}){return <div className="admin-pager"><button className="btn outline" disabled={page===0} onClick={()=>onChange(page-1)}>Anterior</button><span>Página {page+1}</span><button className="btn outline" disabled={count<PAGE_SIZE} onClick={()=>onChange(page+1)}>Siguiente</button></div>}
function SelectOption({label,items,value,onChange}:{label:string;items:CatalogOption[];value:string;onChange:(v:string)=>void}){return <label>{label}<select value={value} onChange={e=>onChange(e.target.value)}><option value="">Todas</option>{items.map(i=><option key={i.id} value={i.id}>{i.name}</option>)}</select></label>}
function StockState({item}:{item:VariantInventory}){return <span className={`stock-status ${item.out_of_stock?'out':item.low_stock?'low':'ok'}`}>{item.out_of_stock?'Agotado':item.low_stock?'Stock bajo':'Disponible'}</span>}

export function InventoryPanel({token,user,initialTab='stock',onChanged}:{token:string;user:User;initialTab?:Tab;onChanged:()=>void}){
  const manager=['ADMIN','MANAGER'].includes(user.role)
  const [tab,setTab]=useState<Tab>(initialTab)
  const [stock,setStock]=useState<VariantInventory[]>([])
  const [history,setHistory]=useState<MovementHistory[]>([])
  const [reconciliation,setReconciliation]=useState<Reconciliation[]>([])
  const [summary,setSummary]=useState<StockSummary|null>(null)
  const [sizes,setSizes]=useState<CatalogOption[]>([])
  const [colors,setColors]=useState<CatalogOption[]>([])
  const [query,setQuery]=useState('')
  const [size,setSize]=useState('')
  const [color,setColor]=useState('')
  const [status,setStatus]=useState('all')
  const [movementType,setMovementType]=useState('')
  const [actor,setActor]=useState('')
  const [from,setFrom]=useState('')
  const [to,setTo]=useState('')
  const [discrepancies,setDiscrepancies]=useState(false)
  const [page,setPage]=useState(0)
  const [refresh,setRefresh]=useState(0)
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  const [success,setSuccess]=useState('')
  const [selected,setSelected]=useState<VariantInventory|null>(null)
  const [action,setAction]=useState<MoveKind>('IN')
  const [qty,setQty]=useState('1')
  const [reason,setReason]=useState('')
  const [reference,setReference]=useState('')
  const [supplier,setSupplier]=useState('')
  const [minimum,setMinimum]=useState<VariantInventory|null>(null)
  const [minimumValue,setMinimumValue]=useState('0')
  const [busy,setBusy]=useState(false)
  const pendingKey='modastock_pending_movement_'+user.id
  const [pending,setPending]=useState<PendingMovement|null>(()=>{try{return JSON.parse(sessionStorage.getItem(pendingKey)||'null') as PendingMovement|null}catch{return null}})
  const inFlight=useRef(false)
  function switchTab(t:Tab){setTab(t);setPage(0);setQuery('');setError('')}
  useEffect(()=>{setTab(initialTab);setPage(0);setQuery('')},[initialTab])
  useEffect(()=>{let active=true;Promise.all([api.sizes(token),api.colors(token)]).then(([s,c])=>{if(active){setSizes(s);setColors(c)}}).catch(e=>{if(active)setError(messageOf(e))});return()=>{active=false}},[token])
  useEffect(()=>{let active=true;api.inventorySummary(token).then(s=>{if(active)setSummary(s)}).catch(e=>{if(active)setError(messageOf(e))});return()=>{active=false}},[token,refresh])
  useEffect(()=>{
    let active=true;setLoading(true);setError('')
    const params=new URLSearchParams({limit:String(PAGE_SIZE),offset:String(page*PAGE_SIZE)})
    if(query.trim())params.set('q',query.trim())
    async function load(){
      if(tab==='history'){
        if(movementType)params.set('movement_type',movementType)
        if(actor.trim())params.set('user_q',actor.trim())
        if(from&&to&&from>to)throw new Error('La fecha inicial debe ser anterior o igual a la final.')
        if(from)params.set('start_at',dateBoundary(from))
        if(to)params.set('end_at',dateBoundary(to,true))
        const rows=await api.history(token,params.toString());if(active)setHistory(rows)
      }else if(tab==='reconciliation'){
        if(discrepancies)params.set('discrepancies_only','true')
        const rows=await api.reconciliation(token,params.toString());if(active)setReconciliation(rows)
      }else{
        if(size)params.set('size_id',size)
        if(color)params.set('color_id',color)
        params.set('stock_status',tab==='alerts'?'alert':status)
        const rows=await api.stock(token,params.toString());if(active)setStock(rows)
      }
    }
    load().catch(e=>{if(active){setError(messageOf(e));setStock([]);setHistory([]);setReconciliation([])}}).finally(()=>{if(active)setLoading(false)})
    return()=>{active=false}
  },[token,tab,query,size,color,status,movementType,actor,from,to,discrepancies,page,refresh])
  function changed(){setRefresh(n=>n+1);onChanged()}
  function persist(p:PendingMovement|null){
    if(p)sessionStorage.setItem(pendingKey,JSON.stringify(p))
    else sessionStorage.removeItem(pendingKey)
    setPending(p)
  }
  async function send(p:PendingMovement){
    if(inFlight.current)return
    inFlight.current=true;setBusy(true);setError('');setSuccess('')
    try{
      persist(p)
      const completed=await api.createMovement(token,p.data,p.key)
      persist(null);setSelected(null);setSuccess(`Movimiento confirmado. Saldo: ${number(completed.stock_after)} unidades.`);changed()
    }catch(e){
      if(e instanceof ApiError && [400,404,409,422].includes(e.status)){persist(null);setSelected(null);changed()}
      setError(messageOf(e))
    }finally{setBusy(false);inFlight.current=false}
  }
  function openMove(v:VariantInventory,k:MoveKind='IN'){setSelected(v);setAction(k);setQty(k==='COUNT'?String(v.quantity):'1');setReason('');setReference('');setSupplier('');setError('');setSuccess('')}
  function submitMove(e:FormEvent){
    e.preventDefault();if(!selected||pending||inFlight.current)return
    try{
      const quantity=Number(qty)
      if(!qty.trim()||!Number.isInteger(quantity)||quantity<0||quantity>MAX_STOCK||!reason.trim())throw new Error('Indica una cantidad entera válida y un motivo.')
      let data:MovementWrite|null
      if(action==='COUNT'){
        data=countAdjustment(selected.id,selected.quantity,quantity,reason)
        if(!data){setSelected(null);setSuccess('El conteo coincide con el saldo consultado; no se registró ningún movimiento.');changed();return}
      }else{
        if(quantity===0)throw new Error('La cantidad debe ser mayor que cero.')
        data={variant_id:selected.id,movement_type:action==='IN'||action==='OUT'?action:'ADJUSTMENT',quantity,reason:reason.trim(),
          ...(action==='INCREASE'||action==='DECREASE'?{adjustment_direction:action,expected_stock:selected.quantity}:{} )}
      }
      data.reference=reference.trim()||null
      if(action==="IN"&&supplier)data.supplier_id=supplier
      void send(makePending(data))
    }catch(e){setError(messageOf(e))}
  }
  async function saveMinimum(e:FormEvent){
    e.preventDefault();if(!minimum||inFlight.current)return
    const n=Number(minimumValue)
    if(!minimumValue.trim()||!Number.isInteger(n)||n<0||n>MAX_STOCK){setError('El mínimo debe ser un número entero no negativo.');return}
    inFlight.current=true;setBusy(true);setError('')
    try{await api.updateMinimumStock(token,minimum.id,n);setMinimum(null);setSuccess('Umbral actualizado.');changed()}catch(e){setError(messageOf(e))}finally{setBusy(false);inFlight.current=false}
  }
  const errorNotice=error&&<div className="alert error" role="alert">{error}</div>
  const count=tab==='history'?history.length:tab==='reconciliation'?reconciliation.length:stock.length
  const canMove=['ADMIN','MANAGER','STAFF'].includes(user.role)
  return <div className="inventory-space">
    {summary&&<div className="stats-grid inventory-stats">{[{label:'Variantes activas',value:summary.variants},{label:'Unidades disponibles',value:summary.units},{label:'Stock bajo',value:summary.low_stock},{label:'Agotadas',value:summary.out_of_stock}].map(s=><div key={s.label} className="stat-card"><span>{s.label}</span><strong>{number(s.value)}</strong></div>)}</div>}
    <section className="panel admin-panel">
      <div className="admin-tabs">{([{id:'stock',label:'Existencias'},{id:'history',label:'Historial'},{id:'alerts',label:'Alertas'},...(manager?[{id:'reconciliation',label:'Conciliación'}]:[])] as {id:Tab;label:string}[]).map(t=><button key={t.id} className={`btn ${tab===t.id?'primary':'outline'}`} onClick={()=>switchTab(t.id)}>{t.label}</button>)}<button className="btn outline" onClick={()=>setRefresh(n=>n+1)}>Actualizar</button></div>
      {errorNotice}{success&&<div role="status" className="alert success">{success}</div>}
      {pending&&<div className="alert info" role="status"><div><strong>Movimiento con confirmación pendiente.</strong><p>Se conservaron los datos y la clave de operación para evitar que un reintento duplique el movimiento. Cantidad: {pending.data.quantity}; motivo: {pending.data.reason}.</p></div><button className="btn primary" disabled={busy} onClick={()=>void send(pending)}>Reintentar misma operación</button><button className="btn outline" disabled={busy} onClick={()=>{if(window.confirm('Comprueba el historial antes de retirar esta solicitud. ¿Deseas dejar de reintentar este movimiento?')){persist(null);setSelected(null);setSuccess('Solicitud retirada localmente. Esto no revierte un movimiento ya confirmado.');changed()}}}>Retirar solicitud</button></div>}
      <div className="admin-toolbar"><label>Buscar producto, referencia o SKU<input maxLength={100} value={query} onChange={e=>{setQuery(e.target.value);setPage(0)}}/></label>
      {(tab==='stock'||tab==='alerts')&&<><SelectOption label="Talla" items={sizes} value={size} onChange={v=>{setSize(v);setPage(0)}}/><SelectOption label="Color" items={colors} value={color} onChange={v=>{setColor(v);setPage(0)}}/>{tab==='stock'&&<label>Estado<select value={status} onChange={e=>{setStatus(e.target.value);setPage(0)}}><option value="all">Todos</option><option value="available">Disponible</option><option value="low">Stock bajo</option><option value="out">Agotado</option><option value="alert">Todas las alertas</option></select></label>}</>}
      {tab==='history'&&<><label>Tipo<select value={movementType} onChange={e=>{setMovementType(e.target.value);setPage(0)}}><option value="">Todos</option><option value="IN">Entradas</option><option value="OUT">Salidas</option><option value="ADJUSTMENT">Ajustes</option></select></label><label>Responsable<input maxLength={100} value={actor} onChange={e=>{setActor(e.target.value);setPage(0)}}/></label><label>Desde<input type="date" value={from} onChange={e=>{setFrom(e.target.value);setPage(0)}}/></label><label>Hasta<input type="date" value={to} onChange={e=>{setTo(e.target.value);setPage(0)}}/></label><button className="btn primary" onClick={()=>switchTab('stock')}>Registrar movimiento</button></>}
      {tab==='reconciliation'&&<label className="admin-check"><input type="checkbox" checked={discrepancies} onChange={e=>{setDiscrepancies(e.target.checked);setPage(0)}}/> Solo diferencias</label>}</div>
      {tab==='alerts'&&<p className="muted">El stock agotado se muestra siempre. El stock bajo de productos no agotados depende del mínimo configurado por variante; cero desactiva ese umbral.</p>}
      {tab==='reconciliation'&&<p className="muted">Compara el saldo almacenado con la suma neta del historial desde cero. Las diferencias deben investigarse; esta consulta no modifica el inventario. Para un conteo físico, usa la acción Conteo en Existencias.</p>}
      {loading?<p role="status">Cargando información…</p>:count===0?<p>No hay resultados para estos filtros.</p>:
      tab==='history'?<div className="table-wrap"><table><thead><tr><th>Fecha y hora</th><th>Producto / SKU</th><th>Tipo</th><th>Cantidad</th><th>Antes → después</th><th>Responsable</th><th>Motivo / referencia</th></tr></thead><tbody>{history.map(m=><tr key={m.id}><td>{new Date(m.created_at.endsWith('Z')||/[+-]\d\d:\d\d$/.test(m.created_at)?m.created_at:m.created_at+'Z').toLocaleString('es-CO')}</td><td>{m.product_name}<small className="inv-detail">{m.sku} · {m.size_name}/{m.color_name}</small></td><td>{typeLabel(m)}</td><td>{number(m.quantity)}</td><td>{number(m.stock_before)} → {number(m.stock_after)}</td><td>{m.user_name}</td><td>{m.reason}<small className="inv-detail">{m.reference||''}</small>{m.supplier_name&&<small className="inv-detail">Proveedor: {m.supplier_name}</small>}</td></tr>)}</tbody></table></div>:
      tab==='reconciliation'?<div className="table-wrap"><table><thead><tr><th>Producto / SKU</th><th>Saldo</th><th>Historial neto</th><th>Diferencia</th><th>Movimientos</th><th>Control</th></tr></thead><tbody>{reconciliation.map(r=><tr key={r.variant_id}><td>{r.product_name}<small className="inv-detail">{r.sku} · {r.size_name}/{r.color_name}</small></td><td>{r.quantity===null?'Sin saldo':number(r.quantity)}</td><td>{number(r.ledger_quantity)}</td><td>{r.difference===null?'—':number(r.difference)}</td><td>{number(r.movement_count)}</td><td><span className={`stock-status ${r.consistent?'ok':'out'}`}>{r.consistent?'Coincide':'Revisar'}</span></td></tr>)}</tbody></table></div>:
      <div className="table-wrap"><table><thead><tr><th>Producto / SKU</th><th>Talla / color</th><th>Existencias</th><th>Mínimo</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{stock.map(v=><tr key={v.id}><td>{v.product_name}<small className="inv-detail">{v.model_reference} · {v.sku}</small></td><td>{v.size_name} / {v.color_name}</td><td><strong>{number(v.quantity)}</strong></td><td>{v.minimum_quantity===0?'Sin umbral':number(v.minimum_quantity)}</td><td><StockState item={v}/></td><td><div className="admin-actions">{canMove&&<button className="btn outline" disabled={!!pending||busy} onClick={()=>openMove(v)}>Movimiento</button>}{manager&&<><button className="btn outline" disabled={!!pending||busy} onClick={()=>openMove(v,'COUNT')}>Conteo</button><button className="btn outline" disabled={busy} onClick={()=>{setMinimum(v);setMinimumValue(String(v.minimum_quantity));setError('')}}>Mínimo</button></>}</div></td></tr>)}</tbody></table></div>}
      <Pager page={page} count={count} onChange={setPage}/>
      {selected&&<Modal title={action==='COUNT'?'Conciliar conteo físico':'Registrar movimiento'} onClose={()=>{if(!busy)setSelected(null)}}><form className="stack-form" onSubmit={submitMove}>{errorNotice}<p><strong>{selected.product_name}</strong> · {selected.sku} · {selected.size_name}/{selected.color_name}</p><p>Saldo consultado: <strong>{number(selected.quantity)}</strong></p><label>Operación<select disabled={busy||!!pending} value={action} onChange={e=>{const k=e.target.value as MoveKind;setAction(k);setQty(k==='COUNT'?String(selected.quantity):'1')}}><option value="IN">Entrada</option><option value="OUT">Salida</option>{manager&&<><option value="INCREASE">Ajuste positivo</option><option value="DECREASE">Ajuste negativo</option><option value="COUNT">Conteo físico</option></>}</select></label><label>{action==='COUNT'?'Cantidad contada':'Cantidad'}<input type="number" required min={action==='COUNT'?0:1} max={MAX_STOCK} step={1} disabled={busy||!!pending} value={qty} onChange={e=>setQty(e.target.value)}/></label>{action==='COUNT'&&<p>Variación prevista: {Number(qty)-selected.quantity} unidades. Se confirmará mediante un ajuste trazable si el saldo no ha cambiado.</p>}<label>Motivo<input required maxLength={250} disabled={busy||!!pending} value={reason} onChange={e=>setReason(e.target.value)}/></label>{action==='IN'&&<SupplierPicker token={token} value={supplier} onChange={setSupplier} disabled={busy||!!pending}/>}<label>Referencia opcional<input maxLength={100} disabled={busy||!!pending} value={reference} onChange={e=>setReference(e.target.value)}/></label>{pending?<button type="button" className="btn primary" disabled={busy} onClick={()=>void send(pending)}>Reintentar misma operación</button>:<button className="btn primary" disabled={busy}>{busy?'Confirmando…':'Confirmar movimiento'}</button>}</form></Modal>}
      {minimum&&<Modal title="Configurar stock mínimo" onClose={()=>{if(!busy)setMinimum(null)}}><form className="stack-form" onSubmit={saveMinimum}>{errorNotice}<p>{minimum.product_name} · {minimum.sku}</p><label>Umbral mínimo<input type="number" required min={0} max={MAX_STOCK} step={1} value={minimumValue} onChange={e=>setMinimumValue(e.target.value)}/></label><p className="muted">Cero desactiva el umbral de stock bajo. El agotamiento sigue visible.</p><button className="btn primary" disabled={busy}>Guardar mínimo</button></form></Modal>}
    </section>
  </div>
}
