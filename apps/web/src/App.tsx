import React, { useState } from 'react'
import { Activity, Calendar, Users, CreditCard, Sparkles, Shield, Sun, Moon } from 'lucide-react'

function App() {
  const [isDarkMode, setIsDarkMode] = useState(false)

  const toggleTheme = () => {
    setIsDarkMode(!isDarkMode)
    document.documentElement.classList.toggle('dark')
  }

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-300">
      {/* Background patterns */}
      <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

      {/* Header */}
      <header className="sticky top-0 z-50 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-16 items-center justify-between px-6 max-w-7xl mx-auto">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Activity className="h-6 w-6" />
            </div>
            <span className="text-xl font-bold tracking-tight text-primary">CabinetKinés</span>
            <span className="rounded bg-primary/10 px-2 py-0.5 text-xs font-semibold text-primary">MVP</span>
          </div>

          <nav className="flex items-center gap-6">
            <button
              onClick={toggleTheme}
              className="rounded-lg p-2 hover:bg-muted transition-colors"
              aria-label="Toggle theme"
            >
              {isDarkMode ? <Sun className="h-5 w-5 text-yellow-500" /> : <Moon className="h-5 w-5 text-slate-700" />}
            </button>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <main className="container px-6 py-12 max-w-7xl mx-auto flex flex-col items-center">
        <div className="flex flex-col items-center text-center max-w-3xl gap-6 mt-10">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-4 py-1.5 text-sm font-medium text-primary mb-2">
            <Sparkles className="h-4 w-4" />
            <span>Phase 1 : Socle technique initialisé avec succès</span>
          </div>

          <h1 className="text-4xl font-extrabold tracking-tight sm:text-5xl md:text-6xl bg-gradient-to-r from-primary to-blue-600 bg-clip-text text-transparent">
            Gestion Moderne de Cabinet de Kinésithérapie
          </h1>

          <p className="text-lg text-muted-foreground max-w-2xl leading-relaxed">
            Une solution SaaS multi-locataire performante, sécurisée et entièrement localisée pour les praticiens en Tunisie. Gérez vos dossiers patients, vos rendez-vous et votre facturation en toute simplicité.
          </p>

          <div className="flex flex-wrap justify-center gap-4 mt-4">
            <div className="rounded-lg bg-card border border-border px-6 py-3 shadow-sm flex items-center gap-3">
              <Shield className="h-5 w-5 text-emerald-500" />
              <span className="text-sm font-medium">Conformité des données médicales</span>
            </div>
            <div className="rounded-lg bg-card border border-border px-6 py-3 shadow-sm flex items-center gap-3">
              <span className="text-sm font-bold text-primary">DT</span>
              <span className="text-sm font-medium">Localisation Tunisienne (CNAM)</span>
            </div>
          </div>
        </div>

        {/* Features Scaffolding Showcase */}
        <div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-4 w-full mt-20 max-w-6xl">
          {/* Card 1 */}
          <div className="group relative rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:-translate-y-1">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
              <Users className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold mb-2">Dossier Patient (DPI)</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Fiches patients électroniques avec antécédents, évaluations initiales et suivi de l'évolution des séances.
            </p>
          </div>

          {/* Card 2 */}
          <div className="group relative rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:-translate-y-1">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
              <Calendar className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold mb-2">Agenda Interactif</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Planification des rendez-vous par glisser-déposer et prise en charge des séances récurrentes (jusqu'à 15 sessions).
            </p>
          </div>

          {/* Card 3 */}
          <div className="group relative rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:-translate-y-1">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
              <CreditCard className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold mb-2">Facturation & CNAM</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Facturation simplifiée des actes médicaux avec intégration spécifique de la filière CNAM et bordereaux physiques.
            </p>
          </div>

          {/* Card 4 */}
          <div className="group relative rounded-xl border border-border bg-card p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:-translate-y-1">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-4 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300">
              <Sun className="h-6 w-6" />
            </div>
            <h3 className="text-lg font-bold mb-2">Multi-Rôles & Accès</h3>
            <p className="text-sm text-muted-foreground leading-relaxed">
              Séparation stricte des accès praticiens (médical et financier complet) et secrétaires (agenda et accueil uniquement).
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-border mt-28 py-8 w-full bg-card">
        <div className="container px-6 max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
          <p>© 2026 CabinetKinés. Tous droits réservés. Conçu pour le marché tunisien.</p>
          <div className="flex gap-4">
            <span className="rounded bg-muted px-2 py-1 text-xs">V0.1.0-alpha</span>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default App
