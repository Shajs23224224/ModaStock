import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { api, type Master, type MasterKind, type MasterWrite, type Product, type ProductWrite, type Variant, type VariantWrite, type User, type Role, type UserWrite } from './api'

const kinds: MasterKind[] = ['categories','brands','sizes','colors']
const kindNames: Record<MasterKind,string> = {categories:'Categorías',brands:'Marcas',sizes:'Tallas',colors:'Colores'}
const pageSize = 20
const errorText = (error: unknown) => error instanceof Error ? error.message : 'No se pudo completar la operación.'
const emptyProduct: ProductWrite = {name:'',model_reference:'',description:'',category_id:null,brand_id:null,is_active:true}
const emptyVariant: VariantWrite = {size_id:'',color_id:'',sku:'',barcode:'',is_active:true}
const emptyMaster: MasterWrite = {name:'',description:'',hex_code:null,sort_order:0,is_active:true}
const emptyUser: UserWrite & {password?:string} = {email:'',full_name:'',role:'STAFF',is_active:true,password:''}
const initialMasters: Record<MasterKind,Master[]> = {categories:[],brands:[],sizes:[],colors:[]}

function State({active}:{active:boolean}) {return <span className={`status-tag ${active?'active':'inactive'}`}>{active?'Activo':'Inactivo'}</span>}
function Pager({page,count,onChange}:{page:number;count:number;onChange:(p:number)=>void}) {return <div className="admin-pager"><button className="btn outline" disabled={page===0} onClick={()=>onChange(page-1)}>Anterior</button><span>Página {page+1}</span><button className="btn outline" disabled={count<pageSize} onClick={()=>onChange(page+1)}>Siguiente</button></div>}
function Modal({title,onClose,children}:{title:string;onClose:()=>void;children:ReactNode}) {return <div className="modal-backdrop"><section className="modal admin-modal" role="dialog" aria-modal="true" aria-label={title}><div className="modal-head"><h2>{title}</h2><button className="btn outline" onClick={onClose}>Cerrar</button></div>{children}</section></div>}
function ActiveField({value,onChange}:{value:boolean;onChange:(v:boolean)=>void}) {return <label className="admin-check"><input type="checkbox" checked={value} onChange={e=>onChange(e.target.checked)}/> Registro activo</label>}
function MasterSelect({label,value,items,onChange,required=false}:{label:string;value:string|null|undefined;items:Master[];onChange:(v:string)=>void;required?:boolean}) {return <label>{label}<select required={required} value={value||''} onChange={e=>onChange(e.target.value)}><option value="">{required?'Seleccionar':'Sin asignar'}</option>{items.filter(m=>m.is_active||m.id===value).map(m=><option key={m.id} value={m.id}>{m.name}{!m.is_active?' (inactivo)':''}</option>)}</select></label>}

