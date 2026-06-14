import React, { Component, ErrorInfo, ReactNode } from 'react'
import { AlertTriangle, RefreshCw, Home } from 'lucide-react'
import { Button } from '../ui/button'

interface Props {
  children?: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
  errorInfo: ErrorInfo | null
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
    errorInfo: null,
  }

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error, errorInfo: null }
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    this.setState({ errorInfo })
    console.error('Uncaught error inside ErrorBoundary:', error, errorInfo)
  }

  private handleReload = () => {
    window.location.reload()
  }

  private handleGoHome = () => {
    window.location.href = '/'
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen w-full flex items-center justify-center p-6 bg-slate-950 text-slate-100 select-none relative overflow-hidden">
          {/* Radial pattern background */}
          <div className="absolute inset-0 -z-10 h-full w-full bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

          <div className="max-w-md w-full bg-slate-900/60 border border-slate-800 backdrop-blur-md rounded-2xl p-8 shadow-2xl flex flex-col items-center text-center animate-in fade-in slide-in-from-top-4 duration-300">
            <div className="h-16 w-16 rounded-2xl bg-rose-500/10 text-rose-500 flex items-center justify-center mb-6">
              <AlertTriangle className="h-8 w-8" />
            </div>

            <h1 className="text-2xl font-extrabold tracking-tight text-white mb-2">
              Oups ! Une erreur s'est produite
            </h1>

            <p className="text-sm text-slate-400 leading-relaxed mb-6">
              Une erreur inattendue a provoqué le plantage de cette page. Pas de panique, vos données sont en sécurité.
            </p>

            <div className="flex flex-col sm:flex-row gap-3 w-full mb-6">
              <Button
                onClick={this.handleReload}
                className="flex-1 flex items-center justify-center gap-2"
              >
                <RefreshCw className="h-4 w-4" />
                Recharger la page
              </Button>
              <Button
                onClick={this.handleGoHome}
                variant="outline"
                className="flex-1 flex items-center justify-center gap-2 border-slate-700 hover:bg-slate-800 text-slate-200"
              >
                <Home className="h-4 w-4" />
                Retour à l'accueil
              </Button>
            </div>

            {this.state.error && (
              <details className="w-full text-left bg-slate-950/80 border border-slate-800/80 rounded-xl p-3.5 text-xs text-rose-300 font-mono overflow-auto max-h-40">
                <summary className="cursor-pointer font-bold text-slate-400 outline-none select-none">
                  Détails techniques
                </summary>
                <p className="mt-2 font-semibold break-all">{this.state.error.toString()}</p>
                {this.state.errorInfo && (
                  <pre className="mt-1 opacity-80 whitespace-pre-wrap">
                    {this.state.errorInfo.componentStack}
                  </pre>
                )}
              </details>
            )}
          </div>
        </div>
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary
