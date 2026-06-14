import React, { useState, useEffect } from 'react'
import { useParams, Link, useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../providers/auth-provider'
import { patientService } from '../../services/patient.service'
import { evolutionService } from '../../services/evolution.service'
import { appointmentService } from '../../services/appointment.service'
import { paymentService } from '../../services/payment.service'
import { cabinetService } from '../../services/cabinet.service'
import { PaymentModal } from '../../components/billing/payment-modal'
import { formatDate, formatDateTime, formatCurrency, formatTime } from '../../lib/formatters'
import type { Patient } from '../../types/patient'
import type { Evolution } from '../../types/evolution'
import type { Appointment } from '../../types/appointment'
import type { Payment } from '../../types/payment'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Card, CardContent } from '../../components/ui/card'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { Dialog } from '../../components/ui/dialog'
import {
  ChevronLeft,
  Plus,
  Calendar,
  Phone,
  Mail,
  MapPin,
  Briefcase,
  Shield,
  FileText,
  Trash2,
  Edit2,
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Clock,
  HeartPulse,
  CreditCard,
  Wallet,
} from 'lucide-react'

// Validation schema for updating patient (aligned with create patient form)
const patientFormSchema = z.object({
  firstName: z.string().min(2, 'Le prénom doit faire au moins 2 caractères'),
  lastName: z.string().min(2, 'Le nom doit faire au moins 2 caractères'),
  birthDate: z.string().optional().or(z.literal('')),
  phone: z.string().optional().or(z.literal('')),
  email: z
    .string()
    .optional()
    .or(z.literal(''))
    .refine((val) => !val || z.string().email().safeParse(val).success, {
      message: 'Adresse email invalide',
    }),
  address: z.string().optional().or(z.literal('')),
  profession: z.string().optional().or(z.literal('')),
  isCnamChecked: z.boolean().default(false),
  cnamNumber: z.string().optional().or(z.literal('')),
  cnamFiliere: z.string().optional().or(z.literal('')),
  cnamCeiling: z
    .number({ invalid_type_error: 'Le plafond doit être un nombre' })
    .min(0, 'Le plafond ne peut pas être négatif')
    .optional()
    .or(z.literal(NaN)),
  anamnesis: z.string().optional().or(z.literal('')),
  painScale: z
    .number({ invalid_type_error: 'La douleur doit être un nombre' })
    .int()
    .min(0)
    .max(10)
    .optional()
    .or(z.literal(NaN)),
  mobility: z.string().optional().or(z.literal('')),
})

type PatientFormValues = z.infer<typeof patientFormSchema>

// Validation schema for evolution note
const evolutionFormSchema = z.object({
  appointmentId: z.string().optional().or(z.literal('')),
  painLevel: z
    .number({ invalid_type_error: 'Le niveau de douleur doit être un nombre' })
    .int()
    .min(0, 'Le niveau de douleur doit être entre 0 et 10')
    .max(10, 'Le niveau de douleur doit être entre 0 et 10')
    .optional()
    .or(z.literal(NaN)),
  objectives: z.string().optional().or(z.literal('')),
  exercises: z.string().optional().or(z.literal('')),
  notes: z.string().optional().or(z.literal('')),
})

type EvolutionFormValues = z.infer<typeof evolutionFormSchema>

interface SessionTypeConfig {
  name: string
  price: number
}

interface CabinetSettings {
  sessionTypes: SessionTypeConfig[]
}

