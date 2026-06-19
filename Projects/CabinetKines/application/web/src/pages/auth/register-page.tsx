import React, { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../providers/auth-provider'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { Button } from '../../components/ui/button'
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
} from '../../components/ui/card'
import { Activity, Eye, EyeOff, AlertCircle } from 'lucide-react'

const registerSchema = z
  .object({
    cabinetName: z.string().min(2, 'Le nom du cabinet doit faire au moins 2 caractères'),
    firstName: z.string().min(2, 'Le prénom doit faire au moins 2 caractères'),
    lastName: z.string().min(2, 'Le nom doit faire au moins 2 caractères'),
    email: z.string().min(1, "L'adresse email est requise").email('Adresse email invalide'),
    password: z.string().min(8, 'Le mot de passe doit contenir au moins 8 caractères'),
    confirmPassword: z.string().min(1, 'La confirmation du mot de passe est requise'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Les mots de passe ne correspondent pas',
    path: ['confirmPassword'],
  })

type RegisterFormValues = z.infer<typeof registerSchema>

export const RegisterPage = () => {
  const { register: registerAuth } = useAuth()
  const navigate = useNavigate()
  const [showPassword, setShowPassword] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitLoading, setIsSubmitLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      cabinetName: '',
      firstName: '',
      lastName: '',
      email: '',
      password: '',
      confirmPassword: '',
    },
  })

  const onSubmit = async (values: RegisterFormValues) => {
    setErrorMessage(null)
    setIsSubmitLoading(true)
    try {
      await registerAuth({
        cabinetName: values.cabinetName,
        firstName: values.firstName,
        lastName: values.lastName,
        email: values.email,
        password: values.password,
      })
      navigate('/', { replace: true })
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      const msg =
        err.response?.data?.error?.message ||
        'Une erreur est survenue lors de la création du compte.'
      setErrorMessage(msg)
    } finally {
      setIsSubmitLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col items-center justify-center relative px-4 py-12 overflow-hidden">
      {/* Background radial gradient */}
      <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

      <div className="w-full max-w-lg space-y-6">
        {/* Logo and Brand */}
        <div className="flex flex-col items-center gap-2 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-lg shadow-primary/20">
            <Activity className="h-6 w-6" />
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-primary">CabinetKinés</h1>
          <p className="text-sm text-muted-foreground">
            Créez votre cabinet de kinésithérapie en quelques instants
          </p>
        </div>

        {/* Register Card */}
        <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md shadow-xl border-border">
          <CardHeader>
            <CardTitle>Inscription</CardTitle>
            <CardDescription>
              Configurez votre cabinet de kinésithérapie et votre compte administrateur
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {errorMessage && (
                <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-3 text-destructive text-sm flex items-start gap-2 animate-shake">
                  <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
                  <span>{errorMessage}</span>
                </div>
              )}

              {/* Cabinet Section */}
              <div className="border-b border-border/50 pb-4 mb-4">
                <h3 className="text-sm font-semibold text-primary uppercase tracking-wider mb-3">
                  Informations du cabinet
                </h3>
                <div className="space-y-1.5">
                  <Label htmlFor="cabinetName">Nom du cabinet</Label>
                  <Input
                    id="cabinetName"
                    placeholder="Cabinet de Rééducation El Hana"
                    error={!!errors.cabinetName}
                    {...register('cabinetName')}
                  />
                  {errors.cabinetName && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.cabinetName.message}
                    </p>
                  )}
                </div>
              </div>

              {/* Practitioner Section */}
              <h3 className="text-sm font-semibold text-primary uppercase tracking-wider mb-1">
                Coordonnées du praticien
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* First Name */}
                <div className="space-y-1.5">
                  <Label htmlFor="firstName">Prénom</Label>
                  <Input
                    id="firstName"
                    placeholder="Prénom"
                    error={!!errors.firstName}
                    {...register('firstName')}
                  />
                  {errors.firstName && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.firstName.message}
                    </p>
                  )}
                </div>

                {/* Last Name */}
                <div className="space-y-1.5">
                  <Label htmlFor="lastName">Nom</Label>
                  <Input
                    id="lastName"
                    placeholder="Nom"
                    error={!!errors.lastName}
                    {...register('lastName')}
                  />
                  {errors.lastName && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.lastName.message}
                    </p>
                  )}
                </div>
              </div>

              {/* Email */}
              <div className="space-y-1.5">
                <Label htmlFor="email">Adresse email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="nom@cabinet.com"
                  error={!!errors.email}
                  {...register('email')}
                />
                {errors.email && (
                  <p className="text-xs font-semibold text-destructive mt-1">
                    {errors.email.message}
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Password */}
                <div className="space-y-1.5">
                  <Label htmlFor="password">Mot de passe</Label>
                  <div className="relative">
                    <Input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      placeholder="••••••••"
                      error={!!errors.password}
                      className="pr-10"
                      {...register('password')}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-3 text-muted-foreground hover:text-foreground focus:outline-none"
                      aria-label={showPassword ? 'Masquer' : 'Afficher'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                  {errors.password && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.password.message}
                    </p>
                  )}
                </div>

                {/* Confirm Password */}
                <div className="space-y-1.5">
                  <Label htmlFor="confirmPassword">Confirmer mot de passe</Label>
                  <Input
                    id="confirmPassword"
                    type={showPassword ? 'text' : 'password'}
                    placeholder="••••••••"
                    error={!!errors.confirmPassword}
                    {...register('confirmPassword')}
                  />
                  {errors.confirmPassword && (
                    <p className="text-xs font-semibold text-destructive mt-1">
                      {errors.confirmPassword.message}
                    </p>
                  )}
                </div>
              </div>

              <Button type="submit" className="w-full mt-4" isLoading={isSubmitLoading}>
                Créer le cabinet et s'inscrire
              </Button>
            </form>
          </CardContent>
          <CardFooter className="flex justify-center border-t border-border/50 pt-6">
            <p className="text-sm text-muted-foreground">
              Déjà inscrit ?{' '}
              <Link to="/login" className="font-semibold text-primary hover:underline">
                Se connecter
              </Link>
            </p>
          </CardFooter>
        </Card>
      </div>
    </div>
  )
}

export default RegisterPage
