import { useEffect, useState, type ReactNode } from 'react'
import {
  ArrowLeftRight,
  ArrowUpRight,
  Boxes,
  Package,
  RefreshCw,
  TriangleAlert,
} from 'lucide-react'
import {
  api,
  type Dashboard,
  type MovementReportRow,
  type Product,
  type StockReportRow,
  type TrendDay,
} from './api'
import './dashboard.css'

const number = new Intl.NumberFormat('es-CO')
const percent = new Intl.NumberFormat('es-CO', {
  style: 'percent',
  maximumFractionDigits: 1,
})
const dateFormat = new Intl.DateTimeFormat('es-CO', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})
const timeFormat = new Intl.DateTimeFormat('es-CO', {
  hour: '2-digit',
  minute: '2-digit',
})
const format = (n: number) => number.format(n)
const signed = (n: number) => (n > 0 ? '+' + format(n) : format(n))
const instant = (value: string) =>
  new Date(/(?:z|[+-]\d\d:\d\d)$/i.test(value) ? value : value + 'Z')
const flows = [
  { key: 'entries', label: 'Entradas', color: 'chart-in' },
  { key: 'exits', label: 'Salidas', color: 'chart-out' },
  { key: 'adjustment_increase', label: 'Ajustes +', color: 'chart-plus' },
  { key: 'adjustment_decrease', label: 'Ajustes −', color: 'chart-minus' },
] as const

