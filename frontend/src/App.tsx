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
  Network,
  RefreshCw,
  Router,
  Server,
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

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoading(true)
      setError(null)
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) {
          throw new Error(`The API returned ${response.status} ${response.statusText}.`)
        }
        const payload: unknown = await response.json()
        if (!Array.isArray(payload) || !payload.every(isDevice)) {
          throw new Error('The API response did not match the device inventory format.')
        }
        setDevices(payload)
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
  }, [refreshKey])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length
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
            <div className="metric-value">{loading && !updatedAt ? '—' : devices.length}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Inventory records</div>
          </article>
          <article className="metric metric-online">
            <div className="metric-top"><span>Online</span><span className="metric-icon"><Wifi aria-hidden="true" /></span></div>
            <div className="metric-value">{loading && !updatedAt ? '—' : onlineCount}</div>
            <div className="metric-foot"><span className="metric-indicator" /> Reporting normally</div>
          </article>
          <article className="metric metric-offline">
            <div className="metric-top"><span>Offline</span><span className="metric-icon"><WifiOff aria-hidden="true" /></span></div>
            <div className="metric-value">{loading && !updatedAt ? '—' : offlineCount}</div>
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
              <h3>No devices registered</h3>
              <p>The API responded successfully, but the inventory is empty.</p>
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
            <span>GET <code>/devices</code></span>
          </div>
        </section>

        <footer className="page-footer">
          <span>NETPULSE <span className="footer-separator">/</span> DEVICE OPERATIONS</span>
          <span>Inventory syncs on page load and manual refresh</span>
        </footer>
      </main>
    </div>
  )
}

export default App
