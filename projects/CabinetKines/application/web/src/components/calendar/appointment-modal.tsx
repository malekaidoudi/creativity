import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Dialog } from '../ui/dialog'
import { Button } from '../ui/button'
import { Input } from '../ui/input'
import { Label } from '../ui/label'
import { Select } from '../ui/select'
import { patientService } from '../../services/patient.service'
import { userService } from '../../services/user.service'
import { cabinetService } from '../../services/cabinet.service'
import { appointmentService } from '../../services/appointment.service'
import type { Patient } from '../../types/patient'
import type { User } from '../../types/auth'
import type { SessionType } from '../../types/cabinet'
import type { AppointmentStatus } from '../../types/appointment'
import { Search, Loader2, AlertCircle, Trash2, CalendarRange } from 'lucide-react'
import { formatCurrency } from '../../lib/formatters'

const appointmentFormSchema = z.object({
  patientId: z.string().uuid('Veuillez sélectionner un patient'),
  practitionerId: z.string().uuid('Veuillez sélectionner un praticien'),
  date: z.string().min(1, 'La date est requise'),
  startTime: z.string().min(1, 'L\'heure de début est requise'),
  endTime: z.string().min(1, 'L\'heure de fin est requise'),
  sessionType: z.string().min(1, 'Le type de séance est requis'),
  notes: z.string().optional(),
  isRecurring: z.boolean().default(false),
  recurrenceCount: z
    .number()
    .min(1, 'Le nombre de récurrences doit être au moins 1')
    .max(12, 'Le nombre maximum de récurrences est de 12')
    .optional()
    .or(z.literal(NaN)),
})

type AppointmentFormValues = z.infer<typeof appointmentFormSchema>

interface AppointmentModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
  selectedDate?: string | null // Format YYYY-MM-DD
  selectedTime?: string | null // Format HH:MM
  appointmentId?: string | null // Set when editing
  selectedPractitionerId?: string // Prefilled practitioner filter
}

