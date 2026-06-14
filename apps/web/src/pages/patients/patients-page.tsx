import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../providers/auth-provider'
import { patientService } from '../../services/patient.service'
import type { Patient } from '../../types/patient'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Card, CardContent } from '../../components/ui/card'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { Dialog } from '../../components/ui/dialog'
import {
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  FolderHeart,
  Phone,
  Calendar,
  Shield,
  FileText,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { TableSkeleton } from '../../components/common/skeleton'
import { EmptyState } from '../../components/common/empty-state'
import { useToast } from '../../providers/toast-provider'
import { handleApiError } from '../../lib/error-handler'
import { formatDate, pluralize } from '../../lib/formatters'

// Form validation schema aligned with backend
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

export const PatientsPage = () => {
  const { user: currentUser } = useAuth()
  const navigate = useNavigate()
  const isPractitioner = currentUser?.role === 'PRATICIEN'
  const { toast } = useToast()

  // List states
  const [patients, setPatients] = useState<Patient[]>([])
  const [isLoading, setIsLoading] = useState(true)

  // Filters & Pagination
  const [searchQuery, setSearchQuery] = useState('')
  const [cnamFilter, setCnamFilter] = useState(false)
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [totalPages, setTotalPages] = useState(1)
  const [totalCount, setTotalCount] = useState(0)

  // Modal creation states
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [isSubmitLoading, setIsSubmitLoading] = useState(false)

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<PatientFormValues>({
    resolver: zodResolver(patientFormSchema),
    defaultValues: {
      firstName: '',
      lastName: '',
      birthDate: '',
      phone: '',
      email: '',
      address: '',
      profession: '',
      isCnamChecked: false,
      cnamNumber: '',
      cnamFiliere: '',
      anamnesis: '',
      mobility: '',
    },
  })

  // Watch CNAM checkbox to conditionally render specific input fields
  const isCnamChecked = watch('isCnamChecked')

  const fetchPatients = async () => {
    setIsLoading(true)
    try {
      const response = await patientService.getPatients({
        search: searchQuery || undefined,
        isCnam: cnamFilter ? true : undefined,
        page: currentPage,
        limit: pageSize,
      })
      setPatients(response.data)
      setTotalPages(response.meta.totalPages)
      setTotalCount(response.meta.total)
    } catch (error) {
      handleApiError(error, toast)
    } finally {
      setIsLoading(false)
    }
  }

  // Trigger listing fetch on filter/page change
  useEffect(() => {
    fetchPatients()
  }, [searchQuery, cnamFilter, currentPage, pageSize])

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setSearchQuery(e.target.value)
    setCurrentPage(1) // Reset to first page
  }

  const handleCnamFilterChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setCnamFilter(e.target.checked)
    setCurrentPage(1) // Reset to first page
  }

  const handlePageSizeChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setPageSize(Number(e.target.value))
    setCurrentPage(1)
  }

  // Form submit handler
  const onSubmit = async (values: PatientFormValues) => {
    setIsSubmitLoading(true)
    try {
      // Build creation payload
      const payload: Omit<Patient, 'id' | 'cabinetId' | 'createdAt' | 'updatedAt'> = {
        firstName: values.firstName,
        lastName: values.lastName,
        birthDate: values.birthDate || null,
        phone: values.phone || null,
        email: values.email || null,
        address: values.address || null,
        profession: values.profession || null,
      }

      // Add CNAM details if switch is enabled
      if (values.isCnamChecked) {
        payload.cnamNumber = values.cnamNumber || null
        payload.cnamFiliere = values.cnamFiliere || null
        payload.cnamCeiling = isNaN(Number(values.cnamCeiling)) ? null : Number(values.cnamCeiling)
      }

      // Add clinical details only if practitioner
      if (isPractitioner) {
        payload.anamnesis = values.anamnesis || null
        if (!isNaN(Number(values.painScale)) || values.mobility) {
          payload.initialEvaluation = {
            painScale: isNaN(Number(values.painScale)) ? undefined : Number(values.painScale),
            mobility: values.mobility || undefined,
          }
        }
      }

      await patientService.createPatient(payload)

      toast.success('Fiche patient créée avec succès.')
      setIsModalOpen(false)
      reset()
      fetchPatients()
    } catch (error) {
      handleApiError(error, toast)
    } finally {
      setIsSubmitLoading(false)
    }
  }

  return (
    <div className="w-full space-y-6">
      <div className="flex flex-col sm:flex-row justify-between sm:items-end gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">Dossiers Patients</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Gérez les informations administratives et médicales de vos patients.
          </p>
        </div>
        <Button onClick={() => setIsModalOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Ajouter un patient
        </Button>
      </div>

      {/* Filters Controls Panel */}
      <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm mb-6">
        <CardContent className="p-4 flex flex-col md:flex-row md:items-center gap-4">
          {/* Search */}
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Rechercher par nom, prénom, téléphone ou CNAM..."
              value={searchQuery}
              onChange={handleSearchChange}
              className="pl-9 h-10"
            />
          </div>

          {/* CNAM Filter Checkbox */}
          <div className="flex items-center gap-2 select-none shrink-0">
            <input
              type="checkbox"
              id="filter-cnam"
              checked={cnamFilter}
              onChange={handleCnamFilterChange}
              className="rounded border-input text-primary focus:ring-ring h-4 w-4 cursor-pointer"
            />
            <label
              htmlFor="filter-cnam"
              className="text-sm font-semibold cursor-pointer text-foreground/90"
            >
              Filtre CNAM uniquement
            </label>
          </div>
        </CardContent>
      </Card>

      {/* Patients List Grid/Table */}
      {isLoading ? (
        <TableSkeleton rows={6} cols={5} />
      ) : patients.length === 0 ? (
        <EmptyState
          icon={FolderHeart}
          title="Aucun patient trouvé"
          description={
            searchQuery || cnamFilter
              ? 'Aucun patient ne correspond à vos critères de recherche.'
              : 'Commencez par ajouter votre premier dossier patient.'
          }
          actionLabel={searchQuery || cnamFilter ? 'Réinitialiser les filtres' : undefined}
          onAction={
            searchQuery || cnamFilter
              ? () => {
                  setSearchQuery('')
                  setCnamFilter(false)
                }
              : undefined
          }
        />
      ) : (
        <div className="space-y-4">
          {/* Table Header (hidden on mobile) */}
          <div className="hidden md:grid grid-cols-12 gap-4 px-6 py-3 text-xs font-semibold text-muted-foreground border-b border-border/60">
            <div className="col-span-4">PATIENT</div>
            <div className="col-span-2">DATE DE NAISSANCE</div>
            <div className="col-span-2">TÉLÉPHONE</div>
            <div className="col-span-2">COUVERTURE</div>
            <div className="col-span-2 text-right">ACTION</div>
          </div>

          {/* Patients Rows */}
          <div className="space-y-3">
            {patients.map((patient) => (
              <div
                key={patient.id}
                onClick={() => navigate(`/patients/${patient.id}`)}
                className="grid grid-cols-1 md:grid-cols-12 gap-3 md:gap-4 items-center px-6 py-4 rounded-xl border border-border bg-card/65 dark:bg-slate-900/65 backdrop-blur-md shadow-sm hover:shadow-md hover:border-primary/30 dark:hover:border-primary/20 transition-all duration-300 cursor-pointer group"
              >
                {/* Name */}
                <div className="col-span-1 md:col-span-4 flex items-center gap-3">
                  <div className="h-10 w-10 rounded-lg bg-primary/10 text-primary flex items-center justify-center font-bold text-sm shrink-0 uppercase">
                    {patient.firstName[0]}
                    {patient.lastName[0]}
                  </div>
                  <div className="flex flex-col min-w-0">
                    <span className="font-bold text-foreground group-hover:text-primary transition-colors truncate">
                      {patient.firstName} {patient.lastName}
                    </span>
                    <span className="text-xs text-muted-foreground truncate">{patient.email || 'Pas d\'email'}</span>
                  </div>
                </div>

                {/* BirthDate */}
                <div className="col-span-1 md:col-span-2 flex items-center gap-2 text-sm text-foreground/80 md:text-foreground">
                  <Calendar className="h-4 w-4 md:hidden text-muted-foreground shrink-0" />
                  <span>{formatDate(patient.birthDate)}</span>
                </div>

                {/* Phone */}
                <div className="col-span-1 md:col-span-2 flex items-center gap-2 text-sm text-foreground/80 md:text-foreground">
                  <Phone className="h-4 w-4 md:hidden text-muted-foreground shrink-0" />
                  <span>{patient.phone || 'N/A'}</span>
                </div>

                {/* Badges */}
                <div className="col-span-1 md:col-span-2 flex items-center gap-2">
                  {patient.cnamNumber ? (
                    <Badge variant="success" className="bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20">
                      CNAM : {patient.cnamFiliere || 'Général'}
                    </Badge>
                  ) : (
                    <Badge variant="secondary" className="bg-slate-100 dark:bg-slate-800 text-slate-500 border-transparent">Standard</Badge>
                  )}
                </div>

                {/* Consultation trigger */}
                <div className="col-span-1 md:col-span-2 text-right md:block flex justify-end">
                  <Button variant="ghost" size="sm" className="text-primary hover:text-primary hover:bg-primary/10 shrink-0">
                    Consulter
                  </Button>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination Panel */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-6 border-t border-border/60">
            <div className="flex items-center gap-3 text-xs text-muted-foreground select-none">
              <span>Total : <strong>{pluralize(totalCount, 'patient', 'patients')}</strong></span>
              <span className="border-l border-border h-4"></span>
              <div className="flex items-center gap-1.5">
                <span>Lignes par page :</span>
                <select
                  value={pageSize}
                  onChange={handlePageSizeChange}
                  className="bg-card border border-border rounded px-1.5 py-0.5 outline-none cursor-pointer focus:border-primary text-xs"
                >
                  <option value={10}>10</option>
                  <option value={25}>25</option>
                  <option value={50}>50</option>
                </select>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="icon"
                className="h-8 w-8"
                disabled={currentPage === 1}
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <span className="text-xs font-semibold px-2">
                Page {currentPage} sur {totalPages || 1}
              </span>
              <Button
                variant="outline"
                size="icon"
                className="h-8 w-8"
                disabled={currentPage === totalPages || totalPages === 0}
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Creation Modal Form */}
      <Dialog
        isOpen={isModalOpen}
        onClose={() => {
          setIsModalOpen(false)
          reset()
        }}
        title="Ajouter un nouveau dossier patient"
        className="max-w-2xl max-h-[90vh] overflow-y-auto"
      >
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 pt-2">
            {/* Section 1: Identity */}
            <div className="space-y-4">
              <div className="flex items-center gap-2 border-b border-border/50 pb-1">
                <FolderHeart className="h-4.5 w-4.5 text-primary shrink-0" />
                <h3 className="text-sm font-bold tracking-tight text-foreground/80">Informations Générales</h3>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="firstName">Prénom <span className="text-destructive">*</span></Label>
                  <Input
                    id="firstName"
                    error={!!errors.firstName}
                    placeholder="Ex: Mohamed"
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
                    placeholder="Ex: Trabelsi"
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
                    placeholder="Ex: +216 98 123 456"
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
                    placeholder="Ex: Enseignant"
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

            {/* Section 2: CNAM */}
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
                      placeholder="Format: 12345678-90"
                      {...register('cnamNumber')}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="cnamFiliere">Filière</Label>
                    <Input
                      id="cnamFiliere"
                      placeholder="Ex: AP, Coufil"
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

            {/* Section 3: Clinical (Practitioners only) */}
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
                    placeholder="Description de la pathologie, antécédents médicaux..."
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
                      placeholder="Ex: Flexion dorsale limitée de 10°"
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
                  setIsModalOpen(false)
                  reset()
                }}
              >
                Annuler
              </Button>
              <Button type="submit" isLoading={isSubmitLoading}>
                Enregistrer le dossier
              </Button>
            </div>
          </form>
      </Dialog>
    </div>
  )
}

export default PatientsPage
