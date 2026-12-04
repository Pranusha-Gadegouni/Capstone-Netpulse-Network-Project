import { useEffect, useState } from 'react'
import {
  Activity,
  AlertCircle,
  ArrowDownUp,
  Check,
  CircleHelp,
  Clock3,
  Database,
  HardDrive,
  LogOut,
  BellRing,
  Plus,
  Network,
  Search,
  RefreshCw,
  Router,
  Server,
  X,
  Wifi,
  WifiOff,
} from 'lucide-react'
import './App.css'
import { useAuth } from './auth-context'
import LoginPage from './LoginPage'

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

type DeviceTypeAnalytics = {
  device_type: DeviceType
  total_count: number
  online_count: number
  offline_count: number
}

type DeviceAlertCount = {
  device_id: string
  device_name: string
  device_type: DeviceType
  status: DeviceStatus
  alert_count: number
}

type LatestAlert = {
  id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

type DeviceAnalytics = {
  total_devices: number
  online_count: number
  offline_count: number
  devices_by_type: DeviceTypeAnalytics[]
  total_alerts: number
  alerts_per_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  latest_alerts: LatestAlert[]
}

type DeviceForm = {
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

const emptyDeviceForm: DeviceForm = {
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

function isDevice(value: unknown): value is Device {
  if (typeof value !== 'object' || value === null) return false
  const record = value as Record<string, unknown>
  return (
    (typeof record.device_id === 'string' || typeof record.device_id === 'number') &&
    typeof record.name === 'string' &&
    (record.device_type === 'router' ||
      record.device_type === 'switch' ||
      record.device_type === 'server') &&
    typeof record.ip_address === 'string' &&
    (record.status === 'online' || record.status === 'offline')
  )
}

function isDeviceAnalytics(value: unknown): value is DeviceAnalytics {
  if (typeof value !== 'object' || value === null) return false
  const record = value as Record<string, unknown>
  const isCount = (count: unknown) => Number.isInteger(count) && Number(count) >= 0
  const isTypeCount = (item: unknown): item is DeviceTypeAnalytics => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return (
      (row.device_type === 'router' || row.device_type === 'switch' || row.device_type === 'server') &&
      isCount(row.total_count) &&
      isCount(row.online_count) &&
      isCount(row.offline_count)
    )
  }
  const isDeviceAlertCount = (item: unknown): item is DeviceAlertCount => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return (
      typeof row.device_id === 'string' &&
      typeof row.device_name === 'string' &&
      (row.device_type === 'router' || row.device_type === 'switch' || row.device_type === 'server') &&
      (row.status === 'online' || row.status === 'offline') &&
      isCount(row.alert_count)
    )
  }
  const isLatestAlert = (item: unknown): item is LatestAlert => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return (
      isCount(row.id) &&
      typeof row.device_id === 'string' &&
      (typeof row.device_name === 'string' || row.device_name === null) &&
      typeof row.message === 'string' &&
      typeof row.timestamp === 'string' &&
      !Number.isNaN(Date.parse(row.timestamp))
    )
  }
  return (
    isCount(record.total_devices) &&
    isCount(record.online_count) &&
    isCount(record.offline_count) &&
    isCount(record.total_alerts) &&
    Array.isArray(record.devices_by_type) && record.devices_by_type.every(isTypeCount) &&
    Array.isArray(record.alerts_per_device) && record.alerts_per_device.every(isDeviceAlertCount) &&
    Array.isArray(record.repeated_alert_devices) && record.repeated_alert_devices.every(isDeviceAlertCount) &&
    Array.isArray(record.latest_alerts) && record.latest_alerts.every(isLatestAlert)
  )
}

function DeviceGlyph({ type }: { type: DeviceType }) {
  if (type === 'router') return <Router aria-hidden="true" />
  if (type === 'switch') return <Network aria-hidden="true" />
  return <Server aria-hidden="true" />
}

