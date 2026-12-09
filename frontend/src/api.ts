const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '')
export type User = { id: string; email: string; full_name: string; role: string; is_active: boolean }
export type VariantInventory = {
  id: string
  product_id: string
  product_name: string
  model_reference: string
  size_id: string
  color_id: string
  size_name: string
  color_name: string
  sku: string
  quantity: number
  minimum_quantity: number
  low_stock: boolean
  out_of_stock: boolean
  is_active: boolean
}
export type MovementType = 'IN'|'OUT'|'ADJUSTMENT'
export type MovementWrite = {variant_id:string;movement_type:MovementType;quantity:number;reason:string;adjustment_direction?:'INCREASE'|'DECREASE';expected_stock?:number;reference?:string|null;supplier_id?:string|null}
export type Movement = {id:string;variant_id:string;user_id:string;movement_type:MovementType;quantity:number;reason:string;adjustment_direction?:'INCREASE'|'DECREASE'|null;stock_before:number;stock_after:number;created_at:string;reference?:string|null;supplier_id?:string|null}
export type MovementHistory = Movement & {sku:string;product_id:string;product_name:string;model_reference:string;size_name:string;color_name:string;user_name:string;supplier_name?:string|null}
export type StockSummary = {variants:number;units:number;low_stock:number;out_of_stock:number;movements:number}
export type Reconciliation = {variant_id:string;sku:string;product_name:string;size_name:string;color_name:string;quantity:number|null;ledger_quantity:number;difference:number|null;movement_count:number;consistent:boolean}
export type CatalogOption = {id:string;name:string}
export type SupplierWrite={name:string;contact_name:string|null;email:string|null;phone:string|null;is_active:boolean}
export type Supplier=SupplierWrite & {id:string}
export type Paged<T>={total:number;rows:T[]}
export type ReportKind='stock'|'out-of-stock'|'movements'
export type StockReportRow={variant_id:string;product_name:string;model_reference:string;sku:string;size_name:string;color_name:string;quantity:number;minimum_quantity:number;status:'available'|'low'|'out';category:string}
export type MovementReportRow=MovementHistory
export type ReportMetrics={total:number;units?:number;low_stock?:number;out_of_stock?:number;entries?:number;exits?:number;adjustment_increase?:number;adjustment_decrease?:number;net?:number}
export type ReportResult={metrics:ReportMetrics;rows:(StockReportRow|MovementReportRow)[]}
export type TrendDay={day:string;entries:number;exits:number;adjustment_increase:number;adjustment_decrease:number}
export type Dashboard=StockSummary&{products_total:number;products_active:number;trend:TrendDay[];categories:{name:string;units:number}[];recent_products:Product[]}
export type AuditEvent={id:string;user_name:string|null;action:string;entity_type:string;entity_id:string|null;details:Record<string,string|number|boolean|null>;created_at:string}
export type StockNotification={variant_id:string;product_name:string;sku:string;size_name:string;color_name:string;quantity:number;minimum_quantity:number;status:'low'|'out';read:boolean;version:string;balance_updated_at:string}
export type NotificationPage=Paged<StockNotification>&{unread:number}
export type Product = { id: string; category_id?: string | null; brand_id?: string | null; name: string; model_reference: string; description?: string | null; is_active: boolean; created_at: string }
export type MasterKind = 'categories' | 'brands' | 'sizes' | 'colors'
export type Master = {id:string; name:string; description?:string|null; hex_code?:string|null; sort_order:number; is_active:boolean}
export type MasterWrite = Omit<Master,'id'>
export type ProductWrite = {name:string; model_reference:string; description?:string|null; category_id?:string|null; brand_id?:string|null; is_active?:boolean}
export type Variant = {id:string; product_id:string; size_id:string; color_id:string; sku:string; barcode?:string|null; is_active:boolean}
export type VariantWrite = {size_id:string; color_id:string; sku?:string; barcode?:string|null; is_active?:boolean}
export type UserWrite = { email:string; full_name:string; role:string; is_active:boolean }
export type Role = {name:string; description:string}
export type Token = { access_token: string; token_type: string; expires_in: number }
export class ApiError extends Error { constructor(message: string, public status: number) { super(message) } }
async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let response: Response
  try { response = await fetch(`${API_URL}${path}`, { ...options, headers }) }
  catch { throw new ApiError('No se pudo conectar con el servidor. Comprueba que la API esté activa.', 0) }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    throw new ApiError(typeof detail === 'string' ? detail : 'Ocurrió un error al procesar la solicitud.', response.status)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