function Table({
  label,
  columns,
  children,
}: {
  label: string
  columns: string[]
  children: ReactNode
}) {
  return (
    <div
      className="overview-table-scroll"
      tabIndex={0}
      role="region"
      aria-label={label}
    >
      <table aria-label={label}>
        <thead>
          <tr>
            {columns.map((c) => (
              <th scope="col" key={c}>
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  )
}

function Panel({
  title,
  subtitle,
  action,
  onAction,
  children,
}: {
  title: string
  subtitle: string
  action?: string
  onAction?: () => void
  children: ReactNode
}) {
  return (
    <section className="panel overview-section">
      <header>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </header>
      {children}
      {action && (
        <button className="overview-link" onClick={onAction}>
          {action}
          <ArrowUpRight size={15} />
        </button>
      )}
    </section>
  )
}

function Message({
  children,
  error = false,
}: {
  children: ReactNode
  error?: boolean
}) {
  return (
    <p
      className={'overview-message' + (error ? ' error' : '')}
      role={error ? 'alert' : 'status'}
    >
      {children}
    </p>
  )
}

function useReportRows<T>(
  token: string,
  kind: 'stock' | 'movements',
  query: string,
  refresh: number,
) {
  const [result, setResult] = useState<{
    key: string
    rows: T[]
    error: string
  } | null>(null)
  const key = JSON.stringify([token, kind, query, refresh])
  useEffect(() => {
    let active = true
    api
      .report(token, kind, query)
      .then((data) => {
        if (active) setResult({ key, rows: data.rows as T[], error: '' })
      })
      .catch((e) => {
        if (active)
          setResult({
            key,
            rows: [],
            error:
              e instanceof Error ? e.message : 'No se pudo cargar la tabla.',
          })
      })
    return () => {
      active = false
    }
  }, [token, kind, query, key])
  return result?.key === key ? result : null
}

function OperationalTables({
  token,
  refresh,
  onAlerts,
  onMovements,
}: {
  token: string
  refresh: number
  onAlerts: () => void
  onMovements: () => void
}) {
  const [filter, setFilter] = useState<'alert' | 'out' | 'low'>('alert')
  const stock = useReportRows<StockReportRow>(
    token,
    'stock',
    'limit=6&stock_status=' + filter,
    refresh,
  )
  const movements = useReportRows<MovementReportRow>(
    token,
    'movements',
    'limit=6',
    refresh,
  )
  return (
    <div className="overview-pair">
      <Panel
        title="Variantes para reponer"
        subtitle="Hasta seis variantes en alerta, ordenadas por producto."
        action="Ver todas las alertas"
        onAction={onAlerts}
      >
        <div
          className="overview-switch"
          role="group"
          aria-label="Filtrar alertas"
        >
          {(
            [
              ['alert', 'Todas'],
              ['out', 'Agotadas'],
              ['low', 'Stock bajo'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              aria-pressed={filter === key}
              onClick={() => setFilter(key)}
            >
              {label}
            </button>
          ))}
        </div>
        {!stock ? (
          <Message>Cargando alertas…</Message>
        ) : stock.error ? (
          <Message error>{stock.error}</Message>
        ) : !stock.rows.length ? (
          <Message>Sin variantes para este filtro.</Message>
        ) : (
          <Table
            label="Variantes para reponer"
            columns={['Producto / SKU', 'Saldo', 'Mínimo', 'Estado']}
          >
            {stock.rows.map((row) => (
              <tr key={row.variant_id}>
                <th scope="row">
                  <strong>{row.product_name}</strong>
                  <small>
                    {row.size_name} · {row.color_name}
                  </small>
                  <code>{row.sku}</code>
                </th>
                <td className="amount">{format(row.quantity)}</td>
                <td className="amount">{format(row.minimum_quantity)}</td>
                <td>
                  <span className={'stock-status ' + row.status}>
                    {row.status === 'out' ? 'Agotada' : 'Stock bajo'}
                  </span>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Panel>
      <Panel
        title="Últimos movimientos"
        subtitle="Las seis operaciones más recientes y su saldo resultante."
        action="Abrir historial"
        onAction={onMovements}
      >
        {!movements ? (
          <Message>Cargando movimientos…</Message>
        ) : movements.error ? (
          <Message error>{movements.error}</Message>
        ) : !movements.rows.length ? (
          <Message>Aún no hay movimientos registrados.</Message>
        ) : (
          <Table
            label="Últimos movimientos"
            columns={['Producto / operación', 'Cambio', 'Saldo final']}
          >
            {movements.rows.map((row) => {
              const incoming =
                row.movement_type === 'IN' ||
                row.adjustment_direction === 'INCREASE'
              const kind =
                row.movement_type === 'IN'
                  ? 'Entrada'
                  : row.movement_type === 'OUT'
                    ? 'Salida'
                    : 'Ajuste'
              const date = instant(row.created_at)
              return (
                <tr key={row.id}>
                  <th scope="row">
                    <strong>{row.product_name}</strong>
                    <code>{row.sku}</code>
                    <small>
                      {kind} ·{' '}
                      <time dateTime={date.toISOString()}>
                        {dateFormat.format(date)}, {timeFormat.format(date)}
                      </time>
                    </small>
                  </th>
                  <td>
                    <span
                      className={'overview-change ' + (incoming ? 'in' : 'out')}
                    >
                      {signed(incoming ? row.quantity : -row.quantity)}
                    </span>
                  </td>
                  <td className="amount">{format(row.stock_after)}</td>
                </tr>
              )
            })}
          </Table>
        )}
      </Panel>
    </div>
  )
}

function Activity({
  trend,
  onReports,
}: {
  trend: TrendDay[]
  onReports: () => void
}) {
  const [period, setPeriod] = useState(30)
  const days = trend.slice(-period)
  const peak = Math.max(1, ...days.flatMap((d) => flows.map((f) => d[f.key])))
  const net = (d: TrendDay) =>
    d.entries - d.exits + d.adjustment_increase - d.adjustment_decrease
  return (
    <Panel
      title="Actividad del inventario"
      subtitle="Unidades registradas por día, con fechas en UTC."
      action="Abrir reportes"
      onAction={onReports}
    >
      <div className="overview-chart-controls">
        <div className="business-legend">
          {flows.map((f) => (
            <span key={f.key}>
              <i className={f.color} />
              {f.label}
            </span>
          ))}
        </div>
        <div
          className="overview-switch"
          role="group"
          aria-label="Periodo de actividad"
        >
          {[7, 30].map((n) => (
            <button
              key={n}
              aria-pressed={n === period}
              onClick={() => setPeriod(n)}
            >
              {n} días
            </button>
          ))}
        </div>
      </div>
      <div className="trend-scroll" aria-hidden="true">
        <div className={'trend-chart ' + (period === 7 ? 'short-period' : '')}>
          {days.map((d) => (
            <div
              className="trend-day"
              key={d.day}
              title={
                d.day +
                ' · ' +
                flows.map((f) => f.label + ' ' + format(d[f.key])).join(' · ')
              }
            >
              <div className="trend-bars">
                {flows.map((f) => (
                  <div
                    key={f.key}
                    className={f.color}
                    style={{ height: (d[f.key] / peak) * 100 + '%' }}
                  />
                ))}
              </div>
              <small>{d.day.slice(8)}</small>
            </div>
          ))}
        </div>
      </div>
      <details>
        <summary>
          Ver cifras diarias · saldo neto{' '}
          {signed(days.reduce((v, d) => v + net(d), 0))}
        </summary>
        <Table
          label="Actividad diaria en UTC"
          columns={['Fecha', ...flows.map((f) => f.label), 'Neto']}
        >
          {[...days].reverse().map((d) => (
            <tr key={d.day}>
              <th scope="row">{d.day}</th>
              {flows.map((f) => (
                <td key={f.key} className="amount">
                  {format(d[f.key])}
                </td>
              ))}
              <td className="amount">{signed(net(d))}</td>
            </tr>
          ))}
        </Table>
      </details>
    </Panel>
  )
}

type Props = {
  token: string
  onProducts: () => void
  onReports: () => void
  onAlerts: () => void
  onMovements: () => void
}
const referencePageSize = 5

function RecentReferences({ token, refresh, onProducts }: {
  token: string
  refresh: number
  onProducts: () => void
}) {
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const [result, setResult] = useState<{ key: string; rows: Product[] } | null>(null)
  const [error, setError] = useState('')
  const params = new URLSearchParams({
    q: query.trim(), order: 'newest', offset: String(page * referencePageSize),
    limit: String(referencePageSize + 1),
  }).toString()
  const key = JSON.stringify([token, params])

  useEffect(() => {
    let active = true
    let pending = false
    async function load() {
      if (pending || !active) return
      pending = true
      setError('')
      try {
        const rows = await api.catalogProducts(token, params, false)
        if (active) {
          if (!rows.length && page > 0) setPage(page - 1)
          else setResult({ key, rows })
        }
      } catch (cause) {
        if (active) setError(cause instanceof Error ? cause.message : 'No se pudieron cargar las referencias.')
      } finally {
        pending = false
      }
    }
    function refreshVisible() {
      if (document.visibilityState === 'visible') void load()
    }
    const debounce = window.setTimeout(load, 150)
    const timer = window.setInterval(refreshVisible, 30000)
    window.addEventListener('focus', refreshVisible)
    document.addEventListener('visibilitychange', refreshVisible)
    return () => {
      active = false
      window.clearTimeout(debounce)
      window.clearInterval(timer)
      window.removeEventListener('focus', refreshVisible)
      document.removeEventListener('visibilitychange', refreshVisible)
    }
  }, [token, key, params, page, refresh])

  const rows = result?.key === key ? result.rows : null
  return (
    <Panel title="Últimas referencias activas" subtitle="Por fecha de alta, de más reciente a más antigua." action="Ver catálogo" onAction={onProducts}>
      <label>Buscar entre las referencias activas
        <input type="search" placeholder="Nombre o referencia" maxLength={100} value={query}
          onChange={event => { setQuery(event.target.value); setPage(0) }} />
      </label>
      {error && <Message error>{error}</Message>}
      {rows?.length ? (
        <Table label="Últimas referencias activas" columns={['Producto / referencia', 'Fecha de alta']}>
          {rows.slice(0, referencePageSize).map(product => {
            const date = instant(product.created_at)
            return <tr key={product.id}>
              <th scope="row"><strong>{product.name}</strong><code>{product.model_reference}</code></th>
              <td><time dateTime={date.toISOString()}>{dateFormat.format(date)}<br />{timeFormat.format(date)}</time></td>
            </tr>
          })}
        </Table>
      ) : !error && <Message>{!rows ? 'Cargando referencias…' : query.trim() ? 'Sin coincidencias entre los productos activos.' : 'Aún no hay productos activos.'}</Message>}
      {(page > 0 || (rows && rows.length > referencePageSize)) && <div className="admin-pager">
        <button className="btn outline" disabled={page === 0} onClick={() => setPage(page - 1)}>Anterior</button>
        <span>Página {page + 1}</span>
        <button className="btn outline" disabled={!rows || rows.length <= referencePageSize} onClick={() => setPage(page + 1)}>Siguiente</button>
      </div>}
    </Panel>
  )
}

export function DashboardPanel({
  token,
  onProducts,
  onReports,
  onAlerts,
  onMovements,
}: Props) {
  const [data, setData] = useState<Dashboard | null>(null),
    [error, setError] = useState(''),
    [refresh, setRefresh] = useState(0)
  useEffect(() => {
    let active = true
    setError('')
    api
      .dashboard(token)
      .then((d) => {
        if (active) setData(d)
      })
      .catch((e) => {
        if (active)
          setError(
            e instanceof Error
              ? e.message
              : 'No se pudieron cargar los indicadores.',
          )
      })
    return () => {
      active = false
    }
  }, [token, refresh])
  return (
    <div className="overview">
      <div className="overview-heading">
        <h2>Inventario de la tienda</h2>
        <button
          className="btn outline"
          onClick={() => setRefresh((n) => n + 1)}
        >
          <RefreshCw size={15} />
          Actualizar
        </button>
      </div>
      {error && <Message error>{error}</Message>}
      {!data ? (
        !error && <Message>Cargando indicadores…</Message>
      ) : (
        <>
          <div className="overview-metrics">
            {[
              {
                label: 'Unidades disponibles',
                value: data.units,
                detail: format(data.variants) + ' variantes activas',
                icon: Boxes,
              },
              {
                label: 'Productos activos',
                value: data.products_active,
                detail: format(data.products_total) + ' referencias totales',
                icon: Package,
              },
              {
                label: 'Variantes en alerta',
                value: data.low_stock + data.out_of_stock,
                detail:
                  format(data.low_stock) +
                  ' con stock bajo · ' +
                  format(data.out_of_stock) +
                  ' agotadas',
                icon: TriangleAlert,
              },
              {
                label: 'Movimientos históricos',
                value: data.movements,
                detail: 'Entradas, salidas y ajustes',
                icon: ArrowLeftRight,
              },
            ].map(({ label, value, detail, icon: Icon }) => (
              <article className="overview-metric" key={label}>
                <div>
                  <Icon size={18} />
                  <span>{label}</span>
                </div>
                <strong>{format(value)}</strong>
                <small>{detail}</small>
              </article>
            ))}
          </div>
          <OperationalTables
            token={token}
            refresh={refresh}
            onAlerts={onAlerts}
            onMovements={onMovements}
          />
          <Activity trend={data.trend} onReports={onReports} />
          <div className="overview-pair">
            <Panel
              title="Inventario por categoría"
              subtitle="Las diez categorías con más unidades y su participación en el inventario total."
            >
              {data.categories.length ? (
                <Table
                  label="Inventario por categoría"
                  columns={['Categoría', 'Unidades', 'Participación']}
                >
                  {data.categories.map((c) => {
                    const share = data.units ? c.units / data.units : 0
                    return (
                      <tr key={c.name}>
                        <th scope="row">{c.name}</th>
                        <td className="amount">{format(c.units)}</td>
                        <td>
                          <span>{percent.format(share)}</span>
                          <div className="category-track">
                            <i style={{ width: share * 100 + '%' }} />
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </Table>
              ) : (
                <Message>Sin existencias por categoría.</Message>
              )}
            </Panel>
            <RecentReferences token={token} refresh={refresh} onProducts={onProducts} />
          </div>
        </>
      )}
    </div>
  )
}
