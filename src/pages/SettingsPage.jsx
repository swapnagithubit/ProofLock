import { Moon, Server, Sun } from 'lucide-react'
import { API_BASE_URL } from '../services/api'
import { useTheme } from '../context/ThemeContext'

export default function SettingsPage() {
  const { theme, setTheme } = useTheme()
  return (
    <div className="page settings-page">
      <div className="page-heading">
        <p className="eyebrow">Preferences</p>
        <h1>Settings</h1>
        <p>Only preferences supported by the frontend or exposed by the backend are shown.</p>
      </div>
      <section className="settings-card">
        <div className="settings-label"><h2>Appearance</h2><p>Choose the interface theme.</p></div>
        <div className="theme-options">
          <button className={theme === 'light' ? 'selected' : ''} onClick={() => setTheme('light')}><Sun size={18} />Light</button>
          <button className={theme === 'dark' ? 'selected' : ''} onClick={() => setTheme('dark')}><Moon size={18} />Dark</button>
        </div>
      </section>
      <section className="settings-card">
        <div className="settings-label"><h2>Backend connection</h2><p>Read-only API configuration.</p></div>
        <div className="connection-row"><Server size={18} /><code>{API_BASE_URL}</code></div>
        <p className="settings-note">Model selection, retrieval top-K, chunk size, overlap, and generation controls are not exposed by the API and cannot be changed here.</p>
      </section>
    </div>
  )
}
