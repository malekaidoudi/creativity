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
import { cabinetService } from '../../services/cabinet.service'
import { appointmentService } from '../../services/appointment.service'
import { paymentService } from '../../services/payment.service'
import type { Patient } from '../../types/patient'
import type { Appointment } from '../../types/appointment'
import { Search, Loader2, AlertCircle } from 'lucide-react'

interface SessionTypeConfig {
  name: string
  price: number
}

interface CabinetSettings {
  sessionTypes: SessionTypeConfig[]
}

const paymentFormSchema = z.object({
  patientId: z.string().uuid('Veuillez sélectionner un patient'),
  appointmentId: z.string().optional().or(z.literal('')),
  amount: z
    .number({ invalid_type_error: 'Le montant doit être un nombre' })
    .min(0, 'Le montant ne peut pas être négatif'),
  paymentMethod: z.enum(['ESPECES', 'CHEQUE', 'CNAM'], {
    errorMap: () => ({ message: 'Veuillez sélectionner un mode de paiement' }),
  }),
  isCnam: z.boolean().default(false),
  cnamReference: z.string().optional().or(z.literal('')),
  notes: z.string().optional().or(z.literal('')),
  paymentDate: z.string().min(1, 'La date est requise'),
})

type PaymentFormValues = z.infer<typeof paymentFormSchema>

interface PaymentModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
  patientId?: string | null // Preselected patient ID if available
  appointmentId?: string | null // Preselected appointment ID if available
  paymentId?: string | null // For editing existing payment
}