async function reportFile(token:string, kind:ReportKind, query:string, format:'csv'|'pdf'):Promise<Blob>{
  const params=new URLSearchParams(query);params.set('format',format)
  let response:Response
  try{response=await fetch(`${API_URL}/reports/${kind}?${params}`,{headers:{Authorization:`Bearer ${token}`}})}
  catch{throw new ApiError('No se pudo conectar con el servidor.',0)}
  if(!response.ok){const body=await response.json().catch(()=>null);throw new ApiError(typeof body?.detail==='string'?body.detail:'No se pudo exportar el reporte.',response.status)}
  return response.blob()
}
export const api = {
  dashboard:(token:string)=>request<Dashboard>('/reports/dashboard',{},token),
  report:(token:string,kind:ReportKind,query:string)=>request<ReportResult>(`/reports/${kind}?${query}`,{},token),
  reportFile,
  supplierOptions:(token:string,q='',includeInactive=false)=>request<CatalogOption[]>(`/suppliers/options?${new URLSearchParams({q,include_inactive:String(includeInactive),limit:'100'})}`,{},token),
  suppliers:(token:string,query:string)=>request<Paged<Supplier>>(`/suppliers?${query}`,{},token),
  saveSupplier:(token:string,data:SupplierWrite,id?:string)=>request<Supplier>(`/suppliers${id?'/'+id:''}`,{method:id?'PUT':'POST',body:JSON.stringify(data)},token),
  auditEvents:(token:string,query:string)=>request<Paged<AuditEvent>>(`/admin/audit-events?${query}`,{},token),
  notifications:(token:string,query:string)=>request<NotificationPage>(`/notifications?${query}`,{},token),
  markNotificationRead:(token:string,id:string,version:string)=>request<{read:boolean}>(`/notifications/${id}/read`,{method:'POST',body:JSON.stringify({version})},token),
  login: (email: string, password: string) => request<Token>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (full_name: string, email: string, password: string) => request<User>('/auth/register', { method: 'POST', body: JSON.stringify({ full_name, email, password }) }),
  me: (token: string) => request<User>('/auth/me', {}, token),
  products: (token: string) => request<Product[]>('/products?limit=100&offset=0', {}, token),
  createProduct: (token: string, data: ProductWrite) => request<Product>('/products', { method: 'POST', body: JSON.stringify(data) }, token),
  catalogProducts: (token:string, query: string, administrative: boolean) => request<Product[]>(`/${administrative ? 'admin/' : ''}products?${query}`, {}, token),
  saveProduct: (token:string, id:string, data:ProductWrite) => request<Product>(`/admin/products/${id}`, {method:'PUT',body:JSON.stringify(data)}, token),
  masters: (token:string, kind:MasterKind) => request<Master[]>(`/admin/masters/${kind}`, {}, token),
  saveMaster: (token:string, kind:MasterKind, data:MasterWrite, id?:string) => request<Master>(`/admin/masters/${kind}${id ? '/'+id : ''}`, {method:id?'PUT':'POST',body:JSON.stringify(data)}, token),
  productVariants: (token:string,id:string) => request<Variant[]>(`/admin/products/${id}/variants`, {}, token),
  createVariant: (token:string,id:string,data:VariantWrite) => request<Variant>(`/products/${id}/variants`, {method:'POST', body:JSON.stringify(data)},token),
  saveVariant: (token:string,id:string,data:VariantWrite) => request<Variant>(`/admin/variants/${id}`, {method:'PUT',body:JSON.stringify(data)},token),
  roles: (token:string) => request<Role[]>('/admin/roles',{},token),
  users: (token:string,query:string) => request<User[]>(`/admin/users?${query}`,{},token),
  saveUser: (token:string,data:UserWrite & {password?:string},id?:string) => request<User>(`/admin/users${id?'/'+id:''}`,{method:id?'PUT':'POST',body:JSON.stringify(data)},token),
  variants: (token: string, q = '') => request<VariantInventory[]>(`/variants?limit=200${q ? `&q=${encodeURIComponent(q)}` : ''}`, {}, token),
  movements: (token: string, variantId?: string) => request<MovementHistory[]>(`/inventory/movements?limit=100${variantId ? `&variant_id=${encodeURIComponent(variantId)}` : ''}`, {}, token),
  stock: (token:string, query:string) => request<VariantInventory[]>(`/inventory/stock?${query}`,{},token),
  history: (token:string, query:string) => request<MovementHistory[]>(`/inventory/movements?${query}`,{},token),
  inventorySummary: (token:string) => request<StockSummary>('/inventory/summary',{},token),
  reconciliation: (token:string, query:string) => request<Reconciliation[]>(`/inventory/reconciliation?${query}`,{},token),
  sizes: (token:string) => request<CatalogOption[]>('/sizes',{},token),
  colors: (token:string) => request<CatalogOption[]>('/colors',{},token),
  updateMinimumStock: (token: string, variantId: string, minimum_quantity: number) => request(`/variants/${variantId}/minimum-stock`, { method: 'PATCH', body: JSON.stringify({ minimum_quantity }) }, token),
  createMovement: (token: string, data: MovementWrite, key: string) => request<Movement>('/inventory/movements', { method: 'POST', headers: { 'Idempotency-Key': key }, body: JSON.stringify(data) }, token),
}
