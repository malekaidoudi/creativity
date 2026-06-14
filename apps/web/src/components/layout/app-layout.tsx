import React, { useState, useEffect, useRef } from 'react'
import { Outlet, Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../providers/auth-provider'
import { useTheme } from '../../providers/theme-provider'
import {
  Activity,
  Calendar,
  Users,
  CreditCard,
  Settings,
  ChevronDown,
  LogOut,
  Sun,
  Moon,
  Menu,
  X,
  ChevronRight,
  Shield,
} from 'lucide-react'

export const AppLayout = () => {
  const { user, logout } = useAuth()
  const { theme, setTheme } = useTheme()
  const location = useLocation()
  const navigate = useNavigate()

  // Responsive state
  const [isMobileOpen, setIsMobileOpen] = useState(false)
  const [isProfileMenuOpen, setIsProfileMenuOpen] = useState(false)

  // Compute current dark mode status from global theme context and system settings
  const isDarkMode =
    theme === 'dark' ||
    (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)

  const profileRef = useRef<HTMLDivElement>(null)

  // Sync theme switch
  const toggleTheme = () => {
    setTheme(isDarkMode ? 'light' : 'dark')
  }

  // Handle click outside for profile dropdown
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileMenuOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  // Close mobile sidebar on route transition
  useEffect(() => {
    setIsMobileOpen(false)
  }, [location.pathname])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  // Dynamic Breadcrumb Mapper
  const getBreadcrumbs = () => {
    const parts = location.pathname.split('/').filter(Boolean)
    const crumbs = [{ label: 'Accueil', path: '/' }]

    if (parts.length === 0) return crumbs

    let currentPath = ''
    parts.forEach((part, idx) => {
      currentPath += `/${part}`
      let label = part

      if (part === 'patients') label = 'Patients'
      else if (part === 'calendar') label = 'Agenda'
      else if (part === 'billing') label = 'Facturation'
      else if (part === 'settings') label = 'Configuration'
      else if (part === 'cabinet') label = 'Cabinet'
      else if (part === 'users') label = 'Membres'
      else if (part === 'appointments') label = 'Séance'
      else if (part.match(/^[0-9a-fA-F-]{36}$/)) {
        if (parts[idx - 1] === 'patients') {
          label = 'Dossier Patient'
        } else if (parts[idx - 1] === 'appointments') {
          label = 'Détails de la Séance'
        } else {
          label = 'Détails'
        }
      }

      crumbs.push({ label, path: currentPath })
    })

    return crumbs
  }

  const crumbs = getBreadcrumbs()
  const isPractitioner = user?.role === 'PRATICIEN'

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-bold transition-all duration-200 ${
      isActive
        ? 'bg-primary text-primary-foreground shadow-sm'
        : 'text-muted-foreground hover:bg-muted hover:text-foreground'
    }`

  const sidebarContent = (
    <div className="flex flex-col h-full bg-card border-r border-border text-foreground select-none">
      {/* Brand logo */}
      <div className="flex h-16 items-center px-6 border-b border-border/60 gap-2shrink-0">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <Activity className="h-6 w-6" />
        </div>
        <span className="text-lg font-bold tracking-tight text-primary">CabinetKinés</span>
      </div>

      {/* Nav Link List */}
      <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
        <NavLink to="/" end className={navLinkClass}>
          <Activity className="h-4.5 w-4.5" />
          <span>Tableau de Bord</span>
        </NavLink>

        <NavLink to="/calendar" className={navLinkClass}>
          <Calendar className="h-4.5 w-4.5" />
          <span>Agenda & RDV</span>
        </NavLink>

        <NavLink to="/patients" className={navLinkClass}>
          <Users className="h-4.5 w-4.5" />
          <span>Dossiers Patients</span>
        </NavLink>

        <NavLink to="/billing" className={navLinkClass}>
          <CreditCard className="h-4.5 w-4.5" />
          <span>Facturation & Règlements</span>
        </NavLink>

        {/* Configurations Header section */}
        {isPractitioner && (
          <div className="pt-6">
            <h5 className="px-3.5 mb-2 text-[10px] font-bold text-muted-foreground uppercase tracking-widest">
              Paramètres
            </h5>
            <div className="space-y-1.5">
              <NavLink to="/settings/cabinet" className={navLinkClass}>
                <Settings className="h-4.5 w-4.5" />
                <span>Configuration Cabinet</span>
              </NavLink>
              <NavLink to="/settings/users" className={navLinkClass}>
                <Shield className="h-4.5 w-4.5" />
                <span>Membres du Cabinet</span>
              </NavLink>
            </div>
          </div>
        )}
      </nav>

      {/* Sidebar Footer info */}
      <div className="p-4 border-t border-border/60 shrink-0 bg-muted/10">
        <div className="text-[10px] text-muted-foreground font-semibold flex items-center justify-between">
          <span>Version 0.1.0-alpha</span>
          <span className="rounded bg-muted px-1.5 py-0.5">SaaS</span>
        </div>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-background text-foreground flex relative overflow-hidden">
      {/* Background radial pattern */}
      <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

      {/* Desktop sidebar */}
      <aside className="hidden md:block w-[260px] h-screen shrink-0 sticky top-0">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer (Overlay backdrop) */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm md:hidden transition-all duration-300"
          onClick={() => setIsMobileOpen(false)}
        />
      )}

      {/* Mobile Sidebar sliding panel */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-[260px] bg-card md:hidden transform transition-transform duration-300 ease-in-out ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <button
          onClick={() => setIsMobileOpen(false)}
          className="absolute right-4 top-4 rounded-lg p-1.5 hover:bg-muted text-muted-foreground hover:text-foreground md:hidden"
        >
          <X className="h-5 w-5" />
        </button>
        {sidebarContent}
      </aside>

      {/* Main app panel */}
      <div className="flex-1 flex flex-col min-w-0 max-h-screen overflow-y-auto">
        {/* Top Sticky Header */}
        <header className="sticky top-0 z-30 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 flex h-16 items-center justify-between px-6 shrink-0 select-none">
          {/* Mobile hamburger & Breadcrumbs */}
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsMobileOpen(true)}
              className="md:hidden rounded-lg p-2 hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
              aria-label="Open sidebar"
            >
              <Menu className="h-5 w-5" />
            </button>

            {/* Breadcrumb Navigation Trail */}
            <nav className="hidden sm:flex items-center gap-1.5 text-xs font-semibold text-muted-foreground">
              {crumbs.map((crumb, idx) => (
                <React.Fragment key={idx}>
                  {idx > 0 && <ChevronRight className="h-3 w-3 text-border shrink-0" />}
                  {idx === crumbs.length - 1 ? (
                    <span className="text-foreground font-bold truncate max-w-[150px]">{crumb.label}</span>
                  ) : (
                    <Link to={crumb.path} className="hover:text-foreground transition-colors shrink-0">
                      {crumb.label}
                    </Link>
                  )}
                </React.Fragment>
              ))}
            </nav>
          </div>

          {/* Right Header Panel Actions */}
          <div className="flex items-center gap-4">
            {/* Theme Toggle Button */}
            <button
              onClick={toggleTheme}
              className="rounded-lg p-2 hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
              aria-label="Toggle theme"
            >
              {isDarkMode ? (
                <Sun className="h-4.5 w-4.5 text-yellow-500" />
              ) : (
                <Moon className="h-4.5 w-4.5" />
              )}
            </button>

            {/* Profile Dropdown */}
            <div className="relative" ref={profileRef}>
              <button
                onClick={() => setIsProfileMenuOpen(!isProfileMenuOpen)}
                className="flex items-center gap-2.5 rounded-lg border border-border/60 hover:bg-muted bg-card px-3.5 py-1.5 text-xs font-semibold transition-all duration-200"
              >
                <span className="truncate max-w-[120px]">
                  {user?.firstName} {user?.lastName}
                </span>
                <ChevronDown className={`h-3.5 w-3.5 text-muted-foreground transition-transform duration-200 ${
                  isProfileMenuOpen ? 'rotate-180' : ''
                }`} />
              </button>

              {/* Profile Dropdown Menu */}
              {isProfileMenuOpen && (
                <div className="absolute right-0 mt-1.5 w-56 origin-top-right rounded-xl border border-border bg-card shadow-lg p-1.5 z-50 animate-in fade-in slide-in-from-top-2 duration-150">
                  <div className="px-3 py-2 border-b border-border/50 mb-1.5">
                    <p className="text-xs font-extrabold text-foreground truncate">
                      {user?.firstName} {user?.lastName}
                    </p>
                    <span className="text-[10px] text-muted-foreground flex items-center gap-1 mt-0.5 font-bold uppercase tracking-wider">
                      <span
                        className={`inline-block h-1.5 w-1.5 rounded-full ${
                          user?.role === 'PRATICIEN' ? 'bg-emerald-500' : 'bg-blue-500'
                        }`}
                      ></span>
                      {user?.role === 'PRATICIEN' ? 'Praticien' : 'Secrétaire'}
                    </span>
                  </div>

                  {/* Settings shortcuts inside menu for mobile / accessibility */}
                  {isPractitioner && (
                    <div className="block md:hidden border-b border-border/50 pb-1 mb-1">
                      <Link
                        to="/settings/cabinet"
                        onClick={() => setIsProfileMenuOpen(false)}
                        className="w-full flex items-center gap-2 text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-muted text-foreground transition-all"
                      >
                        <Settings className="h-4 w-4 text-slate-500 shrink-0" />
                        Configuration Cabinet
                      </Link>
                    </div>
                  )}

                  <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2 text-left px-3 py-2 rounded-lg text-xs font-semibold hover:bg-destructive/10 text-destructive transition-all"
                  >
                    <LogOut className="h-4 w-4 shrink-0" />
                    Se déconnecter
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Scrollable Main Viewport */}
        <main className="flex-1 p-6 md:p-10 select-none">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default AppLayout
