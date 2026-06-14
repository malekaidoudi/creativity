import React, { useState, useEffect } from 'react'
import { useForm, useFieldArray } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../providers/auth-provider'
import { cabinetService } from '../../services/cabinet.service'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { Button } from '../../components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card'
import {
  Activity,
  Save,
  Trash2,
  Plus,
  AlertCircle,
  CheckCircle2,
  Clock,
  Briefcase,
  Building2,
  Info,
  RefreshCw,
} from 'lucide-react'
import { Link } from 'react-router-dom'

const DAYS_MAP = [
  { key: 'Monday', label: 'Lundi' },
  { key: 'Tuesday', label: 'Mardi' },
  { key: 'Wednesday', label: 'Mercredi' },
  { key: 'Thursday', label: 'Jeudi' },
  { key: 'Friday', label: 'Vendredi' },
  { key: 'Saturday', label: 'Samedi' },
  { key: 'Sunday', label: 'Dimanche' },
]

const cabinetSchema = z.object({
  name: z.string().min(2, 'Le nom du cabinet doit faire au moins 2 caractères'),
  address: z.string().optional(),
  logoUrl: z.string().optional(),
  phone: z.string().optional(),
  email: z
    .string()
    .optional()
    .refine((val) => !val || z.string().email().safeParse(val).success, {
      message: 'Adresse email invalide',
    }),
  openingHours: z.record(
    z.object({
      open: z.boolean(),
      start: z.string(),
      end: z.string(),
    }),
  ),
  sessionTypes: z
    .array(
      z.object({
        name: z.string().min(2, 'Le nom doit faire au moins 2 caractères'),
        duration: z
          .number({ invalid_type_error: 'La durée doit être un nombre' })
          .int()
          .min(5, 'Durée minimale: 5 minutes')
          .max(240, 'Durée maximale: 240 minutes'),
        price: z
          .number({ invalid_type_error: 'Le prix doit être un nombre' })
          .min(0, 'Le prix ne peut pas être négatif'),
      }),
    )
    .min(1, 'Vous devez spécifier au moins un type de séance'),
})

type CabinetFormValues = z.infer<typeof cabinetSchema>