export const AppointmentModal = ({
  isOpen,
  onClose,
  onSuccess,
  selectedDate,
  selectedTime,
  appointmentId,
  selectedPractitionerId,
}: AppointmentModalProps) => {
  const isEdit = !!appointmentId

  // Options states
  const [practitioners, setPractitioners] = useState<User[]>([])
  const [sessionTypes, setSessionTypes] = useState<SessionType[]>([])

  // Search patient states
  const [patientSearch, setPatientSearch] = useState('')
  const [patientsList, setPatientsList] = useState<Patient[]>([])
  const [isSearchingPatients, setIsSearchingPatients] = useState(false)
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null)

  // Loading & error states
  const [isLoadingDetails, setIsLoadingDetails] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const [appointmentStatus, setAppointmentStatus] = useState<AppointmentStatus>('SCHEDULED')

  // Recurring appointment states
  const [loadedAppointment, setLoadedAppointment] = useState<Appointment | null>(null)
  const [showSeriesPrompt, setShowSeriesPrompt] = useState<'update' | 'delete' | null>(null)
  const [pendingValues, setPendingValues] = useState<AppointmentFormValues | null>(null)

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    formState: { errors },
  } = useForm<AppointmentFormValues>({
    resolver: zodResolver(appointmentFormSchema),
    defaultValues: {
      patientId: '',
      practitionerId: selectedPractitionerId || '',
      date: selectedDate || new Date().toISOString().split('T')[0],
      startTime: selectedTime || '09:00',
      endTime: '',
      sessionType: '',
      notes: '',
      isRecurring: false,
      recurrenceCount: 1,
    },
  })

  const watchIsRecurring = watch('isRecurring')
  const watchSessionType = watch('sessionType')
  const watchStartTime = watch('startTime')

  // Fetch initial config option values
  useEffect(() => {
    if (isOpen) {
      userService.getUsers().then((users) => {
        setPractitioners(users.filter((u) => u.role === 'PRATICIEN' && u.isActive))
      })
      cabinetService.getCabinet().then((cab) => {
        setSessionTypes(cab.sessionTypes || [])
      })
    }
  }, [isOpen])

  // Initialize/Prefill values
  useEffect(() => {
    if (isOpen) {
      setShowSeriesPrompt(null)
      setPendingValues(null)
      if (isEdit && appointmentId) {
        setIsLoadingDetails(true)
        setFormError(null)
        appointmentService
          .getAppointment(appointmentId)
          .then((appt) => {
            setLoadedAppointment(appt)
            if (appt.patient) {
              setSelectedPatient(appt.patient)
              setValue('patientId', appt.patient.id)
            }
            setValue('practitionerId', appt.practitionerId)
            setAppointmentStatus(appt.status)

            const localStart = new Date(appt.startTime)
            const localEnd = new Date(appt.endTime)

            const yyyy = localStart.getFullYear()
            const mm = String(localStart.getMonth() + 1).padStart(2, '0')
            const dd = String(localStart.getDate()).padStart(2, '0')

            setValue('date', `${yyyy}-${mm}-${dd}`)
            setValue(
              'startTime',
              `${String(localStart.getHours()).padStart(2, '0')}:${String(
                localStart.getMinutes(),
              ).padStart(2, '0')}`,
            )
            setValue(
              'endTime',
              `${String(localEnd.getHours()).padStart(2, '0')}:${String(
                localEnd.getMinutes(),
              ).padStart(2, '0')}`,
            )
            setValue('sessionType', appt.sessionType)
            setValue('notes', appt.notes || '')
            setValue('isRecurring', false)
          })
          .catch(() => {
            setFormError('Impossible de charger les détails du rendez-vous.')
          })
          .finally(() => {
            setIsLoadingDetails(false)
          })
      } else {
        // Create mode defaults
        setLoadedAppointment(null)
        reset({
          patientId: '',
          practitionerId: selectedPractitionerId || '',
          date: selectedDate || new Date().toISOString().split('T')[0],
          startTime: selectedTime || '09:00',
          endTime: '',
          sessionType: '',
          notes: '',
          isRecurring: false,
          recurrenceCount: 1,
        })
        setSelectedPatient(null)
        setPatientSearch('')
        setPatientsList([])
        setAppointmentStatus('SCHEDULED')
        setFormError(null)
      }
    } else {
      setLoadedAppointment(null)
      setShowSeriesPrompt(null)
      setPendingValues(null)
    }
  }, [isOpen, isEdit, appointmentId, selectedDate, selectedTime, selectedPractitionerId, setValue, reset])

  // Reactive end-time recalculation based on session type duration
  useEffect(() => {
    if (watchSessionType && watchStartTime) {
      const selectedType = sessionTypes.find((s) => s.name === watchSessionType)
      if (selectedType) {
        const [h, m] = watchStartTime.split(':').map(Number)
        const totalMinutes = h * 60 + m + selectedType.duration
        const endH = String(Math.floor(totalMinutes / 60) % 24).padStart(2, '0')
        const endM = String(totalMinutes % 60).padStart(2, '0')
        setValue('endTime', `${endH}:${endM}`)
      }
    }
  }, [watchSessionType, watchStartTime, sessionTypes, setValue])

  // Patient live search
  useEffect(() => {
    if (patientSearch.trim().length >= 2) {
      setIsSearchingPatients(true)
      const delay = setTimeout(() => {
        patientService
          .getPatients({ search: patientSearch, limit: 5 })
          .then((res) => {
            setPatientsList(res.data)
          })
          .catch(() => {})
          .finally(() => {
            setIsSearchingPatients(false)
          })
      }, 300)
      return () => clearTimeout(delay)
    } else {
      setPatientsList([])
    }
  }, [patientSearch])

  const selectPatient = (patient: Patient) => {
    setSelectedPatient(patient)
    setValue('patientId', patient.id)
    setPatientsList([])
    setPatientSearch('')
  }

  const clearPatient = () => {
    setSelectedPatient(null)
    setValue('patientId', '')
  }

  const executeSubmit = async (values: AppointmentFormValues, changeSeries?: boolean) => {
    setFormError(null)
    setIsSubmitting(true)
    try {
      // Build ISO UTC datetime string from local inputs
      const startDateTimeStr = `${values.date}T${values.startTime}:00`
      const endDateTimeStr = `${values.date}T${values.endTime}:00`

      const startTimeIso = new Date(startDateTimeStr).toISOString()
      const endTimeIso = new Date(endDateTimeStr).toISOString()

      if (isEdit && appointmentId) {
        // Edit mode
        await appointmentService.updateAppointment(
          appointmentId,
          {
            startTime: startTimeIso,
            endTime: endTimeIso,
            sessionType: values.sessionType,
            status: appointmentStatus,
            notes: values.notes || null,
          },
          changeSeries !== undefined ? { changeSeries } : undefined,
        )
      } else {
        // Create mode
        await appointmentService.createAppointment({
          patientId: values.patientId,
          practitionerId: values.practitionerId,
          startTime: startTimeIso,
          endTime: endTimeIso,
          sessionType: values.sessionType,
          notes: values.notes || undefined,
          recurrenceFrequency: values.isRecurring ? 'weekly' : 'none',
          recurrenceCount: values.isRecurring ? Number(values.recurrenceCount) : undefined,
        })
      }

      onSuccess()
      onClose()
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setFormError(
        err.response?.data?.error?.message ||
          'Une erreur est survenue lors de l\'enregistrement du rendez-vous.',
      )
    } finally {
      setIsSubmitting(false)
      setShowSeriesPrompt(null)
      setPendingValues(null)
    }
  }

  const onSubmit = async (values: AppointmentFormValues) => {
    if (isEdit && appointmentId && loadedAppointment?.recurrenceGroupId) {
      setPendingValues(values)
      setShowSeriesPrompt('update')
      return
    }
    await executeSubmit(values)
  }

  const executeDelete = async (changeSeries: boolean) => {
    if (!appointmentId) return
    setFormError(null)
    setIsDeleting(true)
    try {
      await appointmentService.deleteAppointment(appointmentId, { changeSeries })
      onSuccess()
      onClose()
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setFormError(
        err.response?.data?.error?.message ||
          'Une erreur est survenue lors de la suppression.',
      )
    } finally {
      setIsDeleting(false)
      setShowSeriesPrompt(null)
    }
  }

  const handleDelete = async () => {
    if (!appointmentId) return
    if (loadedAppointment?.recurrenceGroupId) {
      setShowSeriesPrompt('delete')
      return
    }
    if (!window.confirm('Êtes-vous sûr de vouloir supprimer ce rendez-vous ?')) return
    await executeDelete(false)
  }

  return (
    <Dialog
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? 'Modifier le rendez-vous' : 'Prendre un rendez-vous'}
      className="max-w-lg max-h-[92vh] overflow-y-auto"
    >
      {isLoadingDetails ? (
        <div className="py-12 flex flex-col items-center justify-center gap-2">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Chargement des détails...</p>
        </div>
      ) : showSeriesPrompt ? (
        <div className="space-y-6 py-4">
          <div className="flex items-center gap-3 border border-border/80 bg-muted/20 p-4 rounded-xl">
            <CalendarRange className="h-6 w-6 text-primary shrink-0" />
            <div>
              <h3 className="font-extrabold text-base">Série récurrente détectée</h3>
              <p className="text-xs text-muted-foreground mt-0.5">
                Ce rendez-vous fait partie d'une série récurrente. Souhaitez-vous appliquer cette action à cette occurrence uniquement ou à toutes les occurrences futures ?
              </p>
            </div>
          </div>

          <div className="flex flex-col gap-3">
            {showSeriesPrompt === 'update' ? (
              <>
                <Button
                  type="button"
                  variant="default"
                  onClick={() => pendingValues && executeSubmit(pendingValues, false)}
                  isLoading={isSubmitting}
                  className="w-full justify-center text-sm font-semibold h-11"
                >
                  Modifier uniquement ce rendez-vous
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => pendingValues && executeSubmit(pendingValues, true)}
                  isLoading={isSubmitting}
                  className="w-full justify-center text-sm font-semibold h-11"
                >
                  Modifier toute la série
                </Button>
              </>
            ) : (
              <>
                <Button
                  type="button"
                  variant="destructive"
                  onClick={() => executeDelete(false)}
                  isLoading={isDeleting}
                  className="w-full justify-center text-sm font-semibold h-11"
                >
                  Supprimer cette occurrence
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => executeDelete(true)}
                  isLoading={isDeleting}
                  className="w-full justify-center text-sm font-semibold h-11"
                >
                  Supprimer toute la série
                </Button>
              </>
            )}
            
            <Button
              type="button"
              variant="ghost"
              onClick={() => {
                setShowSeriesPrompt(null)
                setPendingValues(null)
              }}
              className="w-full justify-center text-xs font-semibold"
            >
              Annuler
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-4 pt-1">
          {formError && (
            <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2">
              <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
              <span>{formError}</span>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {/* Patient Picker */}
            <div className="space-y-1.5 relative">
              <Label>Patient <span className="text-destructive">*</span></Label>
              {selectedPatient ? (
                <div className="flex items-center justify-between border border-emerald-500/25 bg-emerald-500/5 dark:bg-emerald-500/10 rounded-lg p-2.5 px-3">
                  <div className="flex flex-col">
                    <span className="font-bold text-sm text-emerald-700 dark:text-emerald-400">
                      {selectedPatient.firstName} {selectedPatient.lastName}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {selectedPatient.phone || 'Aucun téléphone'}
                    </span>
                  </div>
                  {!isEdit && (
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={clearPatient}
                      className="text-xs hover:bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
                    >
                      Changer
                    </Button>
                  )}
                </div>
              ) : (
                <>
                  <div className="relative">
                    <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                    <Input
                      placeholder="Saisissez au moins 2 lettres pour rechercher..."
                      value={patientSearch}
                      onChange={(e) => setPatientSearch(e.target.value)}
                      className="pl-9 h-10"
                      disabled={isEdit}
                    />
                    {isSearchingPatients && (
                      <Loader2 className="absolute right-3 top-3 h-4 w-4 animate-spin text-muted-foreground" />
                    )}
                  </div>
                  {errors.patientId && (
                    <p className="text-xs font-semibold text-destructive">{errors.patientId.message}</p>
                  )}

                  {patientsList.length > 0 && (
                    <div className="absolute z-20 left-0 right-0 mt-1 rounded-lg border border-border bg-card shadow-lg max-h-48 overflow-y-auto divide-y divide-border/60">
                      {patientsList.map((p) => (
                        <button
                          key={p.id}
                          type="button"
                          onClick={() => selectPatient(p)}
                          className="w-full text-left px-4 py-2 hover:bg-muted text-sm flex items-center justify-between transition-colors"
                        >
                          <span className="font-semibold">{p.firstName} {p.lastName}</span>
                          <span className="text-xs text-muted-foreground">{p.phone || 'Pas de tél'}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Practitioner Dropdown */}
            <div className="space-y-1.5">
              <Label htmlFor="practitionerId">Praticien <span className="text-destructive">*</span></Label>
              <Select
                id="practitionerId"
                disabled={isEdit}
                {...register('practitionerId')}
              >
                <option value="">-- Sélectionner un praticien --</option>
                {practitioners.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.firstName} {p.lastName}
                  </option>
                ))}
              </Select>
              {errors.practitionerId && (
                <p className="text-xs font-semibold text-destructive">{errors.practitionerId.message}</p>
              )}
            </div>

            {/* Date & Hours row */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="date">Date <span className="text-destructive">*</span></Label>
                <Input id="date" type="date" {...register('date')} />
                {errors.date && (
                  <p className="text-xs font-semibold text-destructive">{errors.date.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="startTime">Début <span className="text-destructive">*</span></Label>
                <Input id="startTime" type="time" {...register('startTime')} />
                {errors.startTime && (
                  <p className="text-xs font-semibold text-destructive">{errors.startTime.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="endTime">Fin <span className="text-destructive">*</span></Label>
                <Input id="endTime" type="time" {...register('endTime')} />
                {errors.endTime && (
                  <p className="text-xs font-semibold text-destructive">{errors.endTime.message}</p>
                )}
              </div>
            </div>

            {/* Session Type */}
            <div className="space-y-1.5">
              <Label htmlFor="sessionType">Type de séance <span className="text-destructive">*</span></Label>
              <Select id="sessionType" {...register('sessionType')}>
                <option value="">-- Sélectionner le type --</option>
                {sessionTypes.map((s) => (
                  <option key={s.name} value={s.name}>
                    {s.name} ({s.duration} min - {formatCurrency(s.price, 'DT')})
                  </option>
                ))}
              </Select>
              {errors.sessionType && (
                <p className="text-xs font-semibold text-destructive">{errors.sessionType.message}</p>
              )}
            </div>

            {/* Status Dropdown (Edit Mode Only) */}
            {isEdit && (
              <div className="space-y-1.5">
                <Label htmlFor="status">Statut du rendez-vous</Label>
                <Select
                  id="status"
                  value={appointmentStatus}
                  onChange={(e) => setAppointmentStatus(e.target.value as AppointmentStatus)}
                >
                  <option value="SCHEDULED">Planifié (Bleu)</option>
                  <option value="CONFIRMED">Confirmé (Vert)</option>
                  <option value="WAITING">En attente (Jaune)</option>
                  <option value="PRESENT">Présent (Vert émeraude)</option>
                  <option value="ABSENT">Absent (Rouge)</option>
                  <option value="CANCELLED">Annulé (Gris)</option>
                </Select>
              </div>
            )}

            {/* Notes */}
            <div className="space-y-1.5">
              <Label htmlFor="notes">Notes</Label>
              <textarea
                id="notes"
                className="flex min-h-[70px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring text-foreground"
                placeholder="Indications cliniques, spécificités..."
                {...register('notes')}
              />
            </div>

            {/* Recurrence Fields (Create Mode Only) */}
            {!isEdit && (
              <div className="border border-border/60 rounded-xl p-4 bg-muted/20 space-y-4">
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="isRecurring"
                    className="rounded border-input text-primary focus:ring-ring h-4 w-4 cursor-pointer"
                    {...register('isRecurring')}
                  />
                  <label
                    htmlFor="isRecurring"
                    className="text-sm font-bold cursor-pointer text-foreground/90 flex items-center gap-1.5 select-none"
                  >
                    <CalendarRange className="h-4 w-4 text-primary shrink-0" />
                    Rendez-vous récurrent hebdomadaire
                  </label>
                </div>

                {watchIsRecurring && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1 animate-in fade-in slide-in-from-top-2 duration-200">
                    <div className="space-y-1.5">
                      <Label htmlFor="recurrenceCount">Nombre de semaines (1-12)</Label>
                      <Input
                        id="recurrenceCount"
                        type="number"
                        min={1}
                        max={12}
                        error={!!errors.recurrenceCount}
                        {...register('recurrenceCount', { valueAsNumber: true })}
                      />
                      {errors.recurrenceCount && (
                        <p className="text-xs font-semibold text-destructive">
                          {errors.recurrenceCount.message}
                        </p>
                      )}
                    </div>
                    <div className="text-xs text-muted-foreground flex items-end pb-2">
                      <span>
                        Les séances seront planifiées le même jour de la semaine à la même heure
                        pendant le nombre de semaines choisi.
                      </span>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Actions Footer */}
            <div className="flex justify-between items-center pt-4 border-t border-border/50">
              <div>
                {isEdit && (
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={handleDelete}
                    isLoading={isDeleting}
                    className="text-destructive hover:bg-destructive/10 hover:text-destructive gap-1.5"
                  >
                    <Trash2 className="h-4.5 w-4.5" />
                    Supprimer
                  </Button>
                )}
              </div>

              <div className="flex gap-2">
                <Button type="button" variant="outline" onClick={onClose}>
                  Annuler
                </Button>
                <Button type="submit" isLoading={isSubmitting}>
                  {isEdit ? 'Mettre à jour' : 'Planifier'}
                </Button>
              </div>
            </div>
          </form>
        </div>
      )}
    </Dialog>
  )
}
