import React, { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { appointmentService } from '../../services/appointment.service'
import type { Appointment, AppointmentStatus } from '../../types/appointment'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Card, CardContent } from '../../components/ui/card'
import { cn } from '../../lib/utils'
import { Dialog } from '../../components/ui/dialog'
import { PaymentModal } from '../../components/billing/payment-modal'
import { formatTime } from '../../lib/formatters'
import {
  ChevronLeft,
  Calendar,
  Clock,
  Phone,
  Mail,
  User,
  Shield,
  FileText,
  AlertCircle,
  Loader2,
  CheckCircle2,
  Check,
  XCircle,
  UserCheck,
  Play,
  ClipboardList,
  CalendarRange,
  RefreshCw,
  CreditCard,
} from 'lucide-react'

export const AppointmentDetailPage = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const [appointment, setAppointment] = useState<Appointment | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [actionLoading, setActionLoading] = useState(false)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false)

  // Recurring series states
  const [seriesOccurrences, setSeriesOccurrences] = useState<Appointment[]>([])
  const [cancelSeriesPromptOpen, setCancelSeriesPromptOpen] = useState(false)

  const fetchDetails = async () => {
    if (!id) return
    setIsLoading(true)
    setError(null)
    try {
      const data = await appointmentService.getAppointment(id)
      setAppointment(data)

      if (data.recurrenceGroupId) {
        try {
          const list = await appointmentService.getAppointments({
            recurrenceGroupId: data.recurrenceGroupId,
          })
          list.sort((a, b) => new Date(a.startTime).getTime() - new Date(b.startTime).getTime())
          setSeriesOccurrences(list)
        } catch {
          console.error("Failed to load recurring series.")
        }
      } else {
        setSeriesOccurrences([])
      }
    } catch {
      setError('Impossible de charger les détails du rendez-vous.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchDetails()
  }, [id])

  const handleUpdateStatus = async (newStatus: AppointmentStatus, changeSeries?: boolean) => {
    if (!appointment) return
    setError(null)
    setSuccessMessage(null)
    setActionLoading(true)
    try {
      const updated = await appointmentService.updateAppointment(
        appointment.id,
        { status: newStatus },
        changeSeries !== undefined ? { changeSeries } : undefined,
      )
      setAppointment(updated)
      setSuccessMessage(`Statut mis à jour avec succès : ${getStatusLabel(newStatus)}`)
      setTimeout(() => setSuccessMessage(null), 4000)
      fetchDetails()
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      setError(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors de la mise à jour du statut.',
      )
    } finally {
      setActionLoading(false)
    }
  }

  const executeCancel = async (changeSeries: boolean) => {
    setCancelSeriesPromptOpen(false)
    await handleUpdateStatus('CANCELLED', changeSeries)
  }

  const handleCancelAppointment = async () => {
    if (appointment?.recurrenceGroupId) {
      setCancelSeriesPromptOpen(true)
      return
    }
    if (!window.confirm('Êtes-vous sûr de vouloir annuler ce rendez-vous ?')) return
    await handleUpdateStatus('CANCELLED', false)
  }

  const getStatusLabel = (status: AppointmentStatus) => {
    switch (status) {
      case 'SCHEDULED':
        return 'Planifié'
      case 'CONFIRMED':
        return 'Confirmé'
      case 'WAITING':
        return 'En salle d\'attente'
      case 'PRESENT':
        return 'En séance'
      case 'ABSENT':
        return 'Absent'
      case 'CANCELLED':
        return 'Annulé'
      default:
        return status
    }
  }

  const getStatusColorBadge = (status: AppointmentStatus) => {
    switch (status) {
      case 'SCHEDULED':
        return 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/45 dark:border-blue-900/60 dark:text-blue-300'
      case 'CONFIRMED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/45 dark:border-emerald-900/60 dark:text-emerald-300'
      case 'WAITING':
        return 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/45 dark:border-amber-900/60 dark:text-amber-300'
      case 'PRESENT':
        return 'bg-teal-50 text-teal-700 border-teal-200 dark:bg-teal-950/45 dark:border-teal-900/60 dark:text-teal-300'
      case 'ABSENT':
        return 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/45 dark:border-rose-900/60 dark:text-rose-300'
      case 'CANCELLED':
        return 'bg-slate-50 text-slate-500 border-slate-200 dark:bg-slate-900/45 dark:border-slate-800 dark:text-slate-400'
      default:
        return 'bg-slate-50 text-slate-500 border-slate-200'
    }
  }

  const formatDate = (dateStr: string) => {
    try {
      const date = new Date(dateStr)
      return date.toLocaleDateString('fr-FR', {
        weekday: 'long',
        day: '2-digit',
        month: 'long',
        year: 'numeric',
      })
    } catch {
      return 'N/A'
    }
  }

  const formatTimeRange = (startStr: string, endStr: string) => {
    try {
      return `${formatTime(startStr)} - ${formatTime(endStr)}`
    } catch {
      return 'N/A'
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm text-muted-foreground">Chargement du rendez-vous...</p>
      </div>
    )
  }

  if (error || !appointment) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6 text-center gap-4">
        <div className="h-12 w-12 rounded-xl bg-destructive/10 text-destructive flex items-center justify-center">
          <AlertCircle className="h-6 w-6" />
        </div>
        <h3 className="text-xl font-bold">Impossible de charger le rendez-vous</h3>
        <p className="text-sm text-muted-foreground max-w-md">
          {error || 'Le rendez-vous demandé est introuvable.'}
        </p>
        <Link to="/calendar">
          <Button variant="outline">Retour à l'agenda</Button>
        </Link>
      </div>
    )
  }

  const canConfirm = appointment.status === 'SCHEDULED'
  const canMarkWaiting = appointment.status === 'SCHEDULED' || appointment.status === 'CONFIRMED'
  const canStartSession = appointment.status === 'WAITING'
  const canMarkAbsent =
    appointment.status === 'SCHEDULED' ||
    appointment.status === 'CONFIRMED' ||
    appointment.status === 'WAITING'
  const canCancel = appointment.status !== 'CANCELLED' && appointment.status !== 'PRESENT'
  const canWriteEvolution = appointment.status === 'PRESENT' || appointment.status === 'CONFIRMED'

  return (
    <div className="w-full space-y-6 pb-16">
      <div>
        <Link to="/calendar">
          <Button variant="outline" size="sm">
            <ChevronLeft className="h-4 w-4 mr-1.5" />
            Retour à l'agenda
          </Button>
        </Link>
      </div>

      <div className="w-full max-w-7xl mx-auto">
        {successMessage && (
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-4 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-2 mb-6 animate-in fade-in slide-in-from-top-2">
            <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{successMessage}</span>
          </div>
        )}

        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-border/60 pb-6 mb-8">
          <div>
            <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
              Détails administratifs & statut
            </span>
            <h1 className="text-3xl font-extrabold tracking-tight mt-1 flex flex-wrap items-center gap-3">
              Rendez-vous de {appointment.patient?.firstName} {appointment.patient?.lastName}
              {appointment.recurrenceGroupId && (
                <Badge variant="secondary" className="text-xs px-2 py-0.5 rounded font-semibold flex items-center gap-1 border border-border">
                  <RefreshCw className="h-3 w-3 text-muted-foreground animate-spin-slow" />
                  Répétition hebdomadaire
                </Badge>
              )}
              <Badge variant="outline" className={cn('text-xs px-2.5 py-0.5 rounded font-bold uppercase', getStatusColorBadge(appointment.status))}>
                {getStatusLabel(appointment.status)}
              </Badge>
            </h1>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Main Info Cards */}
          <div className="col-span-1 lg:col-span-8 space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              {/* Patient Profile */}
              <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur border border-border shadow-sm">
                <CardContent className="p-6">
                  <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                    <User className="h-4.5 w-4.5 text-primary shrink-0" />
                    <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                      Informations Patient
                    </h3>
                  </div>

                  <dl className="space-y-3.5 text-sm leading-relaxed">
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase">Nom Complet</dt>
                      <dd className="font-extrabold mt-0.5 text-primary hover:underline">
                        <Link to={`/patients/${appointment.patientId}`}>
                          {appointment.patient?.firstName} {appointment.patient?.lastName}
                        </Link>
                      </dd>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <dt className="text-xs font-semibold text-muted-foreground uppercase flex items-center gap-1.5">
                          <Phone className="h-3.5 w-3.5" />
                          Téléphone
                        </dt>
                        <dd className="font-semibold mt-0.5">{appointment.patient?.phone || 'N/A'}</dd>
                      </div>
                      <div>
                        <dt className="text-xs font-semibold text-muted-foreground uppercase flex items-center gap-1.5">
                          <Mail className="h-3.5 w-3.5" />
                          Email
                        </dt>
                        <dd className="font-semibold mt-0.5 truncate">{appointment.patient?.email || 'N/A'}</dd>
                      </div>
                    </div>
                  </dl>
                </CardContent>
              </Card>

              {/* Practitioner info */}
              <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur border border-border shadow-sm">
                <CardContent className="p-6">
                  <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                    <Shield className="h-4.5 w-4.5 text-primary shrink-0" />
                    <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                      Praticien Responsable
                    </h3>
                  </div>

                  <dl className="space-y-3 text-sm leading-relaxed">
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase">Kinésithérapeute</dt>
                      <dd className="font-extrabold mt-0.5">
                        Pr. {appointment.practitioner?.firstName} {appointment.practitioner?.lastName}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase">Cabinet</dt>
                      <dd className="font-medium mt-0.5 text-muted-foreground">
                        Identifiant Cabinet : {appointment.cabinetId.substring(0, 8)}...
                      </dd>
                    </div>
                  </dl>
                </CardContent>
              </Card>
            </div>

            {/* Time Slot & Session Type details */}
            <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur border border-border shadow-sm">
              <CardContent className="p-6">
                <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                  <Calendar className="h-4.5 w-4.5 text-primary shrink-0" />
                  <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                    Détails de la Séance
                  </h3>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 text-sm">
                  <div className="space-y-0.5">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Date</span>
                    <p className="font-extrabold text-foreground capitalize">
                      {formatDate(appointment.startTime)}
                    </p>
                  </div>
                  <div className="space-y-0.5">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      Créneau Horaire
                    </span>
                    <p className="font-extrabold text-foreground">
                      {formatTimeRange(appointment.startTime, appointment.endTime)}
                    </p>
                  </div>
                  <div className="space-y-0.5">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Type de Séance</span>
                    <p className="font-extrabold text-primary">
                      {appointment.sessionType}
                    </p>
                  </div>
                </div>

                {appointment.notes && (
                  <div className="mt-6 pt-4 border-t border-border/50">
                    <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider block mb-1">
                      Notes / Consignes administratives
                    </span>
                    <p className="text-sm leading-relaxed text-muted-foreground bg-muted/20 p-3.5 rounded-lg border border-border/30 whitespace-pre-line">
                      {appointment.notes}
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Operational Status Action Panel (Right Column) */}
          <div className="col-span-1 lg:col-span-4">
            <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-lg relative overflow-hidden">
              <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-primary to-blue-600"></div>
              <CardContent className="p-6">
                <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-5">
                  <FileText className="h-4.5 w-4.5 text-primary shrink-0" />
                  <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                    Workflow & Operations
                  </h3>
                </div>

                <div className="space-y-4">
                  {/* Status Indicator */}
                  <div className="bg-muted/30 p-4 rounded-xl border border-border/40 flex items-center justify-between">
                    <span className="text-xs font-semibold text-muted-foreground uppercase">Statut actuel</span>
                    <span className={cn('text-xs font-bold px-2 py-0.5 rounded border uppercase', getStatusColorBadge(appointment.status))}>
                      {getStatusLabel(appointment.status)}
                    </span>
                  </div>

                  <div className="space-y-2.5 pt-2">
                    {/* Confirm Button */}
                    {canConfirm && (
                      <Button
                        onClick={() => handleUpdateStatus('CONFIRMED')}
                        disabled={actionLoading}
                        className="w-full flex justify-center items-center gap-2"
                      >
                        <Check className="h-4 w-4" />
                        Confirmer le RDV
                      </Button>
                    )}

                    {/* Mark Waiting Button */}
                    {canMarkWaiting && (
                      <Button
                        onClick={() => handleUpdateStatus('WAITING')}
                        disabled={actionLoading}
                        variant="secondary"
                        className="w-full flex justify-center items-center gap-2 border border-border/60"
                      >
                        <UserCheck className="h-4 w-4 text-amber-500 shrink-0" />
                        Signaler l'arrivée (Salle d'attente)
                      </Button>
                    )}

                    {/* Start Session Button */}
                    {canStartSession && (
                      <Button
                        onClick={() => handleUpdateStatus('PRESENT')}
                        disabled={actionLoading}
                        className="w-full flex justify-center items-center gap-2 bg-teal-600 hover:bg-teal-700 text-white"
                      >
                        <Play className="h-4 w-4 fill-white" />
                        Démarrer la séance
                      </Button>
                    )}

                    {/* Mark Absent Button */}
                    {canMarkAbsent && (
                      <Button
                        onClick={() => handleUpdateStatus('ABSENT')}
                        disabled={actionLoading}
                        variant="outline"
                        className="w-full flex justify-center items-center gap-2 border-rose-500/25 hover:bg-rose-500/5 hover:text-rose-600 text-rose-500"
                      >
                        <XCircle className="h-4 w-4 shrink-0" />
                        Patient absent
                      </Button>
                    )}

                    {/* Compose Evolution Note Link */}
                    {canWriteEvolution && (
                      <Button
                        onClick={() =>
                          navigate(
                            `/patients/${appointment.patientId}?openEvolution=true&appointmentId=${appointment.id}`,
                          )
                        }
                        className="w-full flex justify-center items-center gap-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white font-bold"
                      >
                        <ClipboardList className="h-4 w-4 shrink-0" />
                        Rédiger la note d'évolution
                      </Button>
                    )}

                    {/* Register Payment Button */}
                    {appointment.status !== 'CANCELLED' && (
                      <Button
                        onClick={() => setIsPaymentModalOpen(true)}
                        disabled={actionLoading}
                        variant="outline"
                        className="w-full flex justify-center items-center gap-2 border border-emerald-500/25 bg-emerald-500/5 hover:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-bold"
                      >
                        <CreditCard className="h-4 w-4 shrink-0 text-emerald-500" />
                        Enregistrer un règlement
                      </Button>
                    )}

                    {/* Cancel Button */}
                    {canCancel && (
                      <Button
                        onClick={handleCancelAppointment}
                        disabled={actionLoading}
                        variant="ghost"
                        className="w-full flex justify-center items-center gap-2 text-destructive hover:bg-destructive/10"
                      >
                        <XCircle className="h-4 w-4 shrink-0" />
                        Annuler le rendez-vous
                      </Button>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Series Timeline Card */}
            {appointment.recurrenceGroupId && seriesOccurrences.length > 0 && (
              <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-md">
                <CardContent className="p-6">
                  <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                    <CalendarRange className="h-4.5 w-4.5 text-primary shrink-0" />
                    <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                      Série de rendez-vous récurrents
                    </h3>
                  </div>
                  <div className="space-y-2 max-h-[300px] overflow-y-auto pr-1">
                    {seriesOccurrences.map((occ) => {
                      const isActive = occ.id === appointment.id
                      const start = new Date(occ.startTime)
                      const dateFormatted = start.toLocaleDateString('fr-FR', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                      })
                      const timeFormatted = formatTime(start)

                      return (
                        <Link
                          key={occ.id}
                          to={`/appointments/${occ.id}`}
                          className={cn(
                            'flex items-center justify-between p-2.5 rounded-lg border text-xs transition-all hover:bg-muted/50',
                            isActive
                              ? 'border-primary bg-primary/5 font-extrabold text-foreground'
                              : 'border-border/60 text-muted-foreground',
                          )}
                        >
                          <div className="flex items-center gap-2">
                            <span
                              className={cn(
                                'h-2 w-2 rounded-full',
                                isActive ? 'bg-primary' : 'bg-muted-foreground/30',
                              )}
                            />
                            <span>
                              {dateFormatted} à {timeFormatted}
                            </span>
                          </div>
                          <Badge
                            variant="outline"
                            className={cn(
                              'text-[9px] px-1.5 py-0 rounded font-semibold shrink-0 uppercase',
                              getStatusColorBadge(occ.status),
                            )}
                          >
                            {getStatusLabel(occ.status)}
                          </Badge>
                        </Link>
                      )
                    })}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>

      {/* Cancel Recurring Series Modal */}
      <Dialog
        isOpen={cancelSeriesPromptOpen}
        onClose={() => setCancelSeriesPromptOpen(false)}
        title="Annuler le rendez-vous récurrent"
        className="max-w-md"
      >
        <div className="space-y-6 py-2">
          <div className="flex items-center gap-3 border border-border/80 bg-muted/20 p-4 rounded-xl">
            <CalendarRange className="h-6 w-6 text-primary shrink-0" />
            <div>
              <h3 className="font-extrabold text-sm text-foreground">Série récurrente détectée</h3>
              <p className="text-xs text-muted-foreground mt-0.5">
                Ce rendez-vous fait partie d'une série récurrente. Souhaitez-vous annuler uniquement cette séance ou toutes les séances futures de cette série ?
              </p>
            </div>
          </div>

          <div className="flex flex-col gap-3">
            <Button
              type="button"
              variant="destructive"
              onClick={() => executeCancel(false)}
              disabled={actionLoading}
              className="w-full justify-center text-sm font-semibold h-11"
            >
              Modifier uniquement ce rendez-vous
            </Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() => executeCancel(true)}
              disabled={actionLoading}
              className="w-full justify-center text-sm font-semibold h-11"
            >
              Modifier toute la série
            </Button>
            <Button
              type="button"
              variant="ghost"
              onClick={() => setCancelSeriesPromptOpen(false)}
              className="w-full justify-center text-xs font-semibold"
            >
              Annuler
            </Button>
          </div>
        </div>
      </Dialog>

      <PaymentModal
        isOpen={isPaymentModalOpen}
        onClose={() => setIsPaymentModalOpen(false)}
        onSuccess={() => {
          setSuccessMessage("Règlement enregistré avec succès !")
          setTimeout(() => setSuccessMessage(null), 5000)
          fetchDetails()
        }}
        patientId={appointment.patientId}
        appointmentId={appointment.id}
      />
    </div>
  )
}

export default AppointmentDetailPage