export const CabinetPage = () => {
  const { user } = useAuth()
  const isReadOnly = user?.role === 'SECRETAIRE'

  const [isLoading, setIsLoading] = useState(true)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitLoading, setIsSubmitLoading] = useState(false)

  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CabinetFormValues>({
    resolver: zodResolver(cabinetSchema),
    defaultValues: {
      name: '',
      address: '',
      logoUrl: '',
      phone: '',
      email: '',
      openingHours: {
        Monday: { open: true, start: '08:00', end: '18:00' },
        Tuesday: { open: true, start: '08:00', end: '18:00' },
        Wednesday: { open: true, start: '08:00', end: '18:00' },
        Thursday: { open: true, start: '08:00', end: '18:00' },
        Friday: { open: true, start: '08:00', end: '18:00' },
        Saturday: { open: false, start: '08:00', end: '18:00' },
        Sunday: { open: false, start: '08:00', end: '18:00' },
      },
      sessionTypes: [{ name: 'Séance de kinésithérapie', duration: 30, price: 35 }],
    },
  })

  const { fields, append, remove } = useFieldArray({
    control,
    name: 'sessionTypes',
  })

  const fetchCabinet = async () => {
    setIsLoading(true)
    setErrorMessage(null)
    try {
      const data = await cabinetService.getCabinet()

      // Parse openingHours JSON to form format
      const formOpeningHours: Record<string, { open: boolean; start: string; end: string }> = {}
      DAYS_MAP.forEach((day) => {
        formOpeningHours[day.key] = { open: false, start: '08:00', end: '18:00' }
      })

      if (data.openingHours) {
        Object.entries(data.openingHours).forEach(([day, value]) => {
          const [start, end] = value.split('-')
          if (start && end) {
            formOpeningHours[day] = { open: true, start, end }
          }
        })
      }

      reset({
        name: data.name,
        address: data.address || '',
        logoUrl: data.logoUrl || '',
        phone: data.phone || '',
        email: data.email || '',
        openingHours: formOpeningHours,
        sessionTypes: data.sessionTypes || [],
      })
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setErrorMessage(
        err.response?.data?.error?.message ||
          'Impossible de récupérer les paramètres du cabinet.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchCabinet()
  }, [])

  const onSubmit = async (values: CabinetFormValues) => {
    if (isReadOnly) return
    setSuccessMessage(null)
    setErrorMessage(null)
    setIsSubmitLoading(true)

    try {
      // Map opening hours back to database JSON format
      const formattedOpeningHours: Record<string, string> = {}
      Object.entries(values.openingHours).forEach(([day, settings]) => {
        if (settings.open) {
          formattedOpeningHours[day] = `${settings.start}-${settings.end}`
        }
      })

      await cabinetService.updateCabinet({
        name: values.name,
        address: values.address || null,
        logoUrl: values.logoUrl || null,
        phone: values.phone || null,
        email: values.email || null,
        openingHours: formattedOpeningHours,
        sessionTypes: values.sessionTypes,
      })

      setSuccessMessage('Paramètres du cabinet mis à jour avec succès.')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setErrorMessage(
        err.response?.data?.error?.message || "Une erreur est survenue lors de l'enregistrement.",
      )
    } finally {
      setIsSubmitLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-300 relative">
      <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

      {/* Header section matching dashboard */}
      <header className="sticky top-0 z-40 w-full border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-16 items-center justify-between px-6 max-w-7xl mx-auto">
          <Link to="/" className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary text-primary-foreground">
              <Activity className="h-6 w-6" />
            </div>
            <span className="text-xl font-bold tracking-tight text-primary">CabinetKinés</span>
          </Link>
          <Link to="/">
            <Button variant="outline" size="sm">
              Tableau de bord
            </Button>
          </Link>
        </div>
      </header>

      <main className="container px-6 py-10 max-w-4xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight">Configuration du Cabinet</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Gérez les coordonnées du cabinet, les plages d'horaires d'ouverture et vos tarifs.
            </p>
          </div>
        </div>

        {/* Read-only notification badge */}
        {isReadOnly && (
          <div className="rounded-lg bg-amber-500/10 border border-amber-500/20 p-4 text-amber-700 dark:text-amber-400 text-sm flex items-start gap-2 mb-6">
            <Info className="h-5 w-5 shrink-0 mt-0.5" />
            <span>
              <strong>Mode Lecture Seule</strong> : Seuls les praticiens administrateurs sont
              autorisés à modifier les paramètres du cabinet.
            </span>
          </div>
        )}

        {successMessage && (
          <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/20 p-4 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-2 mb-6">
            <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{successMessage}</span>
          </div>
        )}

        {errorMessage && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2 mb-6">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{errorMessage}</span>
          </div>
        )}

        {isLoading ? (
          <div className="py-20 flex flex-col items-center justify-center gap-3">
            <RefreshCw className="h-8 w-8 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Chargement des paramètres du cabinet...</p>
          </div>
        ) : (
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-8">
            {/* Card 1: General Info */}
            <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
              <CardHeader className="flex flex-row items-center gap-3 border-b border-border/50 pb-4">
                <Building2 className="h-5 w-5 text-primary" />
                <div>
                  <CardTitle className="text-base font-bold">Informations Générales</CardTitle>
                  <CardDescription className="text-xs">
                    Coordonnées et adresse de votre cabinet
                  </CardDescription>
                </div>
              </CardHeader>
              <CardContent className="pt-6 space-y-4">
                {/* Name */}
                <div className="space-y-1.5">
                  <Label htmlFor="name">Nom du cabinet</Label>
                  <Input
                    id="name"
                    disabled={isReadOnly}
                    error={!!errors.name}
                    {...register('name')}
                  />
                  {errors.name && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.name.message}
                    </p>
                  )}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {/* Phone */}
                  <div className="space-y-1.5">
                    <Label htmlFor="phone">Numéro de téléphone</Label>
                    <Input
                      id="phone"
                      disabled={isReadOnly}
                      placeholder="+216 71 000 000"
                      {...register('phone')}
                    />
                  </div>

                  {/* Email */}
                  <div className="space-y-1.5">
                    <Label htmlFor="email">Adresse email</Label>
                    <Input
                      id="email"
                      type="email"
                      disabled={isReadOnly}
                      placeholder="contact@cabinet.tn"
                      error={!!errors.email}
                      {...register('email')}
                    />
                    {errors.email && (
                      <p className="text-xs font-semibold text-destructive mt-1">
                        {errors.email.message}
                      </p>
                    )}
                  </div>
                </div>

                {/* Address */}
                <div className="space-y-1.5">
                  <Label htmlFor="address">Adresse physique</Label>
                  <Input
                    id="address"
                    disabled={isReadOnly}
                    placeholder="Adresse complète"
                    {...register('address')}
                  />
                </div>

                {/* Logo URL */}
                <div className="space-y-1.5">
                  <Label htmlFor="logoUrl">URL du logo</Label>
                  <Input
                    id="logoUrl"
                    disabled={isReadOnly}
                    placeholder="https://votre-cabinet.tn/logo.png"
                    {...register('logoUrl')}
                  />
                  <p className="text-[11px] text-muted-foreground">
                    Fournissez une URL directe vers l'image de votre logo.
                  </p>
                </div>
              </CardContent>
            </Card>

            {/* Card 2: Opening Hours */}
            <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
              <CardHeader className="flex flex-row items-center gap-3 border-b border-border/50 pb-4">
                <Clock className="h-5 w-5 text-primary" />
                <div>
                  <CardTitle className="text-base font-bold">Horaires d'Ouverture</CardTitle>
                  <CardDescription className="text-xs">
                    Configurez les jours et plages horaires de consultation
                  </CardDescription>
                </div>
              </CardHeader>
              <CardContent className="pt-6 space-y-4">
                {DAYS_MAP.map((day) => (
                  <div
                    key={day.key}
                    className="flex flex-col sm:flex-row sm:items-center justify-between py-2 border-b border-border/30 last:border-0 gap-3"
                  >
                    <div className="flex items-center gap-3 w-32">
                      <input
                        type="checkbox"
                        id={`hours-${day.key}-open`}
                        disabled={isReadOnly}
                        className="rounded border-input text-primary focus:ring-ring h-4 w-4 cursor-pointer disabled:cursor-not-allowed"
                        {...register(`openingHours.${day.key}.open`)}
                      />
                      <label
                        htmlFor={`hours-${day.key}-open`}
                        className="text-sm font-semibold cursor-pointer select-none text-foreground/90 disabled:opacity-50"
                      >
                        {day.label}
                      </label>
                    </div>

                    <div className="flex items-center gap-2">
                      <Input
                        type="text"
                        disabled={isReadOnly}
                        placeholder="08:00"
                        className="w-24 text-center h-9"
                        {...register(`openingHours.${day.key}.start`)}
                      />
                      <span className="text-xs text-muted-foreground">à</span>
                      <Input
                        type="text"
                        disabled={isReadOnly}
                        placeholder="18:00"
                        className="w-24 text-center h-9"
                        {...register(`openingHours.${day.key}.end`)}
                      />
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Card 3: Session Types */}
            <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-sm">
              <CardHeader className="flex flex-row items-center gap-3 border-b border-border/50 pb-4">
                <Briefcase className="h-5 w-5 text-primary" />
                <div>
                  <CardTitle className="text-base font-bold">
                    Tarification & Types de Séances
                  </CardTitle>
                  <CardDescription className="text-xs">
                    Définissez vos actes, durées en minutes et tarifs en Dinars Tunisiens (DT)
                  </CardDescription>
                </div>
              </CardHeader>
              <CardContent className="pt-6 space-y-4">
                {errors.sessionTypes?.root && (
                  <p className="text-xs font-semibold text-destructive mb-2">
                    {errors.sessionTypes.root.message}
                  </p>
                )}

                <div className="space-y-4">
                  {fields.map((field, index) => (
                    <div
                      key={field.id}
                      className="flex flex-col sm:flex-row items-start sm:items-center gap-3 border-b border-border/20 pb-4 last:border-0"
                    >
                      {/* Name */}
                      <div className="flex-1 w-full space-y-1">
                        <Label className="text-xs sm:hidden">Type d'acte</Label>
                        <Input
                          placeholder="Ex: Rééducation fonctionnelle"
                          disabled={isReadOnly}
                          error={!!errors.sessionTypes?.[index]?.name}
                          {...register(`sessionTypes.${index}.name` as const)}
                        />
                        {errors.sessionTypes?.[index]?.name && (
                          <p className="text-[11px] font-semibold text-destructive">
                            {errors.sessionTypes[index]?.name?.message}
                          </p>
                        )}
                      </div>

                      {/* Duration */}
                      <div className="w-full sm:w-32 space-y-1">
                        <Label className="text-xs sm:hidden">Durée (minutes)</Label>
                        <div className="relative">
                          <Input
                            type="number"
                            placeholder="30"
                            disabled={isReadOnly}
                            error={!!errors.sessionTypes?.[index]?.duration}
                            className="pr-10"
                            {...register(`sessionTypes.${index}.duration` as const, {
                              valueAsNumber: true,
                            })}
                          />
                          <span className="absolute right-3 top-2.5 text-xs text-muted-foreground">
                            min
                          </span>
                        </div>
                        {errors.sessionTypes?.[index]?.duration && (
                          <p className="text-[11px] font-semibold text-destructive">
                            {errors.sessionTypes[index]?.duration?.message}
                          </p>
                        )}
                      </div>

                      {/* Price */}
                      <div className="w-full sm:w-32 space-y-1">
                        <Label className="text-xs sm:hidden">Prix (DT)</Label>
                        <div className="relative">
                          <Input
                            type="number"
                            step="0.001"
                            placeholder="35"
                            disabled={isReadOnly}
                            error={!!errors.sessionTypes?.[index]?.price}
                            className="pr-10"
                            {...register(`sessionTypes.${index}.price` as const, {
                              valueAsNumber: true,
                            })}
                          />
                          <span className="absolute right-3 top-2.5 text-xs text-muted-foreground">
                            DT
                          </span>
                        </div>
                        {errors.sessionTypes?.[index]?.price && (
                          <p className="text-[11px] font-semibold text-destructive">
                            {errors.sessionTypes[index]?.price?.message}
                          </p>
                        )}
                      </div>

                      {/* Action */}
                      {!isReadOnly && (
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          disabled={fields.length === 1}
                          className="h-10 w-10 shrink-0 text-muted-foreground hover:text-destructive hover:bg-destructive/10"
                          onClick={() => remove(index)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  ))}

                  {!isReadOnly && (
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="mt-2"
                      onClick={() => append({ name: '', duration: 30, price: 30 })}
                    >
                      <Plus className="h-4 w-4 mr-2" />
                      Ajouter un type de séance
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Submit */}
            {!isReadOnly && (
              <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
                <Button type="submit" isLoading={isSubmitLoading}>
                  <Save className="h-4 w-4 mr-2" />
                  Sauvegarder les paramètres
                </Button>
              </div>
            )}
          </form>
        )}
      </main>
    </div>
  )
}

export default CabinetPage
