import React, { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import type { User } from '../../types/auth'
import { Dialog } from '../ui/dialog'
import { Input } from '../ui/input'
import { Label } from '../ui/label'
import { Select } from '../ui/select'
import { Button } from '../ui/button'
import { AlertCircle } from 'lucide-react'

const createUserSchema = z.object({
  firstName: z.string().min(2, 'Le prénom doit faire au moins 2 caractères'),
  lastName: z.string().min(2, 'Le nom doit faire au moins 2 caractères'),
  email: z.string().min(1, "L'adresse email est requise").email('Adresse email invalide'),
  role: z.enum(['PRATICIEN', 'SECRETAIRE'], { errorMap: () => ({ message: 'Rôle invalide' }) }),
  password: z.string().min(8, 'Le mot de passe doit faire au moins 8 caractères'),
})

const editUserSchema = z.object({
  firstName: z.string().min(2, 'Le prénom doit faire au moins 2 caractères'),
  lastName: z.string().min(2, 'Le nom doit faire au moins 2 caractères'),
  email: z.string().min(1, "L'adresse email est requise").email('Adresse email invalide'),
  role: z.enum(['PRATICIEN', 'SECRETAIRE'], { errorMap: () => ({ message: 'Rôle invalide' }) }),
})

type CreateUserFormValues = z.infer<typeof createUserSchema>
type EditUserFormValues = z.infer<typeof editUserSchema>

interface UserFormModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (values: CreateUserFormValues & EditUserFormValues) => Promise<void>
  initialValues?: User | null
  submitLoading?: boolean
  error?: string | null
}

export const UserFormModal = ({
  isOpen,
  onClose,
  onSubmit,
  initialValues,
  submitLoading,
  error,
}: UserFormModalProps) => {
  const isEditMode = !!initialValues
  const currentSchema = isEditMode ? editUserSchema : createUserSchema

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateUserFormValues & EditUserFormValues>({
    resolver: zodResolver(currentSchema),
    defaultValues: {
      firstName: '',
      lastName: '',
      email: '',
      role: 'SECRETAIRE',
      password: '',
    },
  })

  // Reset form when modal opens or initialValues change
  useEffect(() => {
    if (isOpen) {
      if (initialValues) {
        reset({
          firstName: initialValues.firstName,
          lastName: initialValues.lastName,
          email: initialValues.email,
          role: initialValues.role,
          password: '',
        })
      } else {
        reset({
          firstName: '',
          lastName: '',
          email: '',
          role: 'SECRETAIRE',
          password: '',
        })
      }
    }
  }, [isOpen, initialValues, reset])

  return (
    <Dialog
      isOpen={isOpen}
      onClose={onClose}
      title={isEditMode ? 'Modifier le membre' : 'Ajouter un membre'}
      description={
        isEditMode
          ? "Mettez à jour les coordonnées et le rôle de l'utilisateur."
          : 'Enregistrez un nouveau praticien ou secrétaire pour votre cabinet.'
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4 pt-2">
        {error && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-3 text-destructive text-sm flex items-start gap-2">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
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
            <p className="text-xs font-semibold text-destructive mt-1">{errors.email.message}</p>
          )}
        </div>

        {/* Role */}
        <div className="space-y-1.5">
          <Label htmlFor="role">Rôle</Label>
          <Select id="role" error={!!errors.role} {...register('role')}>
            <option value="PRATICIEN">Praticien</option>
            <option value="SECRETAIRE">Secrétaire</option>
          </Select>
          {errors.role && (
            <p className="text-xs font-semibold text-destructive mt-1">{errors.role.message}</p>
          )}
        </div>

        {/* Password (only in create mode) */}
        {!isEditMode && (
          <div className="space-y-1.5">
            <Label htmlFor="password">Mot de passe provisoire</Label>
            <Input
              id="password"
              type="password"
              placeholder="••••••••"
              error={!!errors.password}
              {...register('password')}
            />
            {errors.password && (
              <p className="text-xs font-semibold text-destructive mt-1">
                {errors.password.message}
              </p>
            )}
          </div>
        )}

        <div className="flex justify-end gap-3 pt-4 border-t border-border/50">
          <Button type="button" variant="ghost" onClick={onClose}>
            Annuler
          </Button>
          <Button type="submit" isLoading={submitLoading}>
            {isEditMode ? 'Enregistrer les modifications' : 'Ajouter le membre'}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}

export default UserFormModal
