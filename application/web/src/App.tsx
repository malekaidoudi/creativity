import React from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate, Link } from 'react-router-dom'
import { useAuth } from './providers/auth-provider'
import { ProtectedRoute } from './components/auth/protected-route'
import { LoginPage } from './pages/auth/login-page'
import { RegisterPage } from './pages/auth/register-page'
import { UsersPage } from './pages/settings/users-page'
import { CabinetPage } from './pages/settings/cabinet-page'
import { PatientsPage } from './pages/patients/patients-page'
import { PatientDetailPage } from './pages/patients/patient-detail-page'
import { CalendarPage } from './pages/calendar/calendar-page'
import { AppointmentDetailPage } from './pages/appointments/appointment-detail-page'
import { BillingPage } from './pages/billing/billing-page'
import { AppLayout } from './components/layout/app-layout'
import { cabinetService } from './services/cabinet.service'
import {
  Shield,
  Users,
  Calendar,
  CreditCard,
} from 'lucide-react'
import { Button } from './components/ui/button'

// Dashboard / Landing Home Panel for Authenticated Users
function DashboardHome() {
  const { user } = useAuth()
  const [cabinetName, setCabinetName] = React.useState<string>('')

  React.useEffect(() => {
    const fetchCabinet = async () => {
      try {
        const cab = await cabinetService.getCabinet()
        setCabinetName(cab.name)
      } catch (err) {
        console.error('Failed to fetch cabinet name:', err)
      }
    }
    fetchCabinet()
  }, [])

  return (
    <div className="w-full flex flex-col items-center">
      <div className="flex flex-col items-center text-center max-w-3xl gap-6 mt-6">
        <h2 className="text-3xl font-extrabold tracking-tight sm:text-4xl md:text-5xl bg-gradient-to-r from-primary to-blue-600 bg-clip-text text-transparent">
          Bienvenue sur votre espace de travail
        </h2>

        <p className="text-md text-muted-foreground max-w-xl leading-relaxed">
          Cabinet :{' '}
          <span className="font-semibold text-foreground bg-muted px-2.5 py-1 rounded border border-border">
            {cabinetName || 'Chargement...'}
          </span>
        </p>
      </div>

      {/* Feature Dashboard Scaffolding */}
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4 w-full mt-14 max-w-6xl">
        {/* Card 1 */}
        <Link
          to="/patients"
          className="group rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer text-left block"
        >
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
            <Users className="h-6 w-6" />
          </div>
          <h3 className="text-lg font-bold mb-1">Dossiers Patients</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Consulter, ajouter ou modifier les dossiers médicaux de vos patients.
          </p>
        </Link>

        {/* Card 2 */}
        <Link
          to="/calendar"
          className="group rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer text-left block"
        >
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
            <Calendar className="h-6 w-6" />
          </div>
          <h3 className="text-lg font-bold mb-1">Agenda & Rendez-vous</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Planification interactive de séances individuelles et récurrentes.
          </p>
        </Link>

        {/* Card 3 */}
        <Link
          to="/billing"
          className="group rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 cursor-pointer text-left block"
        >
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
            <CreditCard className="h-6 w-6" />
          </div>
          <h3 className="text-lg font-bold mb-1">Facturation & CNAM</h3>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Enregistrez les paiements et exportez des bordereaux CNAM.
          </p>
        </Link>

        {/* Card 4 */}
        <div className="group rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 flex flex-col justify-between">
          <div>
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
              <Shield className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold mb-1">Gestion du Cabinet</h3>
            <p className="text-xs text-muted-foreground leading-relaxed mb-4">
              {user?.role === 'PRATICIEN'
                ? "Gérez les comptes d'utilisateurs, les tarifs et l'agenda."
                : 'Consultez les coordonnées et horaires du cabinet.'}
            </p>
          </div>
          <div className="space-y-2">
            {user?.role === 'PRATICIEN' ? (
              <>
                <Link to="/settings/cabinet">
                  <Button variant="outline" size="sm" className="w-full">
                    Configuration du Cabinet
                  </Button>
                </Link>
                <Link to="/settings/users">
                  <Button variant="outline" size="sm" className="w-full">
                    Membres du Cabinet
                  </Button>
                </Link>
              </>
            ) : (
              <Link to="/settings/cabinet">
                <Button variant="outline" size="sm" className="w-full">
                  Consulter le Cabinet
                </Button>
              </Link>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export function App() {
  return (
    <Router>
      <Routes>
        {/* Auth routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Guarded app routes inside the Layout shell */}
        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/" element={<DashboardHome />} />
          <Route path="/settings/cabinet" element={<CabinetPage />} />
          <Route path="/patients" element={<PatientsPage />} />
          <Route path="/patients/:id" element={<PatientDetailPage />} />
          <Route path="/calendar" element={<CalendarPage />} />
          <Route path="/appointments/:id" element={<AppointmentDetailPage />} />
          <Route path="/billing" element={<BillingPage />} />
          <Route
            path="/settings/users"
            element={
              <ProtectedRoute allowedRoles={['PRATICIEN']}>
                <UsersPage />
              </ProtectedRoute>
            }
          />
        </Route>

        {/* Redirect unknown routes */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Router>
  )
}

export default App