export const PatientDetailPage = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { user: currentUser } = useAuth()
  const isPractitioner = currentUser?.role === 'PRATICIEN'

  // Component States
  const [patient, setPatient] = useState<Patient | null>(null)
  const [evolutions, setEvolutions] = useState<Evolution[]>([])
  const [patientAppointments, setPatientAppointments] = useState<Appointment[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  // Edit Patient Modal States
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [isEditLoading, setIsEditLoading] = useState(false)
  const [editError, setEditError] = useState<string | null>(null)

  // Delete Patient Modal States
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false)
  const [isDeleteLoading, setIsDeleteLoading] = useState(false)
  const [deleteConfirmText, setDeleteConfirmText] = useState('')

  // Evolution Note Modal States
  const [isNoteModalOpen, setIsNoteModalOpen] = useState(false)
  const [isNoteSubmitLoading, setIsNoteSubmitLoading] = useState(false)
  const [editingNote, setEditingNote] = useState<Evolution | null>(null)
  const [noteError, setNoteError] = useState<string | null>(null)

  // Delete Evolution Note Modal States
  const [isDeleteNoteModalOpen, setIsDeleteNoteModalOpen] = useState(false)
  const [isDeleteNoteLoading, setIsDeleteNoteLoading] = useState(false)
  const [deletingNote, setDeletingNote] = useState<Evolution | null>(null)

  // Billing States
  const [activeTab, setActiveTab] = useState<'clinical' | 'billing'>(
    currentUser?.role === 'PRATICIEN' ? 'clinical' : 'billing'
  )
  const [payments, setPayments] = useState<Payment[]>([])
  const [cabinetSettings, setCabinetSettings] = useState<CabinetSettings | null>(null)
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false)
  const [isLoadingPayments, setIsLoadingPayments] = useState(false)
  const [selectedPaymentId, setSelectedPaymentId] = useState<string | null>(null)

  const handleOpenEditPayment = (paymentId: string) => {
    setSelectedPaymentId(paymentId)
    setIsPaymentModalOpen(true)
  }

  const handleDeletePaymentRecord = async (paymentId: string) => {
    if (!window.confirm('Êtes-vous sûr de vouloir supprimer ce règlement ?')) return
    try {
      await paymentService.deletePayment(paymentId)
      fetchPatientData()
      setSuccessMessage('Règlement supprimé avec succès.')
      setTimeout(() => setSuccessMessage(null), 5000)
    } catch {
      alert('Erreur lors de la suppression du règlement.')
    }
  }

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<PatientFormValues>({
    resolver: zodResolver(patientFormSchema),
  })

  const {
    register: registerNote,
    handleSubmit: handleSubmitNote,
    watch: watchNote,
    reset: resetNote,
    formState: { errors: noteErrors },
  } = useForm<EvolutionFormValues>({
    resolver: zodResolver(evolutionFormSchema),
  })

  const isCnamChecked = watch('isCnamChecked')
  const watchedPainLevel = watchNote('painLevel')

  // Map session types to their prices
  const sessionTypePriceMap = new Map<string, number>()
  if (cabinetSettings?.sessionTypes) {
    cabinetSettings.sessionTypes.forEach((s: SessionTypeConfig) => {
      sessionTypePriceMap.set(s.name, Number(s.price))
    })
  }

  // Calculate Total Due based on PRESENT or CONFIRMED status appointments
  const billingAppointments = patientAppointments.filter(
    (a) => a.status === 'PRESENT' || a.status === 'CONFIRMED'
  )
  const totalBilled = billingAppointments.reduce((sum, appt) => {
    const price = sessionTypePriceMap.get(appt.sessionType) || 0
    return sum + price
  }, 0)

  // Calculate Total Paid
  const totalPaid = payments.reduce((sum, p) => sum + Number(p.amount), 0)

  // Calculate Reliquat
  const reliquat = totalBilled - totalPaid

  const fetchPatientData = async () => {
    if (!id) return
    setIsLoading(true)
    setError(null)
    try {
      const patientData = await patientService.getPatient(id)
      setPatient(patientData)

      if (isPractitioner) {
        const notes = await evolutionService.getEvolutions(id)
        // Sort chronologically (newest first)
        const sortedNotes = notes.sort(
          (a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime(),
        )
        setEvolutions(sortedNotes)
      }

      // Fetch appointments for billing / reliquat calculation
      const appts = await appointmentService.getAppointments({ patientId: id })
      setPatientAppointments(appts)

      // Fetch payments
      setIsLoadingPayments(true)
      try {
        const payList = await paymentService.getPayments({ patientId: id })
        const sortedPayments = payList.sort(
          (a, b) => new Date(b.paymentDate).getTime() - new Date(a.paymentDate).getTime()
        )
        setPayments(sortedPayments)
      } catch (err) {
        console.error("Failed to load payments", err)
      } finally {
        setIsLoadingPayments(false)
      }

      // Fetch cabinet settings for prices
      try {
        const cab = await cabinetService.getCabinet()
        setCabinetSettings(cab)
      } catch (err) {
        console.error("Failed to load cabinet settings", err)
      }

    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      setError(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors du chargement du dossier patient.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchPatientData()
  }, [id, isPractitioner])

  useEffect(() => {
    if (!isLoading && patient) {
      const openEvo = searchParams.get('openEvolution')
      const apptId = searchParams.get('appointmentId')
      if (openEvo === 'true' && apptId) {
        setEditingNote(null)
        resetNote({
          appointmentId: apptId,
          painLevel: 5,
          objectives: '',
          exercises: '',
          notes: '',
        })
        setNoteError(null)
        setIsNoteModalOpen(true)
      }
    }
  }, [isLoading, patient, searchParams, resetNote])

  const handleOpenEditModal = () => {
    if (!patient) return
    reset({
      firstName: patient.firstName,
      lastName: patient.lastName,
      birthDate: patient.birthDate ? patient.birthDate.substring(0, 10) : '',
      phone: patient.phone || '',
      email: patient.email || '',
      address: patient.address || '',
      profession: patient.profession || '',
      isCnamChecked: !!patient.cnamNumber,
      cnamNumber: patient.cnamNumber || '',
      cnamFiliere: patient.cnamFiliere || '',
      cnamCeiling: patient.cnamCeiling || NaN,
      anamnesis: patient.anamnesis || '',
      painScale: patient.initialEvaluation?.painScale || NaN,
      mobility: patient.initialEvaluation?.mobility || '',
    })
    setEditError(null)
    setIsEditModalOpen(true)
  }

  const onSubmit = async (values: PatientFormValues) => {
    if (!id || !patient) return
    setEditError(null)
    setIsEditLoading(true)
    try {
      const payload: Partial<Patient> = {
        firstName: values.firstName,
        lastName: values.lastName,
        birthDate: values.birthDate || null,
        phone: values.phone || null,
        email: values.email || null,
        address: values.address || null,
        profession: values.profession || null,
      }

      if (values.isCnamChecked) {
        payload.cnamNumber = values.cnamNumber || null
        payload.cnamFiliere = values.cnamFiliere || null
        payload.cnamCeiling = isNaN(Number(values.cnamCeiling)) ? null : Number(values.cnamCeiling)
      } else {
        payload.cnamNumber = null
        payload.cnamFiliere = null
        payload.cnamCeiling = null
      }

      if (isPractitioner) {
        payload.anamnesis = values.anamnesis || null
        payload.initialEvaluation = {
          painScale: isNaN(Number(values.painScale)) ? undefined : Number(values.painScale),
          mobility: values.mobility || undefined,
        }
      }

      await patientService.updatePatient(id, payload)
      setIsEditModalOpen(false)
      setSuccessMessage('Dossier patient mis à jour avec succès.')
      setTimeout(() => setSuccessMessage(null), 5000)
      fetchPatientData()
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      setEditError(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors de la mise à jour.',
      )
    } finally {
      setIsEditLoading(false)
    }
  }

  const handleDeletePatient = async () => {
    if (!id) return
    setIsDeleteLoading(true)
    try {
      await patientService.deletePatient(id)
      setIsDeleteModalOpen(false)
      navigate('/patients')
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      alert(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors de la suppression du dossier.',
      )
    } finally {
      setIsDeleteLoading(false)
    }
  }

  // Evolution CRUD handlers
  const handleOpenAddNoteModal = () => {
    setEditingNote(null)
    resetNote({
      appointmentId: '',
      painLevel: 5,
      objectives: '',
      exercises: '',
      notes: '',
    })
    setNoteError(null)
    setIsNoteModalOpen(true)
  }

  const handleOpenEditNoteModal = (note: Evolution) => {
    setEditingNote(note)
    resetNote({
      painLevel: note.painLevel || 0,
      objectives: note.objectives || '',
      exercises: note.exercises || '',
      notes: note.notes || '',
    })
    setNoteError(null)
    setIsNoteModalOpen(true)
  }

  const handleOpenDeleteNoteModal = (note: Evolution) => {
    setDeletingNote(note)
    setIsDeleteNoteModalOpen(true)
  }

  const onNoteSubmit = async (values: EvolutionFormValues) => {
    if (!id) return
    setNoteError(null)
    setIsNoteSubmitLoading(true)
    try {
      if (!editingNote && !values.appointmentId) {
        setNoteError('Veuillez sélectionner un rendez-vous pour cette séance.')
        setIsNoteSubmitLoading(false)
        return
      }

      const payload = {
        appointmentId: editingNote ? undefined : values.appointmentId || undefined,
        painLevel: isNaN(Number(values.painLevel)) ? undefined : Number(values.painLevel),
        objectives: values.objectives || undefined,
        exercises: values.exercises || undefined,
        notes: values.notes || undefined,
      }

      if (editingNote) {
        await evolutionService.updateEvolution(id, editingNote.id, payload)
        setSuccessMessage('Note d\'évolution modifiée avec succès.')
      } else {
        await evolutionService.createEvolution(id, payload)
        setSuccessMessage('Note d\'évolution ajoutée avec succès.')
      }

      setIsNoteModalOpen(false)
      fetchPatientData()
      setTimeout(() => setSuccessMessage(null), 5000)
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      setNoteError(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors de l\'enregistrement de la note.',
      )
    } finally {
      setIsNoteSubmitLoading(false)
    }
  }

  const handleDeleteNote = async () => {
    if (!id || !deletingNote) return
    setIsDeleteNoteLoading(true)
    try {
      await evolutionService.deleteEvolution(id, deletingNote.id)
      setIsDeleteNoteModalOpen(false)
      setDeletingNote(null)
      setSuccessMessage('Note d\'évolution supprimée avec succès.')
      setTimeout(() => setSuccessMessage(null), 5000)
      fetchPatientData()
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      alert(
        errorObj.response?.data?.error?.message ||
          'Une erreur est survenue lors de la suppression de la note.',
      )
    } finally {
      setIsDeleteNoteLoading(false)
    }
  }



  if (isLoading) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm text-muted-foreground">Chargement du dossier patient...</p>
      </div>
    )
  }

  if (error || !patient) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6 text-center gap-4">
        <div className="h-12 w-12 rounded-xl bg-destructive/10 text-destructive flex items-center justify-center">
          <AlertCircle className="h-6 w-6" />
        </div>
        <h3 className="text-xl font-bold">Impossible de charger le dossier</h3>
        <p className="text-sm text-muted-foreground max-w-md">
          {error || 'Le dossier demandé est introuvable ou vous n\'avez pas les permissions requises.'}
        </p>
        <Link to="/patients">
          <Button variant="outline">Retour à la liste</Button>
        </Link>
      </div>
    )
  }

  return (
    <div className="w-full space-y-6 pb-16">
      <div>
        <Link to="/patients">
          <Button variant="outline" size="sm">
            <ChevronLeft className="h-4 w-4 mr-1.5" />
            Retour aux dossiers
          </Button>
        </Link>
      </div>

      <div className="w-full">
        {/* Banner area */}
        {successMessage && (
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-4 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-2 mb-6 animate-in fade-in slide-in-from-top-2">
            <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{successMessage}</span>
          </div>
        )}

        {/* Patient Profile Header */}
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-border/60 pb-6 mb-8">
          <div className="flex items-center gap-4">
            <div className="h-14 w-14 rounded-xl bg-primary/10 text-primary flex items-center justify-center font-extrabold text-lg uppercase shadow-sm">
              {patient.firstName[0]}
              {patient.lastName[0]}
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
                {patient.firstName} {patient.lastName}
              </h1>
              <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs text-muted-foreground">
                <span>Dossier créé le {formatDate(patient.createdAt)}</span>
                <span>•</span>
                {patient.cnamNumber ? (
                  <Badge variant="success" className="bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20">
                    CNAM : {patient.cnamFiliere || 'Général'}
                  </Badge>
                ) : (
                  <Badge variant="secondary" className="bg-slate-100 dark:bg-slate-800 text-slate-500 border-transparent">Assuré Standard</Badge>
                )}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 w-full sm:w-auto">
            <Button onClick={handleOpenEditModal} size="sm" className="flex-1 sm:flex-initial">
              <Edit2 className="h-4 w-4 mr-2" />
              Modifier les informations
            </Button>
            {isPractitioner && (
              <Button
                variant="destructive"
                size="sm"
                onClick={() => setIsDeleteModalOpen(true)}
                className="flex-1 sm:flex-initial"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Supprimer le patient
              </Button>
            )}
          </div>
        </div>

        {/* Details Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Administrative Card (Left Column) */}
          <div className="col-span-1 lg:col-span-5 space-y-6">
            <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
              <CardContent className="p-6">
                <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                  <Shield className="h-4.5 w-4.5 text-primary shrink-0" />
                  <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                    Données Administratives
                  </h3>
                </div>

                <dl className="grid grid-cols-1 gap-y-4 text-sm leading-relaxed">
                  <div>
                    <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Nom & Prénom</dt>
                    <dd className="font-bold text-foreground mt-0.5">
                      {patient.firstName} {patient.lastName}
                    </dd>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                        <Calendar className="h-3.5 w-3.5" />
                        Naissance
                      </dt>
                      <dd className="font-medium mt-0.5">{formatDate(patient.birthDate)}</dd>
                    </div>
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                        <Briefcase className="h-3.5 w-3.5" />
                        Profession
                      </dt>
                      <dd className="font-medium mt-0.5 truncate">{patient.profession || 'N/A'}</dd>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                        <Phone className="h-3.5 w-3.5" />
                        Téléphone
                      </dt>
                      <dd className="font-medium mt-0.5">{patient.phone || 'N/A'}</dd>
                    </div>
                    <div>
                      <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                        <Mail className="h-3.5 w-3.5" />
                        E-mail
                      </dt>
                      <dd className="font-medium mt-0.5 truncate">{patient.email || 'N/A'}</dd>
                    </div>
                  </div>

                  <div>
                    <dt className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5" />
                      Adresse physique
                    </dt>
                    <dd className="font-medium mt-0.5">{patient.address || 'N/A'}</dd>
                  </div>
                </dl>
              </CardContent>
            </Card>

            {/* CNAM Coverage details */}
            {patient.cnamNumber && (
              <Card className="bg-emerald-500/5 dark:bg-emerald-950/10 border border-emerald-500/10 shadow-sm">
                <CardContent className="p-6">
                  <div className="flex items-center gap-2 border-b border-emerald-500/20 pb-2 mb-4">
                    <Shield className="h-4.5 w-4.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                    <h3 className="text-sm font-bold tracking-tight text-emerald-700 dark:text-emerald-400">
                      Détails de l'Assurance CNAM
                    </h3>
                  </div>

                  <dl className="grid grid-cols-1 gap-y-4 text-sm leading-relaxed">
                    <div>
                      <dt className="text-xs font-semibold text-emerald-600 dark:text-emerald-500/80 uppercase tracking-wider">Identifiant CNAM</dt>
                      <dd className="font-mono text-emerald-950 dark:text-emerald-300 mt-0.5">
                        {patient.cnamNumber}
                      </dd>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <dt className="text-xs font-semibold text-emerald-600 dark:text-emerald-500/80 uppercase tracking-wider">Filière de Soins</dt>
                        <dd className="font-semibold text-emerald-900 dark:text-emerald-400 mt-0.5">
                          {patient.cnamFiliere || 'Générale'}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-xs font-semibold text-emerald-600 dark:text-emerald-500/80 uppercase tracking-wider">Plafond annuel</dt>
                        <dd className="font-semibold text-emerald-900 dark:text-emerald-400 mt-0.5">
                          {patient.cnamCeiling !== null && patient.cnamCeiling !== undefined
                           ? formatCurrency(patient.cnamCeiling, 'DT')
                            : 'Non spécifié'}
                        </dd>
                      </div>
                    </div>
                  </dl>
                </CardContent>
              </Card>
            )}
          </div>

          {/* Clinical Records & Evolution notes (Right Column) (PRATICIEN only) */}
          <div className="col-span-1 lg:col-span-7 space-y-6">
            {isPractitioner && (
              <div className="flex border-b border-border/60 pb-px mb-6 gap-6 select-none">
                <button
                  onClick={() => setActiveTab('clinical')}
                  className={`pb-3 text-sm font-semibold border-b-2 transition-all ${
                    activeTab === 'clinical'
                      ? 'border-primary text-primary'
                      : 'border-transparent text-muted-foreground hover:text-foreground'
                  }`}
                >
                  Dossier Clinique
                </button>
                <button
                  onClick={() => setActiveTab('billing')}
                  className={`pb-3 text-sm font-semibold border-b-2 transition-all ${
                    activeTab === 'billing'
                      ? 'border-primary text-primary'
                      : 'border-transparent text-muted-foreground hover:text-foreground'
                  }`}
                >
                  Facturation & Règlements
                </button>
              </div>
            )}

            {activeTab === 'clinical' && isPractitioner && (
              <>
                {/* Clinical Evaluation Card */}
                <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
                  <CardContent className="p-6">
                    <div className="flex items-center gap-2 border-b border-border/50 pb-2 mb-4">
                      <FileText className="h-4.5 w-4.5 text-primary shrink-0" />
                      <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                        Bilan Initial & Données Médicales
                      </h3>
                    </div>

                    <div className="space-y-4 text-sm leading-relaxed">
                      <div>
                        <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Anamnèse / Antécédents</h4>
                        <p className="mt-1 bg-muted/30 p-3 rounded-lg border border-border/30 text-foreground whitespace-pre-wrap min-h-[60px]">
                          {patient.anamnesis || 'Aucune anamnèse enregistrée.'}
                        </p>
                      </div>

                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1">
                            <HeartPulse className="h-3.5 w-3.5 text-red-500" />
                            Douleur initiale
                          </h4>
                          <div className="flex items-center gap-2 mt-1.5">
                            {patient.initialEvaluation?.painScale !== undefined &&
                            patient.initialEvaluation?.painScale !== null ? (
                              <>
                                <div className="flex-1 bg-muted h-2 rounded-full overflow-hidden">
                                  <div
                                    className={`h-full rounded-full ${
                                      patient.initialEvaluation.painScale >= 7
                                        ? 'bg-rose-500'
                                        : patient.initialEvaluation.painScale >= 4
                                          ? 'bg-amber-500'
                                          : 'bg-emerald-500'
                                    }`}
                                    style={{ width: `${patient.initialEvaluation.painScale * 10}%` }}
                                  ></div>
                                </div>
                                <span className="font-extrabold text-sm shrink-0">
                                  {patient.initialEvaluation.painScale} / 10
                                </span>
                              </>
                            ) : (
                              <span className="text-xs text-muted-foreground">Non évaluée</span>
                            )}
                          </div>
                        </div>

                        <div>
                          <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Diagnostic Mobilité</h4>
                          <p className="mt-1 bg-muted/30 px-3 py-2 rounded-lg border border-border/30 font-medium truncate">
                            {patient.initialEvaluation?.mobility || 'Aucun diagnostic de mobilité.'}
                          </p>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Evolution Notes Timeline */}
                <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
                  <CardContent className="p-6">
                    <div className="flex items-center justify-between border-b border-border/50 pb-2 mb-6">
                      <div className="flex items-center gap-2">
                        <Clock className="h-4.5 w-4.5 text-primary shrink-0" />
                        <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                          Historique des Séances & Évolutions
                        </h3>
                      </div>
                      <Button onClick={handleOpenAddNoteModal} size="sm">
                        <Plus className="h-4 w-4 mr-1.5" />
                        Nouvelle séance
                      </Button>
                    </div>

                    {evolutions.length === 0 ? (
                      <div className="border border-dashed border-border rounded-lg p-10 flex flex-col items-center justify-center text-center gap-2 bg-muted/10">
                        <FileText className="h-6 w-6 text-muted-foreground" />
                        <h4 className="font-semibold text-sm">Aucune note d'évolution</h4>
                        <p className="text-xs text-muted-foreground max-w-xs leading-relaxed">
                          Les notes cliniques enregistrées lors des séances s'afficheront ici chronologiquement.
                        </p>
                      </div>
                    ) : (
                      <div className="relative pl-6 border-l border-border/80 space-y-6">
                        {evolutions.map((ev) => (
                          <div key={ev.id} className="relative group/item">
                            {/* Dot on timeline */}
                            <div className="absolute -left-[31px] top-1.5 h-4 w-4 rounded-full border-2 border-background bg-primary group-hover:bg-primary-hover transition-colors flex items-center justify-center shadow-sm">
                              <div className="h-1.5 w-1.5 rounded-full bg-white"></div>
                            </div>

                            {/* Timeline item */}
                            <div className="p-4 rounded-xl border border-border bg-card/50 shadow-sm space-y-3 relative">
                              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-border/30 pb-1.5">
                                <span className="text-xs font-semibold text-muted-foreground flex items-center gap-1.5">
                                  <Calendar className="h-3.5 w-3.5" />
                                  Le {formatDateTime(ev.createdAt)}
                                </span>
                                <div className="flex items-center gap-2">
                                  {ev.painLevel !== null && ev.painLevel !== undefined && (
                                    <Badge
                                      variant="outline"
                                      className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                                        ev.painLevel >= 7
                                          ? 'bg-rose-500/10 text-rose-600 border-rose-500/20'
                                          : ev.painLevel >= 4
                                            ? 'bg-amber-500/10 text-amber-600 border-amber-500/20'
                                            : 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20'
                                      }`}
                                    >
                                      Douleur : {ev.painLevel}/10
                                    </Badge>
                                  )}

                                  {/* Actions */}
                                  <div className="flex items-center gap-1 opacity-0 group-hover/item:opacity-100 transition-opacity ml-2">
                                    <button
                                      onClick={(e) => {
                                        e.stopPropagation()
                                        handleOpenEditNoteModal(ev)
                                      }}
                                      className="p-1 text-muted-foreground hover:text-foreground hover:bg-muted rounded transition-colors"
                                      title="Modifier la note"
                                    >
                                      <Edit2 className="h-3.5 w-3.5" />
                                    </button>
                                    <button
                                      onClick={(e) => {
                                        e.stopPropagation()
                                        handleOpenDeleteNoteModal(ev)
                                      }}
                                      className="p-1 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded transition-colors"
                                      title="Supprimer la note"
                                    >
                                      <Trash2 className="h-3.5 w-3.5" />
                                    </button>
                                  </div>
                                </div>
                              </div>

                              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs leading-relaxed">
                                {ev.objectives && (
                                  <div>
                                    <strong className="text-foreground/80 block mb-0.5">Objectifs de Séance</strong>
                                    <p className="bg-muted/40 p-2.5 rounded border border-border/20 text-foreground/90 whitespace-pre-line">
                                      {ev.objectives}
                                    </p>
                                  </div>
                                )}
                                {ev.exercises && (
                                  <div>
                                    <strong className="text-foreground/80 block mb-0.5">Exercices effectués</strong>
                                    <p className="bg-muted/40 p-2.5 rounded border border-border/20 text-foreground/90 whitespace-pre-line">
                                      {ev.exercises}
                                    </p>
                                  </div>
                                )}
                              </div>

                              {ev.notes && (
                                <div className="text-xs pt-1.5 border-t border-border/20">
                                  <strong className="text-foreground/80 block mb-0.5">Observations / Progression</strong>
                                  <p className="text-muted-foreground leading-relaxed whitespace-pre-line">
                                    {ev.notes}
                                  </p>
                                </div>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </>
            )}

            {activeTab === 'billing' && (
              <>
                {/* Billing Summary Stats Card */}
                <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
                  <CardContent className="p-6">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border/50 pb-4 mb-6">
                      <div className="flex items-center gap-2">
                        <CreditCard className="h-4.5 w-4.5 text-primary shrink-0" />
                        <h3 className="text-sm font-bold tracking-tight text-foreground/80">
                          Situation Financière
                        </h3>
                      </div>
                      <Button onClick={() => setIsPaymentModalOpen(true)} size="sm">
                        <Plus className="h-4 w-4 mr-1.5" />
                        Enregistrer un paiement
                      </Button>
                    </div>

                    {/* Summary Cards Row */}
                    <div className="grid grid-cols-3 gap-4 mb-6">
                      <div className="bg-muted/30 border border-border/40 rounded-xl p-3 text-center">
                        <span className="text-[10px] font-bold text-muted-foreground uppercase">Total Dû</span>
                        <p className="text-sm sm:text-base font-extrabold text-foreground mt-1">
                          {formatCurrency(totalBilled, 'DT')}
                        </p>
                      </div>
                      <div className="bg-muted/30 border border-border/40 rounded-xl p-3 text-center">
                        <span className="text-[10px] font-bold text-muted-foreground uppercase">Total Réglé</span>
                        <p className="text-sm sm:text-base font-extrabold text-emerald-600 dark:text-emerald-400 mt-1">
                          {formatCurrency(totalPaid, 'DT')}
                        </p>
                      </div>
                      <div className={`border rounded-xl p-3 text-center transition-colors ${
                        reliquat > 0
                          ? 'bg-rose-500/5 border-rose-500/25 text-rose-600 dark:text-rose-400'
                          : 'bg-emerald-500/5 border-emerald-500/25 text-emerald-600 dark:text-emerald-400'
                      }`}>
                        <span className="text-[10px] font-bold uppercase">Solde Restant</span>
                        <p className="text-sm sm:text-base font-extrabold mt-1">
                          {formatCurrency(reliquat, 'DT')}
                        </p>
                      </div>
                    </div>

                    {/* Chronological list of payments */}
                    <div className="space-y-4">
                      <h4 className="text-xs font-bold text-muted-foreground uppercase tracking-wider">
                        Historique des Règlements
                      </h4>

                      {isLoadingPayments ? (
                        <div className="py-8 flex flex-col items-center justify-center gap-2">
                          <Loader2 className="h-5 w-5 animate-spin text-primary" />
                          <p className="text-xs text-muted-foreground">Chargement des paiements...</p>
                        </div>
                      ) : payments.length === 0 ? (
                        <div className="border border-dashed border-border rounded-xl p-8 flex flex-col items-center justify-center text-center gap-1 bg-muted/5">
                          <Wallet className="h-5 w-5 text-muted-foreground" />
                          <p className="text-xs font-semibold text-foreground/80 mt-1">Aucun paiement enregistré</p>
                          <p className="text-[10px] text-muted-foreground max-w-[240px]">
                            Enregistrez le premier paiement de ce patient pour mettre à jour sa situation financière.
                          </p>
                        </div>
                      ) : (
                        <div className="space-y-3">
                          {payments.map((p) => (
                            <div
                              key={p.id}
                              className="flex items-center justify-between p-3.5 rounded-xl border border-border bg-card/40 hover:bg-muted/15 transition-all text-xs"
                            >
                              <div className="space-y-1">
                                <div className="flex items-center gap-2">
                                  <span className="font-bold text-foreground">
                                    {formatDate(p.paymentDate)}
                                  </span>
                                  <Badge
                                    variant="outline"
                                    className={`text-[9px] px-1.5 py-0.5 rounded ${
                                      p.paymentMethod === 'ESPECES'
                                        ? 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/45 dark:border-blue-900/60 dark:text-blue-300'
                                        : p.paymentMethod === 'CHEQUE'
                                          ? 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/45 dark:border-amber-900/60 dark:text-amber-300'
                                          : 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/45 dark:border-emerald-900/60 dark:text-emerald-300'
                                    }`}
                                  >
                                    {p.paymentMethod === 'ESPECES'
                                      ? 'Espèces'
                                      : p.paymentMethod === 'CHEQUE'
                                        ? 'Chèque'
                                        : 'CNAM'}
                                  </Badge>
                                  {p.isCnam && p.cnamReference && (
                                    <span className="text-[10px] text-muted-foreground">
                                      (Ref: {p.cnamReference})
                                    </span>
                                  )}
                                </div>
                                <div className="text-[11px] text-muted-foreground">
                                  {p.appointment ? (
                                    <span>
                                      Séance : {p.appointment.sessionType} (
                                      {formatDate(p.appointment.startTime)})
                                    </span>
                                  ) : (
                                    <span>Paiement libre</span>
                                  )}
                                  {p.notes && <span className="block mt-0.5 text-muted-foreground italic">Note : {p.notes}</span>}
                                </div>
                              </div>
                              <div className="flex items-center gap-3">
                                <span className="font-extrabold text-foreground text-sm">
                                  {formatCurrency(p.amount, 'DT')}
                                </span>
                                <div className="flex items-center gap-1">
                                  <button
                                    onClick={() => handleOpenEditPayment(p.id)}
                                    className="p-1 text-muted-foreground hover:text-foreground hover:bg-muted rounded transition-colors"
                                    title="Modifier"
                                    aria-label="Modifier le règlement"
                                  >
                                    <Edit2 className="h-3.5 w-3.5" />
                                  </button>
                                  <button
                                    onClick={() => handleDeletePaymentRecord(p.id)}
                                    className="p-1 text-muted-foreground hover:text-destructive hover:bg-destructive/10 rounded transition-colors"
                                    title="Supprimer"
                                    aria-label="Supprimer le règlement"
                                  >
                                    <Trash2 className="h-3.5 w-3.5" />
                                  </button>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Edit Patient Dialog Modal */}
      <Dialog
        isOpen={isEditModalOpen}
        onClose={() => {
          setIsEditModalOpen(false)
          reset()
        }}
        title="Modifier le dossier patient"
        className="max-w-2xl max-h-[90vh] overflow-y-auto"
      >
        {editError && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2 mb-4">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{editError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 pt-2">
          {/* General section */}
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-border/50 pb-1">
              <Shield className="h-4.5 w-4.5 text-primary shrink-0" />
              <h3 className="text-sm font-bold tracking-tight text-foreground/80">Informations Générales</h3>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="firstName">Prénom <span className="text-destructive">*</span></Label>
                <Input
                  id="firstName"
                  error={!!errors.firstName}
                  placeholder="Mohamed"
                  {...register('firstName')}
                />
                {errors.firstName && (
                  <p className="text-xs font-semibold text-destructive">{errors.firstName.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="lastName">Nom <span className="text-destructive">*</span></Label>
                <Input
                  id="lastName"
                  error={!!errors.lastName}
                  placeholder="Trabelsi"
                  {...register('lastName')}
                />
                {errors.lastName && (
                  <p className="text-xs font-semibold text-destructive">{errors.lastName.message}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="birthDate">Date de naissance</Label>
                <Input
                  id="birthDate"
                  type="date"
                  error={!!errors.birthDate}
                  {...register('birthDate')}
                />
                {errors.birthDate && (
                  <p className="text-xs font-semibold text-destructive">{errors.birthDate.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="phone">Numéro de téléphone</Label>
                <Input
                  id="phone"
                  placeholder="+216 98 123 456"
                  {...register('phone')}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <Label htmlFor="email">Adresse e-mail</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="mohamed.trabelsi@email.tn"
                  error={!!errors.email}
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-xs font-semibold text-destructive">{errors.email.message}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profession">Profession</Label>
                <Input
                  id="profession"
                  placeholder="Enseignant"
                  {...register('profession')}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="address">Adresse physique</Label>
              <Input
                id="address"
                placeholder="Adresse complète"
                {...register('address')}
              />
            </div>
          </div>

          {/* CNAM Section */}
          <div className="space-y-4 pt-2">
            <div className="flex items-center justify-between border-b border-border/50 pb-1">
              <div className="flex items-center gap-2">
                <Shield className="h-4.5 w-4.5 text-primary shrink-0" />
                <h3 className="text-sm font-bold tracking-tight text-foreground/80">Couverture CNAM</h3>
              </div>
              <div className="flex items-center gap-2 select-none">
                <input
                  type="checkbox"
                  id="isCnamChecked"
                  className="rounded border-input text-primary focus:ring-ring h-4 w-4 cursor-pointer"
                  {...register('isCnamChecked')}
                />
                <label
                  htmlFor="isCnamChecked"
                  className="text-xs font-semibold cursor-pointer text-foreground/90"
                >
                  Bénéficiaire CNAM
                </label>
              </div>
            </div>

            {isCnamChecked && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-1 animate-in fade-in slide-in-from-top-2 duration-300">
                <div className="space-y-1.5">
                  <Label htmlFor="cnamNumber">Identifiant CNAM</Label>
                  <Input
                    id="cnamNumber"
                    placeholder="12345678-90"
                    {...register('cnamNumber')}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="cnamFiliere">Filière</Label>
                  <Input
                    id="cnamFiliere"
                    placeholder="AP, Coufil"
                    {...register('cnamFiliere')}
                  />
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="cnamCeiling">Plafond annuel (DT)</Label>
                  <div className="relative">
                    <Input
                      id="cnamCeiling"
                      type="number"
                      placeholder="250"
                      error={!!errors.cnamCeiling}
                      {...register('cnamCeiling', { valueAsNumber: true })}
                    />
                    <span className="absolute right-3 top-2.5 text-xs text-muted-foreground">DT</span>
                  </div>
                  {errors.cnamCeiling && (
                    <p className="text-xs font-semibold text-destructive">{errors.cnamCeiling.message}</p>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Clinical section (PRATICIEN only) */}
          {isPractitioner && (
            <div className="space-y-4 pt-2">
              <div className="flex items-center gap-2 border-b border-border/50 pb-1">
                <FileText className="h-4.5 w-4.5 text-primary shrink-0" />
                <h3 className="text-sm font-bold tracking-tight text-foreground/80">Données Médicales</h3>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="anamnesis">Anamnèse / Antécédents</Label>
                <textarea
                  id="anamnesis"
                  className="flex min-h-[80px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 text-foreground"
                  placeholder="Description..."
                  {...register('anamnesis')}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="painScale">Douleur initiale (0-10)</Label>
                  <Input
                    id="painScale"
                    type="number"
                    placeholder="5"
                    error={!!errors.painScale}
                    {...register('painScale', { valueAsNumber: true })}
                  />
                  {errors.painScale && (
                    <p className="text-xs font-semibold text-destructive">{errors.painScale.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="mobility">Mobilité / Diagnostic</Label>
                  <Input
                    id="mobility"
                    placeholder="Flexion dorsale limitée"
                    {...register('mobility')}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Submit */}
          <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsEditModalOpen(false)
                reset()
              }}
            >
              Annuler
            </Button>
            <Button type="submit" isLoading={isEditLoading}>
              Enregistrer les modifications
            </Button>
          </div>
        </form>
      </Dialog>

      {/* Delete Patient Dialog Modal */}
      <Dialog
        isOpen={isDeleteModalOpen}
        onClose={() => {
          setIsDeleteModalOpen(false)
          setDeleteConfirmText('')
        }}
        title="Supprimer définitivement le dossier"
        className="max-w-md"
      >
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground leading-relaxed">
            Vous êtes sur le point de supprimer définitivement le dossier de{' '}
            <strong className="text-foreground">
              {patient.firstName} {patient.lastName}
            </strong>
            . Cette action supprimera également toutes les notes d'évolution et données médicales associées.
          </p>

          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-3 text-destructive text-xs leading-relaxed flex items-start gap-2">
            <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>Cette opération est irréversible et ne peut pas être annulée.</span>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="confirm-delete-input" className="text-xs font-semibold">
              Veuillez saisir <span className="font-mono bg-muted px-1.5 py-0.5 rounded border border-border">SUPPRIMER</span> pour confirmer :
            </Label>
            <Input
              id="confirm-delete-input"
              value={deleteConfirmText}
              onChange={(e) => setDeleteConfirmText(e.target.value)}
              placeholder="SUPPRIMER"
              className="h-9 font-mono"
            />
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsDeleteModalOpen(false)
                setDeleteConfirmText('')
              }}
            >
              Annuler
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeletePatient}
              disabled={deleteConfirmText !== 'SUPPRIMER' || isDeleteLoading}
              isLoading={isDeleteLoading}
            >
              Confirmer la suppression
            </Button>
          </div>
        </div>
      </Dialog>

      {/* Evolution Note Dialog Modal */}
      <Dialog
        isOpen={isNoteModalOpen}
        onClose={() => {
          setIsNoteModalOpen(false)
          resetNote()
        }}
        title={editingNote ? 'Modifier la note d\'évolution' : 'Ajouter une note d\'évolution'}
        className="max-w-md max-h-[90vh] overflow-y-auto"
      >
        {noteError && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2 mb-4">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{noteError}</span>
          </div>
        )}

        <form onSubmit={handleSubmitNote(onNoteSubmit)} className="space-y-4 pt-2">
          {/* Appointment Selection (Create mode only) */}
          {!editingNote && (
            <div className="space-y-1.5">
              <Label htmlFor="appointmentId">Rendez-vous associé <span className="text-destructive">*</span></Label>
              <select
                id="appointmentId"
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-ring disabled:cursor-not-allowed disabled:opacity-50 text-foreground"
                {...registerNote('appointmentId')}
              >
                <option value="">-- Sélectionner un rendez-vous --</option>
                {patientAppointments.map((appt) => {
                  const start = new Date(appt.startTime)
                  const dateStr = formatDate(start)
                  const timeStr = formatTime(start)
                  return (
                    <option key={appt.id} value={appt.id}>
                      {dateStr} à {timeStr} ({appt.sessionType})
                    </option>
                  )
                })}
              </select>
              {noteErrors.appointmentId && (
                <p className="text-xs font-semibold text-destructive">{noteErrors.appointmentId.message}</p>
              )}
            </div>
          )}

          {/* Pain Level (0-10) */}
          <div className="space-y-1.5">
            <Label htmlFor="painLevel">Niveau de douleur (0-10)</Label>
            <div className="flex items-center gap-4">
              <input
                type="range"
                id="painLevel-slider"
                min="0"
                max="10"
                step="1"
                className="flex-1 h-2 bg-muted rounded-lg appearance-none cursor-pointer accent-primary"
                {...registerNote('painLevel', { valueAsNumber: true })}
              />
              <span className="font-extrabold text-sm border border-border rounded px-2.5 py-1 min-w-[3rem] text-center bg-card">
                {isNaN(watchedPainLevel) ? 0 : watchedPainLevel}
              </span>
            </div>
            {noteErrors.painLevel && (
              <p className="text-xs font-semibold text-destructive">{noteErrors.painLevel.message}</p>
            )}
          </div>

          {/* Objectives */}
          <div className="space-y-1.5">
            <Label htmlFor="objectives">Objectifs de Séance</Label>
            <textarea
              id="objectives"
              className="flex min-h-[70px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 text-foreground"
              placeholder="Ex: Améliorer la flexion dorsale..."
              {...registerNote('objectives')}
            />
          </div>

          {/* Exercises */}
          <div className="space-y-1.5">
            <Label htmlFor="exercises">Exercices effectués</Label>
            <textarea
              id="exercises"
              className="flex min-h-[70px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 text-foreground"
              placeholder="Ex: Mobilisation passive, squats..."
              {...registerNote('exercises')}
            />
          </div>

          {/* Observations */}
          <div className="space-y-1.5">
            <Label htmlFor="notes">Observations / Progression</Label>
            <textarea
              id="notes"
              className="flex min-h-[70px] w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 text-foreground"
              placeholder="Ex: Douleur réduite en fin de séance..."
              {...registerNote('notes')}
            />
          </div>

          {/* Submit */}
          <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsNoteModalOpen(false)
                resetNote()
              }}
            >
              Annuler
            </Button>
            <Button type="submit" isLoading={isNoteSubmitLoading}>
              Enregistrer
            </Button>
          </div>
        </form>
      </Dialog>

      {/* Delete Note Dialog Modal */}
      <Dialog
        isOpen={isDeleteNoteModalOpen}
        onClose={() => {
          setIsDeleteNoteModalOpen(false)
          setDeletingNote(null)
        }}
        title="Supprimer la note d'évolution"
        className="max-w-md"
      >
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground leading-relaxed">
            Êtes-vous sûr de vouloir supprimer définitivement cette note d'évolution ? Cette opération ne peut pas être annulée.
          </p>

          <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setIsDeleteNoteModalOpen(false)
                setDeletingNote(null)
              }}
            >
              Annuler
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteNote}
              isLoading={isDeleteNoteLoading}
            >
              Supprimer
            </Button>
          </div>
        </div>
      </Dialog>

      {/* Payment Form Modal */}
      {patient && (
        <PaymentModal
          isOpen={isPaymentModalOpen}
          onClose={() => {
            setIsPaymentModalOpen(false)
            setSelectedPaymentId(null)
          }}
          onSuccess={fetchPatientData}
          patientId={patient.id}
          paymentId={selectedPaymentId}
        />
      )}
    </div>
  )
}

export default PatientDetailPage
