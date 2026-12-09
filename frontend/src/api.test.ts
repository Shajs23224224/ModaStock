import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from './api'

describe('ModaStock API client', () => {
  const fetchMock = vi.fn()

  beforeEach(() => {
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('sends login credentials as JSON to the configured API path', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({
      access_token: 'test-token',
      token_type: 'bearer',
      expires_in: 1800,
    }), { status: 200, headers: { 'Content-Type': 'application/json' } }))

    const result = await api.login('staff@example.com', 'password-test')
    expect(result.access_token).toBe('test-token')
    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/auth/login',
      expect.objectContaining({
        method: 'POST',
        headers: expect.any(Headers),
        body: JSON.stringify({ email: 'staff@example.com', password: 'password-test' }),
      }),
    )
    const requestOptions = fetchMock.mock.calls[0][1] as RequestInit
    expect(new Headers(requestOptions.headers).get('Content-Type')).toBe('application/json')
  })

  it('attaches bearer token to authenticated requests', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify([]), { status: 200 }))
    await api.products('session-token')
    const requestOptions = fetchMock.mock.calls[0][1] as RequestInit
    expect(new Headers(requestOptions.headers).get('Authorization')).toBe('Bearer session-token')
  })

  it('sends idempotency key with inventory movement', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ id: 'movement-1' }), { status: 201 }))
    await api.createMovement(
      'session-token',
      { variant_id: 'variant-1', movement_type: 'IN', quantity: 2, reason: 'Recepción' },
      'request-unique-1',
    )
    const requestOptions = fetchMock.mock.calls[0][1] as RequestInit
    const headers = new Headers(requestOptions.headers)
    expect(headers.get('Authorization')).toBe('Bearer session-token')
    expect(headers.get('Idempotency-Key')).toBe('request-unique-1')
  })

  it('converts API error details into ApiError with HTTP status', async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ detail: 'Existencias insuficientes' }), {
      status: 409,
      headers: { 'Content-Type': 'application/json' },
    }))
    const error = await api.products('session-token').catch((caught: unknown) => caught)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 409 })
    expect((error as Error).message).toBe('Existencias insuficientes')
  })

  it('normalizes network failures into a connection ApiError', async () => {
    fetchMock.mockRejectedValue(new TypeError('Network unavailable'))
    await expect(api.products('session-token')).rejects.toBeInstanceOf(ApiError)
    await expect(api.products('session-token')).rejects.toMatchObject({ status: 0 })
  })
})

describe('Phase 11 administration', () => {
  afterEach(() => vi.unstubAllGlobals())
  it('updates a product using the protected administration endpoint', async () => {
    const mock = vi.fn().mockResolvedValue(new Response(JSON.stringify({id:'p1'}),{status:200}))
    vi.stubGlobal('fetch',mock)
    await api.saveProduct('token','p1',{name:'Prenda',model_reference:'P-1',is_active:false})
    expect(mock.mock.calls[0][0]).toContain('/admin/products/p1')
    expect(mock.mock.calls[0][1].method).toBe('PUT')
    expect(new Headers(mock.mock.calls[0][1].headers).get('Authorization')).toBe('Bearer token')
  })
  it('omits the SKU when creating an automatically identified variant', async()=>{
    const mock=vi.fn().mockResolvedValue(new Response(JSON.stringify({id:'v1'}),{status:201}))
    vi.stubGlobal('fetch',mock)
    await api.createVariant('token','p1',{size_id:'size1',color_id:'color1'})
    expect(JSON.parse(mock.mock.calls[0][1].body)).not.toHaveProperty('sku')
  })
})

describe('Phase 12 inventory API', () => {
  afterEach(() => vi.unstubAllGlobals())
  it('transmits filter parameters and authorization for stock and history',async()=>{
    const mock=vi.fn().mockImplementation(async()=>new Response('[]',{status:200}))
    vi.stubGlobal('fetch',mock)
    await api.stock('token','stock_status=alert&limit=20&offset=20')
    await api.history('token','movement_type=ADJUSTMENT&user_q=Ana')
    expect(mock.mock.calls[0][0]).toContain('/inventory/stock?stock_status=alert&limit=20&offset=20')
    expect(mock.mock.calls[1][0]).toContain('/inventory/movements?movement_type=ADJUSTMENT&user_q=Ana')
    expect(new Headers(mock.mock.calls[1][1].headers).get('Authorization')).toBe('Bearer token')
  })
  it('sends count adjustments and retries with identical keys and payloads',async()=>{
    const mock=vi.fn().mockImplementation(async()=>new Response(JSON.stringify({id:'m',stock_after:3}),{status:201}))
    vi.stubGlobal('fetch',mock)
    const payload={variant_id:'v',movement_type:'ADJUSTMENT' as const,adjustment_direction:'DECREASE' as const,expected_stock:5,quantity:2,reason:'Conteo'}
    await api.createMovement('token',payload,'same-key')
    await api.createMovement('token',payload,'same-key')
    expect(mock.mock.calls[0][1].body).toBe(mock.mock.calls[1][1].body)
    expect(new Headers(mock.mock.calls[1][1].headers).get('Idempotency-Key')).toBe('same-key')
  })
})

describe('Phase 13 reports and business management',()=>{
  afterEach(()=>vi.unstubAllGlobals())
  it('uses report filters and retrieves an authenticated binary export',async()=>{
    const mock=vi.fn().mockImplementation(async()=>new Response('report',{status:200}))
    vi.stubGlobal('fetch',mock)
    const result=await api.reportFile('token','movements','supplier_id=s&movement_type=IN','pdf')
    expect(await result.text()).toBe('report')
    expect(mock.mock.calls[0][0]).toContain('/reports/movements?supplier_id=s&movement_type=IN&format=pdf')
    expect(new Headers(mock.mock.calls[0][1].headers).get('Authorization')).toBe('Bearer token')
  })
  it('preserves supplier association and alert version',async()=>{
    const mock=vi.fn().mockImplementation(async()=>new Response('{}',{status:200}))
    vi.stubGlobal('fetch',mock)
    await api.createMovement('token',{variant_id:'v',movement_type:'IN',quantity:2,reason:'Compra',supplier_id:'s'},'key')
    await api.markNotificationRead('token','v','version')
    expect(JSON.parse(mock.mock.calls[0][1].body).supplier_id).toBe('s')
    expect(mock.mock.calls[1][0]).toContain('/notifications/v/read')
    expect(JSON.parse(mock.mock.calls[1][1].body)).toEqual({version:'version'})
  })
  it('reports export range limits rather than saving an error as a file',async()=>{
    vi.stubGlobal('fetch',vi.fn().mockImplementation(async()=>new Response(JSON.stringify({detail:'Aplica filtros'}),{status:422})))
    await expect(api.reportFile('token','stock','','pdf')).rejects.toMatchObject({status:422,message:'Aplica filtros'})
  })
})