export const PaymentModal = ({
  isOpen,
  onClose,
  onSuccess,
  patientId: prefilledPatientId,
  appointmentId: prefilledAppointmentId,
  paymentId,
}: PaymentModalProps) => {
  const isEdit = !!paymentId

  // Options states
  const [cabinet, setCabinet] = useState<CabinetSettings | null>(null)
  const [appointmentsList, setAppointmentsList] = useState<Appointment[]>([])
  const [isLoadingAppointments, setIsLoadingAppointments] = useState(false)

  // Search patient states
  const [patientSearch, setPatientSearch] = useState('')
  const [patientsList, setPatientsList] = useState<Patient[]>([])
  const [isSearchingPatients, setIsSearchingPatients] = useState(false)
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null)

  // Loading & error states
  const [isLoadingDetails, setIsLoadingDetails] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    reset,
    formState: { errors },
  } = useForm<PaymentFormValues>({
    resolver: zodResolver(paymentFormSchema),
    defaultValues: {
      patientId: '',
      appointmentId: '',
      amount: 0,
      paymentMethod: 'ESPECES',
      isCnam: false,
      cnamReference: '',
      notes: '',
      paymentDate: new Date().toISOString().split('T')[0],
    },
  })

  const watchPatientId = watch('patientId')
  const watchAppointmentId = watch('appointmentId')
  const watchPaymentMethod = watch('paymentMethod')

  // 1. Fetch Cabinet settings
  useEffect(() => {
    if (isOpen) {
      cabinetService
        .getCabinet()
        .then((cab) => {
          setCabinet(cab)
        })
        .catch(() => {})
    }
  }, [isOpen])

  // 2. Initial Prefills & Loadings
  useEffect(() => {
    if (isOpen) {
      if (isEdit && paymentId) {
        setIsLoadingDetails(true)
        setFormError(null)
        paymentService
          .getPayment(paymentId)
          .then((pay) => {
            if (pay.patient) {
              setSelectedPatient(pay.patient as unknown as Patient)
              setValue('patientId', pay.patient.id)
            }
            setValue('appointmentId', pay.appointmentId || '')
            setValue('amount', Number(pay.amount))
            setValue('paymentMethod', pay.paymentMethod)
            setValue('isCnam', pay.isCnam)
            setValue('cnamReference', pay.cnamReference || '')
            setValue('notes', pay.notes || '')
            setValue('paymentDate', pay.paymentDate.split('T')[0])
          })
          .catch(() => {
            setFormError('Impossible de charger les détails du règlement.')
          })
          .finally(() => {
            setIsLoadingDetails(false)
          })
      } else if (prefilledPatientId) {
        setFormError(null)
        setIsLoadingDetails(true)
        patientService
          .getPatient(prefilledPatientId)
          .then((res) => {
            setSelectedPatient(res.data)
            setValue('patientId', res.data.id)
            if (prefilledAppointmentId) {
              setValue('appointmentId', prefilledAppointmentId)
            }
          })
          .catch(() => {})
          .finally(() => {
            setIsLoadingDetails(false)
          })
        reset({
          patientId: prefilledPatientId,
          appointmentId: prefilledAppointmentId || '',
          amount: 0,
          paymentMethod: 'ESPECES',
          isCnam: false,
          cnamReference: '',
          notes: '',
          paymentDate: new Date().toISOString().split('T')[0],
        })
      } else {
        reset({
          patientId: '',
          appointmentId: '',
          amount: 0,
          paymentMethod: 'ESPECES',
          isCnam: false,
          cnamReference: '',
          notes: '',
          paymentDate: new Date().toISOString().split('T')[0],
        })
        setSelectedPatient(null)
        setPatientSearch('')
        setPatientsList([])
        setFormError(null)
      }
    }
  }, [isOpen, isEdit, paymentId, prefilledPatientId, prefilledAppointmentId, setValue, reset])

  // 2b. Auto-select prefilled appointment once list loads
  useEffect(() => {
    if (prefilledAppointmentId && appointmentsList.length > 0) {
      setValue('appointmentId', prefilledAppointmentId)
    }
  }, [prefilledAppointmentId, appointmentsList, setValue])

  // 3. Load patient appointments list when patient changes
  useEffect(() => {
    if (watchPatientId) {
      setIsLoadingAppointments(true)
      appointmentService
        .getAppointments({ patientId: watchPatientId })
        .then((res) => {
          // Filter out CANCELLED appointments
          setAppointmentsList(res.filter((a) => a.status !== 'CANCELLED'))
        })
        .catch(() => {})
        .finally(() => {
          setIsLoadingAppointments(false)
        })
    } else {
      setAppointmentsList([])
    }
  }, [watchPatientId])

  // 4. Autofill payment amount on appointment selection
  useEffect(() => {
    if (watchAppointmentId && cabinet?.sessionTypes) {
      const appt = appointmentsList.find((a) => a.id === watchAppointmentId)
      if (appt) {
        const sessionType = cabinet.sessionTypes.find((s: SessionTypeConfig) => s.name === appt.sessionType)
        if (sessionType) {
          setValue('amount', sessionType.price)
        }
      }
    }
  }, [watchAppointmentId, appointmentsList, cabinet, setValue])

  // 5. Autocheck isCnam when method is CNAM
  useEffect(() => {
    if (watchPaymentMethod === 'CNAM') {
      setValue('isCnam', true)
    } else {
      setValue('isCnam', false)
    }
  }, [watchPaymentMethod, setValue])

  // 6. Patient search logic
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
    setValue('appointmentId', '')
  }

  const onSubmit = async (values: PaymentFormValues) => {
    setFormError(null)
    setIsSubmitting(true)
    try {
      const payload = {
        patientId: values.patientId,
        appointmentId: values.appointmentId || undefined,
        amount: values.amount,
        paymentMethod: values.paymentMethod,
        isCnam: values.isCnam,
        cnamReference: values.cnamReference || undefined,
        notes: values.notes || undefined,
        paymentDate: new Date(values.paymentDate).toISOString(),
      }

      if (isEdit && paymentId) {
        await paymentService.updatePayment(paymentId, payload)
      } else {
        await paymentService.createPayment(payload)
      }

      onSuccess()
      onClose()
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setFormError(
        err.response?.data?.error?.message ||
          "Une erreur est survenue lors de l'enregistrement du règlement.",
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  const formatApptTime = (startStr: string) => {
    try {
      const d = new Date(startStr)
      return d.toLocaleDateString('fr-FR', {
        day: '2-digit',
        month: 'short',
        hour: '2-digit',
        minute: '2-digit',
      })
    } catch {
      return ''
    }
  }

  return (
    <Dialog
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? 'Modifier le règlement' : 'Enregistrer un paiement'}
      className="max-w-md max-h-[92vh] overflow-y-auto"
    >
      {isLoadingDetails ? (
        <div className="py-12 flex flex-col items-center justify-center gap-2">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Chargement des détails...</p>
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
            {/* Patient Autocomplete */}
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
                  {!isEdit && !prefilledPatientId && (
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
                      placeholder="Rechercher un patient par nom..."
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
                    <p className="text-xs font-semibold text-destructive">
                      {errors.patientId.message}
                    </p>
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
                          <span className="font-semibold">
                            {p.firstName} {p.lastName}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            {p.phone || 'Pas de tél'}
                          </span>
                        </button>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Link Appointment */}
            {watchPatientId && (
              <div className="space-y-1.5">
                <Label htmlFor="appointmentId">Séance associée (optionnel)</Label>
                <div className="relative">
                  <Select id="appointmentId" {...register('appointmentId')} disabled={isLoadingAppointments}>
                    <option value="">-- Aucun rendez-vous (paiement libre) --</option>
                    {appointmentsList.map((appt) => (
                      <option key={appt.id} value={appt.id}>
                        {appt.sessionType} - {formatApptTime(appt.startTime)} ({appt.status})
                      </option>
                    ))}
                  </Select>
                  {isLoadingAppointments && (
                    <Loader2 className="absolute right-8 top-3 h-4 w-4 animate-spin text-muted-foreground" />
                  )}
                </div>
              </div>
            )}

            {/* Amount & Method */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="amount">Montant (DT) <span className="text-destructive">*</span></Label>
                <Input
                  id="amount"
                  type="number"
                  step="0.001"
                  min="0"
                  error={!!errors.amount}
                  {...register('amount', { valueAsNumber: true })}
                />
                {errors.amount && (
                  <p className="text-xs font-semibold text-destructive">{errors.amount.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="paymentMethod">Mode de paiement <span className="text-destructive">*</span></Label>
                <Select id="paymentMethod" {...register('paymentMethod')}>
                  <option value="ESPECES">Espèces</option>
                  <option value="CHEQUE">Chèque</option>
                  <option value="CNAM">Prise en charge CNAM</option>
                </Select>
                {errors.paymentMethod && (
                  <p className="text-xs font-semibold text-destructive">
                    {errors.paymentMethod.message}
                  </p>
                )}
              </div>
            </div>

            {/* CNAM Specific Inputs */}
            {watchPaymentMethod === 'CNAM' && (
              <div className="border border-emerald-500/20 bg-emerald-500/5 dark:bg-emerald-950/20 rounded-xl p-4 space-y-3 animate-in fade-in slide-in-from-top-2 duration-200">
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="isCnam"
                    className="rounded border-input text-primary focus:ring-ring h-4 w-4 cursor-pointer"
                    {...register('isCnam')}
                  />
                  <label htmlFor="isCnam" className="text-xs font-bold cursor-pointer text-emerald-800 dark:text-emerald-400">
                    Prise en charge CNAM validée
                  </label>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="cnamReference" className="text-xs">Référence de prise en charge CNAM</Label>
                  <Input
                    id="cnamReference"
                    placeholder="Ex: PC-2026-98765"
                    className="h-9 text-xs"
                    {...register('cnamReference')}
                  />
                </div>
              </div>
            )}

            {/* Payment Date */}
            <div className="space-y-1.5">
              <Label htmlFor="paymentDate">Date de paiement <span className="text-destructive">*</span></Label>
              <Input id="paymentDate" type="date" {...register('paymentDate')} />
              {errors.paymentDate && (
                <p className="text-xs font-semibold text-destructive">
                  {errors.paymentDate.message}
                </p>
              )}
            </div>

            {/* Notes */}
            <div className="space-y-1.5">
              <Label htmlFor="notes">Notes / Remarques</Label>
              <textarea
                id="notes"
                placeholder="Numéro de chèque, détails de banque, banque émettrice..."
                className="flex min-h-[70px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring text-foreground"
                {...register('notes')}
              />
            </div>

            {/* Actions Footer */}
            <div className="flex justify-end gap-2 pt-4 border-t border-border/50">
              <Button type="button" variant="outline" onClick={onClose}>
                Annuler
              </Button>
              <Button type="submit" isLoading={isSubmitting}>
                {isEdit ? 'Mettre à jour' : 'Enregistrer'}
              </Button>
            </div>
          </form>
        </div>
      )}
    </Dialog>
  )
}
