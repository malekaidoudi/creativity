import React, { useState, useEffect } from 'react'
import { useAuth } from '../../providers/auth-provider'
import { userService } from '../../services/user.service'
import type { CreateUserPayload, UpdateUserPayload } from '../../services/user.service'
import type { User } from '../../types/auth'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Card, CardContent } from '../../components/ui/card'
import { UserFormModal } from '../../components/settings/user-form-modal'
import { DeactivateConfirmModal } from '../../components/settings/deactivate-confirm-modal'
import { Activity, Plus, Edit2, ShieldAlert, AlertCircle, RefreshCw, UserX } from 'lucide-react'
import { Link } from 'react-router-dom'

export const UsersPage = () => {
  const { user: currentUser } = useAuth()
  const [users, setUsers] = useState<User[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [listError, setListError] = useState<string | null>(null)

  // Modal states
  const [isFormOpen, setIsFormOpen] = useState(false)
  const [editingUser, setEditingUser] = useState<User | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [isFormSubmitLoading, setIsFormSubmitLoading] = useState(false)

  const [isDeactivateOpen, setIsDeactivateOpen] = useState(false)
  const [deactivatingUser, setDeactivatingUser] = useState<User | null>(null)
  const [deactivateError, setDeactivateError] = useState<string | null>(null)
  const [isDeactivateSubmitLoading, setIsDeactivateSubmitLoading] = useState(false)

  const fetchUsers = async () => {
    setIsLoading(true)
    setListError(null)
    try {
      const data = await userService.getUsers()
      setUsers(data)
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setListError(
        err.response?.data?.error?.message || 'Impossible de récupérer les membres du cabinet.',
      )
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchUsers()
  }, [])

  // Handle Form Submission (Add or Edit)
  const handleFormSubmit = async (values: CreateUserPayload & UpdateUserPayload) => {
    setFormError(null)
    setIsFormSubmitLoading(true)
    try {
      if (editingUser) {
        // Edit flow
        const updated = await userService.updateUser(editingUser.id, {
          firstName: values.firstName,
          lastName: values.lastName,
          email: values.email,
          role: values.role,
        })
        setUsers(users.map((u) => (u.id === editingUser.id ? updated : u)))
      } else {
        // Add flow
        const created = await userService.createUser({
          firstName: values.firstName,
          lastName: values.lastName,
          email: values.email,
          role: values.role,
          password: values.password,
        })
        setUsers([...users, created])
      }
      setIsFormOpen(false)
      setEditingUser(null)
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setFormError(
        err.response?.data?.error?.message || 'Une erreur est survenue lors de la validation.',
      )
    } finally {
      setIsFormSubmitLoading(false)
    }
  }

  // Handle Deactivation Confirm
  const handleDeactivateConfirm = async () => {
    if (!deactivatingUser) return
    setDeactivateError(null)
    setIsDeactivateSubmitLoading(true)
    try {
      const deactivated = await userService.deactivateUser(deactivatingUser.id)
      setUsers(users.map((u) => (u.id === deactivatingUser.id ? deactivated : u)))
      setIsDeactivateOpen(false)
      setDeactivatingUser(null)
    } catch (error) {
      const err = error as { response?: { data?: { error?: { message?: string } } } }
      setDeactivateError(
        err.response?.data?.error?.message || 'Impossible de désactiver cet utilisateur.',
      )
    } finally {
      setIsDeactivateSubmitLoading(false)
    }
  }

  // Roles Guard: Only PRATICIEN can access user settings
  if (currentUser?.role !== 'PRATICIEN') {
    return (
      <div className="min-h-screen bg-background text-foreground flex flex-col items-center justify-center p-6 relative">
        <div className="absolute inset-0 -z-10 h-full w-full bg-white dark:bg-slate-950 bg-[radial-gradient(#e2e8f0_1px,transparent_1px)] dark:bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px]"></div>

        <div className="max-w-md w-full p-8 rounded-2xl border border-border bg-card shadow-xl flex flex-col items-center text-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-destructive/10 text-destructive">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-destructive">Accès Refusé</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Seuls les praticiens administrateurs sont autorisés à consulter et modifier les profils
            des membres du cabinet.
          </p>
          <Link to="/" className="w-full mt-2">
            <Button className="w-full">Retour au tableau de bord</Button>
          </Link>
        </div>
      </div>
    )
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

      <main className="container px-6 py-10 max-w-7xl mx-auto">
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight">Membres du Cabinet</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Gérez les comptes des praticiens et secrétaires travaillant au sein de votre cabinet.
            </p>
          </div>
          <div className="flex gap-2 shrink-0">
            <Button variant="outline" size="sm" onClick={fetchUsers} disabled={isLoading}>
              <RefreshCw className={`h-4 w-4 ${isLoading ? 'animate-spin' : ''}`} />
            </Button>
            <Button
              size="sm"
              onClick={() => {
                setEditingUser(null)
                setFormError(null)
                setIsFormOpen(true)
              }}
            >
              <Plus className="h-4 w-4 mr-2" />
              Ajouter un membre
            </Button>
          </div>
        </div>

        {listError && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2 mb-6 max-w-4xl">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{listError}</span>
          </div>
        )}

        {/* Users Table Card */}
        <Card className="bg-card/65 dark:bg-slate-900/65 backdrop-blur-md border border-border shadow-md max-w-6xl">
          <CardContent className="p-0">
            {isLoading ? (
              <div className="py-20 flex flex-col items-center justify-center gap-3">
                <RefreshCw className="h-8 w-8 animate-spin text-primary" />
                <p className="text-sm text-muted-foreground">
                  Chargement de la liste des membres...
                </p>
              </div>
            ) : users.length === 0 ? (
              <div className="py-20 text-center">
                <p className="text-sm text-muted-foreground">Aucun membre enregistré.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-border/60 bg-muted/30">
                      <th className="p-4 font-semibold text-sm">Nom Complet</th>
                      <th className="p-4 font-semibold text-sm">Adresse Email</th>
                      <th className="p-4 font-semibold text-sm">Rôle</th>
                      <th className="p-4 font-semibold text-sm">Statut</th>
                      <th className="p-4 font-semibold text-sm text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((row) => (
                      <tr
                        key={row.id}
                        className="border-b border-border/40 hover:bg-muted/10 transition-colors"
                      >
                        <td className="p-4 font-medium text-sm">
                          {row.firstName} {row.lastName}
                          {row.id === currentUser?.id && (
                            <span className="ml-2 text-[10px] bg-primary/10 text-primary px-2 py-0.5 rounded-full font-semibold">
                              Vous
                            </span>
                          )}
                        </td>
                        <td className="p-4 text-sm text-muted-foreground">{row.email}</td>
                        <td className="p-4">
                          <Badge variant={row.role === 'PRATICIEN' ? 'default' : 'secondary'}>
                            {row.role === 'PRATICIEN' ? 'Praticien' : 'Secrétaire'}
                          </Badge>
                        </td>
                        <td className="p-4">
                          <Badge variant={row.isActive ? 'success' : 'destructive'}>
                            {row.isActive ? 'Actif' : 'Désactivé'}
                          </Badge>
                        </td>
                        <td className="p-4 text-right">
                          <div className="flex justify-end gap-2">
                            <Button
                              variant="ghost"
                              size="sm"
                              className="h-8 px-2.5 text-muted-foreground hover:text-foreground"
                              onClick={() => {
                                setEditingUser(row)
                                setFormError(null)
                                setIsFormOpen(true)
                              }}
                            >
                              <Edit2 className="h-3.5 w-3.5 mr-1.5" />
                              Modifier
                            </Button>

                            {row.isActive ? (
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-8 px-2.5 text-destructive hover:bg-destructive/10"
                                disabled={row.id === currentUser?.id}
                                onClick={() => {
                                  setDeactivatingUser(row)
                                  setDeactivateError(null)
                                  setIsDeactivateOpen(true)
                                }}
                              >
                                <UserX className="h-3.5 w-3.5 mr-1.5" />
                                Désactiver
                              </Button>
                            ) : (
                              <span className="text-xs text-muted-foreground italic px-2.5 py-1">
                                Désactivé
                              </span>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </main>

      {/* Form Dialog Modal */}
      <UserFormModal
        isOpen={isFormOpen}
        onClose={() => {
          setIsFormOpen(false)
          setEditingUser(null)
        }}
        onSubmit={handleFormSubmit}
        initialValues={editingUser}
        submitLoading={isFormSubmitLoading}
        error={formError}
      />

      {/* Deactivate Confirm Modal */}
      <DeactivateConfirmModal
        isOpen={isDeactivateOpen}
        onClose={() => {
          setIsDeactivateOpen(false)
          setDeactivatingUser(null)
        }}
        onConfirm={handleDeactivateConfirm}
        userName={
          deactivatingUser ? `${deactivatingUser.firstName} ${deactivatingUser.lastName}` : ''
        }
        submitLoading={isDeactivateSubmitLoading}
        error={deactivateError}
      />
    </div>
  )
}

export default UsersPage