async function responseError(response: Response) {
  let detail = `The API returned ${response.status} ${response.statusText}.`
  try {
    const body: unknown = await response.json()
    if (typeof body === 'object' && body !== null && 'detail' in body) {
      const value = (body as { detail: unknown }).detail
      detail = Array.isArray(value)
        ? value.map((item) => typeof item === 'object' && item !== null && 'msg' in item
          ? String((item as { msg: unknown }).msg)
          : String(item)).join('; ')
        : String(value)
    }
  } catch {
    // Keep the HTTP status message when the response has no JSON body.
  }
  return new Error(detail)
}

function Dashboard() {
  const { user, logout, request } = useAuth()
  const [devices, setDevices] = useState<Device[]>([])
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [form, setForm] = useState<DeviceForm>(emptyDeviceForm)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoading(true)
      setAnalyticsLoading(true)
      setError(null)
      setAnalyticsError(null)
      try {
        const parameters = new URLSearchParams()
        if (search.trim()) parameters.set('search', search.trim())
        if (statusFilter) parameters.set('status', statusFilter)
        if (typeFilter) parameters.set('device_type', typeFilter)
        const query = parameters.toString()
        const [response, analyticsResponse] = await Promise.all([
          request(`/devices${query ? `?${query}` : ''}`, { signal: controller.signal }),
          request('/analytics/devices', { signal: controller.signal }),
        ])
        if (!response.ok) throw await responseError(response)
        const payload: unknown = await response.json()
        if (!Array.isArray(payload) || !payload.every(isDevice)) {
          throw new Error('The API response did not match the device inventory format.')
        }
        setDevices(payload)
        setUpdatedAt(new Date())
        try {
          if (!analyticsResponse.ok) throw await responseError(analyticsResponse)
          const analyticsPayload: unknown = await analyticsResponse.json()
          if (!isDeviceAnalytics(analyticsPayload)) {
            throw new Error('The API response did not match the device analytics format.')
          }
          setAnalytics(analyticsPayload)
        } catch (loadError) {
          if (loadError instanceof Error && loadError.name === 'AbortError') return
          setAnalyticsError(loadError instanceof Error ? loadError.message : 'Unexpected API error.')
        } finally {
          if (!controller.signal.aborted) setAnalyticsLoading(false)
        }
      } catch (loadError) {
        if (loadError instanceof Error && loadError.name === 'AbortError') return
        setError(loadError instanceof Error ? loadError.message : 'Unexpected API error.')
        setAnalyticsError(loadError instanceof Error ? loadError.message : 'Unexpected API error.')
        setAnalyticsLoading(false)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshKey, search, statusFilter, typeFilter, request])

  async function submitDevice(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setFormError(null)
    setSuccessMessage(null)
    try {
      const response = await request('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      if (!response.ok) throw await responseError(response)
      setForm(emptyDeviceForm)
      setFormOpen(false)
      setSuccessMessage(`${form.name} was added to the device register.`)
      setRefreshKey((key) => key + 1)
    } catch (submitError) {
      setFormError(submitError instanceof Error ? submitError.message : 'Unexpected API error.')
    } finally {
      setSubmitting(false)
    }
  }

  async function updateStatus(device: Device, status: DeviceStatus) {
    setError(null)
    try {
      const response = await request(`/devices/${device.device_id}/status`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }),
      })
      if (!response.ok) throw await responseError(response)
      setRefreshKey((key) => key + 1)
    } catch (updateError) {
      setError(updateError instanceof Error ? updateError.message : 'Unexpected API error.')
    }
  }

  function clearFilters() {
    setSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  const hasFilters = Boolean(search || statusFilter || typeFilter)
  const formattedUpdate = updatedAt
    ? new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(
        updatedAt,
      )
    : null

  return (
    <div className="dashboard">
      <header className="topbar">
        <div className="topbar-inner">
          <a className="brand" href="#top" aria-label="NetPulse home">
            <span className="brand-mark"><Activity aria-hidden="true" /></span>
            <span>netpulse<span className="brand-period">.</span></span>
          </a>
          <div className="topbar-meta">
            <span className="environment"><span /> NETWORK OPERATIONS</span>
            <span className="topbar-divider" />
            <span className="topbar-location"><Database aria-hidden="true" /> SQLite inventory</span>
          </div>
          <div className={`connection-state${loading ? ' connection-loading' : ''}${error ? ' connection-error' : ''}`}>
            <span /> {loading ? 'API SYNCING' : error ? 'API UNAVAILABLE' : 'API CONNECTED'}
          </div>
          <div className="account-menu"><span>{user?.username} <b>{user?.role}</b></span><button type="button" onClick={logout} title="Log out" aria-label="Log out"><LogOut aria-hidden="true" /></button></div>
        </div>
      </header>

      <main id="top" className="main-shell">
        <div className="page-heading">
          <div>
            <div className="eyebrow"><span className="eyebrow-rule" /> DEVICE MANAGEMENT <span>/</span> INVENTORY</div>
            <h1>Network inventory</h1>
            <p className="heading-copy">A live view of registered infrastructure and current reachability.</p>
          </div>
          <div className="heading-actions">
            <div className="last-updated" aria-live="polite">
              <Clock3 aria-hidden="true" />
              <span>{formattedUpdate ? `Updated ${formattedUpdate}` : 'Waiting for first sync'}</span>
            </div>
            {user?.role === 'admin' && <button
              className="add-device-button"
              type="button"
              onClick={() => {
                setFormError(null)
                setSuccessMessage(null)
                setFormOpen(true)
              }}
            >
              <Plus aria-hidden="true" /> Add Device
            </button>}
            <button
              className="refresh-button"
              type="button"
              onClick={() => setRefreshKey((key) => key + 1)}
              disabled={loading}
              aria-label="Refresh device inventory"
              title="Refresh inventory"
            >
              <RefreshCw aria-hidden="true" className={loading ? 'spinning' : ''} />
            </button>
          </div>
        </div>

        <section className="metrics" aria-label="Device totals">
          <article className="metric metric-total">
            <div className="metric-top"><span>Total devices</span><span className="metric-icon"><HardDrive aria-hidden="true" /></span></div>
            <div className="metric-value">{analyticsLoading && !analytics ? '—' : analytics?.total_devices ?? '—'}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Inventory records</div>
          </article>
          <article className="metric metric-online">
            <div className="metric-top"><span>Online</span><span className="metric-icon"><Wifi aria-hidden="true" /></span></div>
            <div className="metric-value">{analyticsLoading && !analytics ? '—' : analytics?.online_count ?? '—'}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Reporting normally</div>
          </article>
          <article className="metric metric-offline">
            <div className="metric-top"><span>Offline</span><span className="metric-icon"><WifiOff aria-hidden="true" /></span></div>
            <div className="metric-value">{analyticsLoading && !analytics ? '—' : analytics?.offline_count ?? '—'}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Requires attention</div>
          </article>
        </section>

        <section className="analytics-grid" aria-label="Device and alert analytics">
          <article className="analytics-card device-analytics" aria-labelledby="device-analytics-title">
            <div className="analytics-card-heading">
              <div>
                <div className="section-kicker">DISTRIBUTION BY DEVICE TYPE</div>
                <h2 id="device-analytics-title">Device analytics</h2>
              </div>
              <span className="analytics-icon"><HardDrive aria-hidden="true" /></span>
            </div>
            {analyticsError ? (
              <div className="analytics-state error-copy" role="alert">Analytics unavailable: {analyticsError}</div>
            ) : analyticsLoading && !analytics ? (
              <div className="analytics-state" role="status">Loading device analytics…</div>
            ) : !analytics || analytics.devices_by_type.length === 0 ? (
              <div className="analytics-state">No device analytics to display yet.</div>
            ) : (
              <div className="distribution-list">
                {analytics.devices_by_type.map((row) => {
                  const onlineWidth = row.total_count ? (row.online_count / row.total_count) * 100 : 0
                  const offlineWidth = row.total_count ? (row.offline_count / row.total_count) * 100 : 0
                  return (
                    <div className="distribution-row" key={row.device_type}>
                      <div className="distribution-label">
                        <span>{row.device_type}</span>
                        <span className="distribution-total">{row.total_count} devices</span>
                      </div>
                      <div
                        className="stacked-bar"
                        role="img"
                        aria-label={`${row.device_type}: ${row.online_count} online, ${row.offline_count} offline`}
                      >
                        <span className="bar-online" style={{ width: `${onlineWidth}%` }} />
                        <span className="bar-offline" style={{ width: `${offlineWidth}%` }} />
                      </div>
                      <div className="distribution-counts">
                        <span><i className="legend-online" /> {row.online_count} online</span>
                        <span><i className="legend-offline" /> {row.offline_count} offline</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
            <div className="analytics-card-footer">Counts grouped by device type and status</div>
          </article>

          <article className="analytics-card alert-analytics" aria-labelledby="alert-analytics-title">
            <div className="analytics-card-heading">
              <div>
                <div className="section-kicker">RECENT NETWORK EVENTS</div>
                <h2 id="alert-analytics-title">Alert analytics</h2>
              </div>
              <span className="analytics-icon alert-icon"><BellRing aria-hidden="true" /></span>
            </div>
            {analyticsError ? (
              <div className="analytics-state error-copy" role="alert">Analytics unavailable: {analyticsError}</div>
            ) : analyticsLoading && !analytics ? (
              <div className="analytics-state" role="status">Loading alert analytics…</div>
            ) : !analytics ? (
              <div className="analytics-state">Alert analytics are unavailable.</div>
            ) : (
              <>
                <div className="alert-summary">
                  <div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div>
                  <div><span>Repeat devices</span><strong>{analytics.repeated_alert_devices.length}</strong></div>
                </div>
                <div className="alert-subsection">
                  <div className="alert-subheading">Repeated-alert devices</div>
                  {analytics.repeated_alert_devices.length === 0 ? (
                    <div className="alert-empty">No devices have multiple alerts.</div>
                  ) : (
                    <div className="repeat-list">
                      {analytics.repeated_alert_devices.map((device) => (
                        <div className="repeat-row" key={device.device_id}>
                          <span><strong>{device.device_name}</strong><small>{device.device_type} · {device.status}</small></span>
                          <b>{device.alert_count} alerts</b>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                <div className="alert-subsection latest-subsection">
                  <div className="alert-subheading">Latest alerts</div>
                  {analytics.latest_alerts.length === 0 ? (
                    <div className="alert-empty">No alerts recorded.</div>
                  ) : (
                    <div className="latest-list">
                      {analytics.latest_alerts.slice(0, 3).map((alert) => (
                        <div className="latest-row" key={alert.id}>
                          <span className="latest-alert-dot" />
                          <span className="latest-alert-copy">
                            <strong>{alert.device_name ?? 'Unknown device'}</strong>
                            <small>{alert.message}</small>
                          </span>
                          <time dateTime={alert.timestamp}>{new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date(alert.timestamp))}</time>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
            <div className="analytics-card-footer">Analytics provided by <code>GET /analytics/devices</code></div>
          </article>
        </section>

        <section className="inventory" aria-labelledby="inventory-title">
          <div className="inventory-header">
            <div>
              <div className="section-kicker">LIVE DEVICE REGISTER</div>
              <h2 id="inventory-title">All devices <span>{loading && !updatedAt ? '…' : devices.length}</span></h2>
            </div>
            <div className="inventory-tools">
              <div className="sort-indicator"><ArrowDownUp aria-hidden="true" /> Sorted by device ID</div>
              <div className="live-indicator"><span /> LIVE</div>
            </div>
          </div>

          {successMessage && <div className="success-message" role="status">{successMessage}</div>}

          <div className="filter-bar" aria-label="Device search and filters">
            <label className="search-field">
              <Search aria-hidden="true" />
              <span className="sr-only">Search devices</span>
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search name, type, or IP address"
              />
            </label>
            <label className="filter-select">
              <span>Status</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
                <option value="">All</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-select">
              <span>Device type</span>
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
                <option value="">All</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            {hasFilters && (
              <button className="clear-filters" type="button" onClick={clearFilters}>Clear filters</button>
            )}
          </div>

          {error ? (
            <div className="state-panel error-panel" role="alert">
              <span className="state-icon error-icon"><AlertCircle aria-hidden="true" /></span>
              <h3>Inventory could not be loaded</h3>
              <p>{error} Check that the FastAPI service is running, then retry.</p>
              <button className="retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>
                <RefreshCw aria-hidden="true" /> Try again
              </button>
            </div>
          ) : loading && !updatedAt ? (
            <div className="state-panel" role="status" aria-live="polite">
              <span className="loading-ring" />
              <h3>Connecting to inventory</h3>
              <p>Requesting the current device register from NetPulse API.</p>
            </div>
          ) : devices.length === 0 ? (
            <div className="state-panel" role="status">
              <span className="state-icon"><CircleHelp aria-hidden="true" /></span>
              <h3>{hasFilters ? 'No matching devices' : 'No devices registered'}</h3>
              <p>{hasFilters ? 'Try another search or clear the selected filters.' : 'The API responded successfully, but the inventory is empty.'}</p>
              {hasFilters && <button className="retry-button" type="button" onClick={clearFilters}>Clear filters</button>}
            </div>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Device</th>
                    <th scope="col">Device ID</th>
                    <th scope="col">Type</th>
                    <th scope="col">IP address</th>
                    <th scope="col">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {devices.map((device) => (
                    <tr key={String(device.device_id)}>
                      <td>
                        <div className="device-name-cell">
                          <span className={`device-glyph glyph-${device.device_type}`}><DeviceGlyph type={device.device_type} /></span>
                          <span className="device-name">{device.name}</span>
                        </div>
                      </td>
                      <td><code className="device-id">{device.device_id}</code></td>
                      <td><span className="type-label">{device.device_type}</span></td>
                      <td><code className="ip-address">{device.ip_address}</code></td>
                      <td>{user?.role === 'admin' ? <select className="status-select" aria-label={`Status for ${device.name}`} value={device.status} onChange={(event) => void updateStatus(device, event.target.value as DeviceStatus)}><option value="online">Online</option><option value="offline">Offline</option></select> : <span className={`status status-${device.status}`}><span />{device.status}</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="inventory-footer">
            <span><Check aria-hidden="true" /> Data sourced from FastAPI</span>
            <span>GET <code>/devices</code>{hasFilters ? ' with filters' : ''}</span>
          </div>
        </section>

        <footer className="page-footer">
          <span>NETPULSE <span className="footer-separator">/</span> DEVICE OPERATIONS</span>
          <span>Inventory syncs on page load and manual refresh</span>
        </footer>
      </main>

      {formOpen && (
        <div className="dialog-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !submitting) setFormOpen(false)
        }}>
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="form-title">
            <div className="dialog-heading">
              <div><div className="section-kicker">DEVICE REGISTER</div><h2 id="form-title">Add a device</h2></div>
              <button className="dialog-close" type="button" onClick={() => setFormOpen(false)} disabled={submitting} aria-label="Close form"><X aria-hidden="true" /></button>
            </div>
            <form className="device-form" onSubmit={submitDevice}>
              <label>Device name<input required minLength={1} maxLength={100} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} autoFocus /></label>
              <label>Device type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label>
              <label>IPv4 address<input required inputMode="decimal" placeholder="192.168.1.10" pattern="(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])(?:\.(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])){3}" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} /></label>
              <label>Status<select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}><option value="online">Online</option><option value="offline">Offline</option></select></label>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="form-actions">
                <button className="cancel-button" type="button" onClick={() => setFormOpen(false)} disabled={submitting}>Cancel</button>
                <button className="submit-button" type="submit" disabled={submitting}>{submitting ? 'Adding…' : 'Add device'}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const { user } = useAuth()
  return user ? <Dashboard /> : <LoginPage />
}
