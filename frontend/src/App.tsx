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

type DeviceStatus = 'online' | 'offline'
type DeviceType = 'router' | 'switch' | 'server'

type Device = {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

type DeviceSummary = {
  total_devices: number
  online_count: number
  offline_count: number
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

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [summary, setSummary] = useState<DeviceSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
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
      setError(null)
      try {
        const parameters = new URLSearchParams()
        if (search.trim()) parameters.set('search', search.trim())
        if (statusFilter) parameters.set('status', statusFilter)
        if (typeFilter) parameters.set('device_type', typeFilter)
        const query = parameters.toString()
        const [response, summaryResponse] = await Promise.all([
          fetch(`/devices${query ? `?${query}` : ''}`, { signal: controller.signal }),
          fetch('/devices/summary', { signal: controller.signal }),
        ])
        if (!response.ok) throw await responseError(response)
        if (!summaryResponse.ok) throw await responseError(summaryResponse)
        const payload: unknown = await response.json()
        const summaryPayload: unknown = await summaryResponse.json()
        if (!Array.isArray(payload) || !payload.every(isDevice)) {
          throw new Error('The API response did not match the device inventory format.')
        }
        if (
          typeof summaryPayload !== 'object' || summaryPayload === null ||
          !('total_devices' in summaryPayload) || !('online_count' in summaryPayload) ||
          !('offline_count' in summaryPayload)
        ) {
          throw new Error('The API response did not match the device summary format.')
        }
        setDevices(payload)
        setSummary(summaryPayload as DeviceSummary)
        setUpdatedAt(new Date())
      } catch (loadError) {
        if (loadError instanceof Error && loadError.name === 'AbortError') return
        setError(loadError instanceof Error ? loadError.message : 'Unexpected API error.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshKey, search, statusFilter, typeFilter])

  async function submitDevice(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setFormError(null)
    setSuccessMessage(null)
    try {
      const response = await fetch('/devices', {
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
            <button
              className="add-device-button"
              type="button"
              onClick={() => {
                setFormError(null)
                setSuccessMessage(null)
                setFormOpen(true)
              }}
            >
              <Plus aria-hidden="true" /> Add Device
            </button>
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
            <div className="metric-value">{loading && !summary ? '—' : summary?.total_devices ?? 0}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Inventory records</div>
          </article>
          <article className="metric metric-online">
            <div className="metric-top"><span>Online</span><span className="metric-icon"><Wifi aria-hidden="true" /></span></div>
            <div className="metric-value">{loading && !summary ? '—' : summary?.online_count ?? 0}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Reporting normally</div>
          </article>
          <article className="metric metric-offline">
            <div className="metric-top"><span>Offline</span><span className="metric-icon"><WifiOff aria-hidden="true" /></span></div>
            <div className="metric-value">{loading && !summary ? '—' : summary?.offline_count ?? 0}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Requires attention</div>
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
                      <td><span className={`status status-${device.status}`}><span />{device.status}</span></td>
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

export default App
