import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Bot,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Clock3,
  FileText,
  Menu,
  Plus,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react'

const nav = [
  { to: '/', label: 'AI Assistant', icon: Bot },
  { to: '/documents', label: 'My Documents', icon: FileText },
  { to: '/knowledge', label: 'Knowledge Base', icon: BookOpen },
  { to: '/history', label: 'Search History', icon: Clock3 },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function Sidebar({ collapsed, setCollapsed, mobile, setMobile }) {
  return (
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobile ? 'mobile-open' : ''}`}>
      <div className="flex h-16 items-center justify-between px-4">
        <Link to="/" className="flex items-center gap-3 overflow-hidden" onClick={() => setMobile(false)}>
          <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-blue-600 text-white shadow-lg shadow-blue-600/20">
            <ShieldCheck size={20} />
          </div>
          <span className="brand-name">ProofLock</span>
        </Link>
        <button className="icon-button mobile-close" onClick={() => setMobile(false)} aria-label="Close navigation">
          <X size={19} />
        </button>
      </div>
      <div className="px-3">
        <Link to="/?new=true" className="new-chat" onClick={() => setMobile(false)}>
          <Plus size={18} /><span>New chat</span>
        </Link>
      </div>
      <nav className="mt-5 flex-1 px-3" aria-label="Main navigation">
        {nav.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            title={collapsed ? label : undefined}
            onClick={() => setMobile(false)}
          >
            <Icon size={18} /><span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-slate-200/70 p-3 dark:border-slate-800">
        <button className="nav-item w-full" onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
          <span>{collapsed ? 'Expand' : 'Collapse'}</span>
        </button>
        <div className="mt-3 flex items-center gap-3 rounded-xl px-3 py-2">
          <div className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-slate-900 text-xs font-semibold text-white dark:bg-slate-100 dark:text-slate-900">PL</div>
          <div className="min-w-0 profile-copy">
            <p className="truncate text-sm font-semibold">Local workspace</p>
            <p className="truncate text-xs text-slate-500">ProofLock RAG</p>
          </div>
        </div>
      </div>
    </aside>
  )
}

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobile, setMobile] = useState(false)
  const location = useLocation()
  const title = nav.find((item) => item.to === location.pathname)?.label || 'AI Assistant'

  return (
    <div className="app-shell">
      <Sidebar collapsed={collapsed} setCollapsed={setCollapsed} mobile={mobile} setMobile={setMobile} />
      {mobile && <button className="sidebar-backdrop" onClick={() => setMobile(false)} aria-label="Close navigation" />}
      <main className={`main-area ${collapsed ? 'sidebar-collapsed' : ''}`}>
        <header className="mobile-header">
          <button className="icon-button" onClick={() => setMobile(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <span className="font-semibold">{title}</span>
          <div className="h-8 w-8" />
        </header>
        <Outlet />
      </main>
    </div>
  )
}