export function CatalogAdmin({token,user,onChanged}:{token:string;user:User;onChanged:()=>void}) {
  const canManage=['ADMIN','MANAGER'].includes(user.role)
  const [masters,setMasters]=useState(initialMasters)
  const [products,setProducts]=useState<Product[]>([])
  const [tab,setTab]=useState<'products'|MasterKind>('products')
  const [query,setQuery]=useState('')
  const [status,setStatus]=useState('all')
  const [category,setCategory]=useState('')
  const [brand,setBrand]=useState('')
  const [page,setPage]=useState(0)
  const [loading,setLoading]=useState(true)
  const [error,setError]=useState('')
  const [message,setMessage]=useState('')
  const [refresh,setRefresh]=useState(0)
  const [busy,setBusy]=useState(false)
  const [editing,setEditing]=useState<Product|null|undefined>(undefined)
  const [productForm,setProductForm]=useState<ProductWrite>(emptyProduct)
  const [selected,setSelected]=useState<Product|null>(null)
  const [variants,setVariants]=useState<Variant[]>([])
  const [variantForm,setVariantForm]=useState<VariantWrite>(emptyVariant)
  const [variantEdit,setVariantEdit]=useState<Variant|null|undefined>(undefined)
  const [masterEdit,setMasterEdit]=useState<Master|null|undefined>(undefined)
  const [masterForm,setMasterForm]=useState<MasterWrite>(emptyMaster)
  useEffect(()=>{
    if(!canManage)return
    let active=true
    Promise.all(kinds.map(k=>api.masters(token,k))).then(items=>{if(active)setMasters(Object.fromEntries(kinds.map((k,i)=>[k,items[i]])) as Record<MasterKind,Master[]>)}).catch(e=>{if(active)setError(errorText(e))})
    return ()=>{active=false}
  },[token,canManage,refresh])
  useEffect(()=>{
    let active=true; setLoading(true)
    const params = new URLSearchParams({q:query,offset:String(page*pageSize),limit:String(pageSize)})
    if(canManage)params.set('status',status)
    if(category)params.set('category_id',category)
    if(brand)params.set('brand_id',brand)
    api.catalogProducts(token,params.toString(),canManage).then(items=>{if(active)setProducts(items)}).catch(e=>{if(active)setError(errorText(e))}).finally(()=>{if(active)setLoading(false)})
    return ()=>{active=false}
  },[token,canManage,query,status,category,brand,page,refresh])
  useEffect(()=>{
    if(!selected)return
    let active=true;setVariants([])
    api.productVariants(token,selected.id).then(items=>{if(active)setVariants(items)}).catch(e=>{if(active)setError(errorText(e))})
    return ()=>{active=false}
  },[token,selected,refresh])
  async function perform(action:()=>Promise<unknown>,close:()=>void) {setBusy(true);setError('');setMessage('');try{await action();close();setRefresh(n=>n+1);onChanged();setMessage('Cambios guardados correctamente.')}catch(e){setError(errorText(e))}finally{setBusy(false)}}
  function openProduct(p:Product|null){setEditing(p);setProductForm(p?{name:p.name,model_reference:p.model_reference,description:p.description,category_id:p.category_id,brand_id:p.brand_id,is_active:p.is_active}:emptyProduct)}
  function openVariant(v:Variant|null){setVariantEdit(v);setVariantForm(v?{size_id:v.size_id,color_id:v.color_id,sku:v.sku,barcode:v.barcode,is_active:v.is_active}:emptyVariant)}
  function openMaster(m:Master|null){setMasterEdit(m);setMasterForm(m?{name:m.name,description:m.description,hex_code:m.hex_code,sort_order:m.sort_order,is_active:m.is_active}:emptyMaster)}
  function submitProduct(e:FormEvent){e.preventDefault();void perform(()=>editing?api.saveProduct(token,editing.id,productForm):api.createProduct(token,productForm),()=>{setEditing(undefined);setSelected(null)})}
  function submitVariant(e:FormEvent){e.preventDefault();if(!selected)return;const data={...variantForm,sku:variantForm.sku?.trim()||undefined,barcode:variantForm.barcode?.trim()||null};void perform(()=>variantEdit?api.saveVariant(token,variantEdit.id,data):api.createVariant(token,selected.id,data),()=>setVariantEdit(undefined))}
  function submitMaster(e:FormEvent){e.preventDefault();if(tab==='products')return;void perform(()=>api.saveMaster(token,tab,masterForm,masterEdit?.id),()=>setMasterEdit(undefined))}
  const errorNotice=error&&<div role="alert" className="alert error">{error}</div>
  return <section className="panel admin-panel">
    {canManage&&<div className="admin-tabs">{(['products',...kinds] as const).map(k=><button key={k} className={`btn ${tab===k?'primary':'outline'}`} onClick={()=>{setTab(k);setSelected(null);setError('')}}>{k==='products'?'Productos':kindNames[k]}</button>)}</div>}
    {errorNotice}{message&&<div className="alert success" role="status">{message}</div>}
    {tab==='products'?<>
      <div className="admin-toolbar"><label>Buscar<input value={query} maxLength={100} onChange={e=>{setQuery(e.target.value);setPage(0)}} placeholder="Nombre o referencia"/></label>
      {canManage&&<><label>Estado<select value={status} onChange={e=>{setStatus(e.target.value);setPage(0)}}><option value="all">Todos</option><option value="active">Activos</option><option value="inactive">Inactivos</option></select></label><MasterSelect label="Categoría" items={masters.categories} value={category} onChange={v=>{setCategory(v);setPage(0)}}/><MasterSelect label="Marca" items={masters.brands} value={brand} onChange={v=>{setBrand(v);setPage(0)}}/><button className="btn primary" onClick={()=>openProduct(null)}>Nuevo producto</button></>}
      </div>
      <div className="table-wrap"><table><thead><tr><th>Producto</th><th>Referencia</th><th>Estado</th>{canManage&&<th>Acciones</th>}</tr></thead><tbody>{products.map(p=><tr key={p.id}><td>{p.name}</td><td>{p.model_reference}</td><td><State active={p.is_active}/></td>{canManage&&<td><div className="admin-actions"><button className="btn outline" onClick={()=>openProduct(p)}>Editar</button><button className="btn outline" onClick={()=>setSelected(p)}>Variantes</button></div></td>}</tr>)}</tbody></table></div>{loading?<p>Cargando…</p>:products.length===0?<p>No hay productos en esta página.</p>:null}
      <Pager page={page} count={products.length} onChange={setPage}/>
    </>:<><div className="admin-toolbar"><h3>{kindNames[tab]}</h3><button className="btn primary" onClick={()=>openMaster(null)}>Crear</button></div><div className="table-wrap"><table><thead><tr><th>Nombre</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{masters[tab].map(m=><tr key={m.id}><td>{m.name}{m.hex_code?' · '+m.hex_code:''}</td><td><State active={m.is_active}/></td><td><button className="btn outline" onClick={()=>openMaster(m)}>Editar</button></td></tr>)}</tbody></table></div>{!masters[tab].length&&<p>No hay registros.</p>}</>}
    {selected&&<div className="admin-variants"><div className="admin-toolbar"><h3>Variantes de {selected.name}</h3><button className="btn outline" onClick={()=>setSelected(null)}>Cerrar variantes</button>{selected.is_active&&<button className="btn primary" onClick={()=>openVariant(null)}>Nueva variante</button>}</div><div className="table-wrap"><table><thead><tr><th>SKU</th><th>Talla</th><th>Color</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{variants.map(v=><tr key={v.id}><td>{v.sku}</td><td>{masters.sizes.find(m=>m.id===v.size_id)?.name||'—'}</td><td>{masters.colors.find(m=>m.id===v.color_id)?.name||'—'}</td><td><State active={v.is_active}/></td><td><button className="btn outline" onClick={()=>openVariant(v)}>Editar</button></td></tr>)}</tbody></table></div>{variants.length===0&&<p>No hay variantes registradas.</p>}</div>}
    {editing!==undefined&&<Modal title={editing?'Editar producto':'Nuevo producto'} onClose={()=>setEditing(undefined)}><form className="stack-form" onSubmit={submitProduct}>{errorNotice}<label>Nombre<input required maxLength={150} value={productForm.name} onChange={e=>setProductForm({...productForm,name:e.target.value})}/></label><label>Referencia<input required maxLength={80} value={productForm.model_reference} onChange={e=>setProductForm({...productForm,model_reference:e.target.value})}/></label><label>Descripción<textarea value={productForm.description||''} onChange={e=>setProductForm({...productForm,description:e.target.value})}/></label><MasterSelect label="Categoría" items={masters.categories} value={productForm.category_id} onChange={v=>setProductForm({...productForm,category_id:v||null})}/><MasterSelect label="Marca" items={masters.brands} value={productForm.brand_id} onChange={v=>setProductForm({...productForm,brand_id:v||null})}/>{editing&&<ActiveField value={!!productForm.is_active} onChange={v=>setProductForm({...productForm,is_active:v})}/>}<button className="btn primary" disabled={busy}>Guardar</button></form></Modal>}
    {variantEdit!==undefined&&<Modal title={variantEdit?'Editar variante':'Nueva variante'} onClose={()=>setVariantEdit(undefined)}><form className="stack-form" onSubmit={submitVariant}>{errorNotice}<MasterSelect required label="Talla" items={masters.sizes} value={variantForm.size_id} onChange={v=>setVariantForm({...variantForm,size_id:v})}/><MasterSelect required label="Color" items={masters.colors} value={variantForm.color_id} onChange={v=>setVariantForm({...variantForm,color_id:v})}/><label>SKU<input required={!!variantEdit} maxLength={100} placeholder="Vacío = generar automáticamente" value={variantForm.sku||''} onChange={e=>setVariantForm({...variantForm,sku:e.target.value})}/></label><label>Código de barras<input maxLength={64} value={variantForm.barcode||''} onChange={e=>setVariantForm({...variantForm,barcode:e.target.value})}/></label>{variantEdit&&<ActiveField value={!!variantForm.is_active} onChange={v=>setVariantForm({...variantForm,is_active:v})}/>}<button className="btn primary" disabled={busy}>Guardar</button></form></Modal>}
    {masterEdit!==undefined&&tab!=='products'&&<Modal title={`${masterEdit?'Editar':'Crear'} · ${kindNames[tab]}`} onClose={()=>setMasterEdit(undefined)}><form className="stack-form" onSubmit={submitMaster}>{errorNotice}<label>Nombre<input required maxLength={tab==='sizes'?30:tab==='colors'?60:100} value={masterForm.name} onChange={e=>setMasterForm({...masterForm,name:e.target.value})}/></label>{(tab==='categories'||tab==='brands')&&<label>Descripción<textarea maxLength={1000} value={masterForm.description||''} onChange={e=>setMasterForm({...masterForm,description:e.target.value})}/></label>}{tab==='sizes'&&<label>Orden<input type="number" min={0} value={masterForm.sort_order} onChange={e=>setMasterForm({...masterForm,sort_order:Number(e.target.value)})}/></label>}{tab==='colors'&&<label>Color hexadecimal<input pattern="#[0-9a-fA-F]{6}" placeholder="#000000" value={masterForm.hex_code||''} onChange={e=>setMasterForm({...masterForm,hex_code:e.target.value||null})}/></label>}<ActiveField value={masterForm.is_active} onChange={v=>setMasterForm({...masterForm,is_active:v})}/><button className="btn primary" disabled={busy}>Guardar</button></form></Modal>}
  </section>
}

