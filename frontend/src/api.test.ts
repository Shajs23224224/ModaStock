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