export function UserAdmin({token,user}:{token:string;user:User}) {
  const [users,setUsers]=useState<User[]>([])
  const [roles,setRoles]=useState<Role[]>([])
  const [query,setQuery]=useState('')
  const [page,setPage]=useState(0)
  const [refresh,setRefresh]=useState(0)
  const [editing,setEditing]=useState<User|null|undefined>(undefined)
  const [form,setForm]=useState<UserWrite & {password?:string}>(emptyUser)
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [loading,setLoading]=useState(true)
  useEffect(()=>{let active=true;api.roles(token).then(items=>{if(active)setRoles(items)}).catch(e=>{if(active)setError(errorText(e))});return()=>{active=false}},[token])
  useEffect(()=>{let active=true;setLoading(true);api.users(token,new URLSearchParams({q:query,limit:String(pageSize),offset:String(page*pageSize)}).toString()).then(items=>{if(active)setUsers(items)}).catch(e=>{if(active)setError(errorText(e))}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[token,query,page,refresh])
  function open(u:User|null){setError('');setEditing(u);setForm(u?{full_name:u.full_name,email:u.email,role:u.role,is_active:u.is_active}:emptyUser)}
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setError('');try{await api.saveUser(token,form,editing?.id);setEditing(undefined);setRefresh(n=>n+1)}catch(e){setError(errorText(e))}finally{setBusy(false)}}
  if(user.role!=='ADMIN')return null
  return <section className="panel admin-panel"><div className="admin-toolbar"><label>Buscar usuario<input value={query} maxLength={100} onChange={e=>{setQuery(e.target.value);setPage(0)}}/></label><button className="btn primary" onClick={()=>open(null)}>Nuevo usuario</button></div>{error&&<div className="alert error" role="alert">{error}</div>}<div className="table-wrap"><table><thead><tr><th>Nombre</th><th>Correo</th><th>Rol</th><th>Estado</th><th>Acciones</th></tr></thead><tbody>{users.map(u=><tr key={u.id}><td>{u.full_name}</td><td>{u.email}</td><td>{u.role}</td><td><State active={u.is_active}/></td><td><button className="btn outline" onClick={()=>open(u)}>Editar</button></td></tr>)}</tbody></table></div>{loading?<p>Cargando…</p>:!users.length?<p>No hay usuarios.</p>:null}<Pager page={page} count={users.length} onChange={setPage}/>{editing!==undefined&&<Modal title={editing?'Editar usuario':'Nuevo usuario'} onClose={()=>setEditing(undefined)}><form className="stack-form" onSubmit={submit}>{error&&<div role="alert" className="alert error">{error}</div>}<label>Nombre<input required minLength={2} maxLength={150} value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})}/></label><label>Correo<input required type="email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/></label>{!editing&&<label>Contraseña inicial<input required type="password" minLength={12} maxLength={128} value={form.password||''} onChange={e=>setForm({...form,password:e.target.value})}/></label>}<label>Rol<select disabled={editing?.id===user.id} value={form.role} onChange={e=>setForm({...form,role:e.target.value})}>{roles.map(r=><option key={r.name} value={r.name}>{r.name}</option>)}</select></label><p className="muted">{roles.find(r=>r.name===form.role)?.description}</p>{editing?.id!==user.id&&<ActiveField value={form.is_active} onChange={v=>setForm({...form,is_active:v})}/>}<button disabled={busy} className="btn primary">Guardar</button></form></Modal>}</section>
}
