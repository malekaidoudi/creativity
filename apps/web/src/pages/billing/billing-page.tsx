import React, { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { paymentService } from '../../services/payment.service'
import { PaymentModal } from '../../components/billing/payment-modal'
import { FinancialDashboard } from './financial-dashboard'
import type { Payment } from '../../types/payment'
import { Button } from '../../components/ui/button'
import { Input } from '../../components/ui/input'
import { Select } from '../../components/ui/select'
import { Card, CardContent } from '../../components/ui/card'
import { Badge } from '../../components/ui/badge'
import {
  Plus,
  Search,
  Filter,
  Trash2,
  Edit2,
  CreditCard,
  Wallet,
  Building,
  DollarSign,
  CalendarDays,
} from 'lucide-react'
import { TableSkeleton } from '../../components/common/skeleton'
import { EmptyState } from '../../components/common/empty-state'
import { useToast } from '../../providers/toast-provider'
import { handleApiError } from '../../lib/error-handler'
import { formatDate, formatCurrency } from '../../lib/formatters'

export const BillingPage = () => {
  const { toast } = useToast()
  const [payments, setPayments] = useState<Payment[]>([])
  const [isLoading, setIsLoading] = useState(true)

  // Sub-tabs state
  const [searchParams, setSearchParams] = useSearchParams()
  const activeTab = searchParams.get('tab') === 'ledger' ? 'ledger' : 'dashboard'

  // Trigger state to coordinate updates between sub-tabs
  const [refreshTrigger, setRefreshTrigger] = useState(0)
  const triggerRefresh = () => setRefreshTrigger((prev) => prev + 1)

  // Filters state
  const [patientSearch, setPatientSearch] = useState('')
  const [selectedMethod, setSelectedMethod] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [selectedPaymentId, setSelectedPaymentId] = useState<string | null>(null)

  const fetchPayments = async () => {
    setIsLoading(true)
    try {
      const list = await paymentService.getPayments()
      setPayments(list)
    } catch (error) {
      handleApiError(error, toast)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchPayments()
  }, [refreshTrigger])

  const handleOpenCreateModal = () => {
    setSelectedPaymentId(null)
    setIsModalOpen(true)
  }

  const handleOpenEditModal = (id: string) => {
    setSelectedPaymentId(id)
    setIsModalOpen(true)
  }

  const handleDelete = async (id: string) => {
    if (!window.confirm('Êtes-vous sûr de vouloir supprimer ce règlement ?')) return
    try {
      await paymentService.deletePayment(id)
      toast.success('Règlement supprimé avec succès.')
      fetchPayments()
      triggerRefresh()
    } catch (error) {
      handleApiError(error, toast)
    }
  }

  // Filter computations (Client-side filtering for fast interactions)
  const filteredPayments = payments.filter((p) => {
    const pName = `${p.patient?.firstName || ''} ${p.patient?.lastName || ''}`.toLowerCase()
    const matchPatient = !patientSearch || pName.includes(patientSearch.toLowerCase())
    const matchMethod = !selectedMethod || p.paymentMethod === selectedMethod

    const pTime = new Date(p.paymentDate).getTime()
    const matchStart = !startDate || pTime >= new Date(`${startDate}T00:00:00`).getTime()
    const matchEnd = !endDate || pTime <= new Date(`${endDate}T23:59:59`).getTime()

    return matchPatient && matchMethod && matchStart && matchEnd
  })

  // Summary Metrics calculations
  const totalBilled = filteredPayments.reduce((sum, p) => sum + Number(p.amount), 0)
  const cashTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'ESPECES')
    .reduce((sum, p) => sum + Number(p.amount), 0)
  const chequeTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'CHEQUE')
    .reduce((sum, p) => sum + Number(p.amount), 0)
  const cnamTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'CNAM')
    .reduce((sum, p) => sum + Number(p.amount), 0)

  const getMethodBadgeClass = (method: string) => {
    switch (method) {
      case 'ESPECES':
        return 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950/45 dark:border-blue-900/60 dark:text-blue-300'
      case 'CHEQUE':
        return 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/45 dark:border-amber-900/60 dark:text-amber-300'
      case 'CNAM':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/45 dark:border-emerald-900/60 dark:text-emerald-300'
      default:
        return 'bg-slate-50 text-slate-500 border-slate-200'
    }
  }

  const getMethodLabel = (method: string) => {
    switch (method) {
      case 'ESPECES':
        return 'Espèces'
      case 'CHEQUE':
        return 'Chèque'
      case 'CNAM':
        return 'CNAM'
      default:
        return method
    }
  }

  return (
    <div className="w-full space-y-6 pb-16">
      {/* Page title */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">Facturation & Règlements</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Suivi des recettes cliniques, encaissements et remboursements CNAM du cabinet.
          </p>
        </div>
        <Button onClick={handleOpenCreateModal}>
          <Plus className="h-4 w-4 mr-2" />
          Enregistrer un paiement
        </Button>
      </div>

      {/* Sub-tabs Navigation */}
      <div className="flex border-b border-border/80 font-semibold text-xs select-none">
        <button
          onClick={() => setSearchParams({ tab: 'dashboard' })}
          className={`px-4 py-2.5 transition-all border-b-2 -mb-[2px] ${
            activeTab === 'dashboard'
              ? 'border-primary text-primary font-bold'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Tableau de Bord Financier
        </button>
        <button
          onClick={() => setSearchParams({ tab: 'ledger' })}
          className={`px-4 py-2.5 transition-all border-b-2 -mb-[2px] ${
            activeTab === 'ledger'
              ? 'border-primary text-primary font-bold'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
        >
          Journal des Règlements
        </button>
      </div>

      {activeTab === 'dashboard' ? (
        <FinancialDashboard
          onRegisterPaymentClick={handleOpenCreateModal}
          refreshTrigger={refreshTrigger}
        />
      ) : (
        <>
          {/* Dashboard Financial Summary Cards */}
          <div className="grid gap-4 md:grid-cols-4 select-none">
            {/* Card 1: Total Billed */}
            <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
              <CardContent className="p-6 flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-muted-foreground uppercase">Total Recettes</p>
                  <p className="text-2xl font-extrabold text-foreground">{formatCurrency(totalBilled, 'DT')}</p>
                </div>
                <div className="h-10 w-10 rounded-lg bg-primary/10 text-primary flex items-center justify-center">
                  <DollarSign className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            {/* Card 2: Cash receipts */}
            <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
              <CardContent className="p-6 flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-muted-foreground uppercase">Total Espèces</p>
                  <p className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">
                    {formatCurrency(cashTotal, 'DT')}
                  </p>
                </div>
                <div className="h-10 w-10 rounded-lg bg-blue-500/10 text-blue-500 flex items-center justify-center">
                  <Wallet className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            {/* Card 3: Cheque receipts */}
            <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
              <CardContent className="p-6 flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-muted-foreground uppercase">Total Chèques</p>
                  <p className="text-2xl font-extrabold text-amber-600 dark:text-amber-400">
                    {formatCurrency(chequeTotal, 'DT')}
                  </p>
                </div>
                <div className="h-10 w-10 rounded-lg bg-amber-500/10 text-amber-500 flex items-center justify-center">
                  <CreditCard className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            {/* Card 4: CNAM receipts */}
            <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
              <CardContent className="p-6 flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-xs font-semibold text-muted-foreground uppercase">Remboursement CNAM</p>
                  <p className="text-2xl font-extrabold text-emerald-600 dark:text-emerald-400">
                    {formatCurrency(cnamTotal, 'DT')}
                  </p>
                </div>
                <div className="h-10 w-10 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center">
                  <Building className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Filters Panel */}
          <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
            <CardContent className="p-4">
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 items-end">
                {/* Search Patient */}
                <div className="space-y-1.5">
                  <label htmlFor="patientSearch" className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                    <Search className="h-3.5 w-3.5" />
                    Patient
                  </label>
                  <Input
                    id="patientSearch"
                    placeholder="Rechercher par nom..."
                    value={patientSearch}
                    onChange={(e) => setPatientSearch(e.target.value)}
                    className="h-9 text-xs"
                  />
                </div>

                {/* Payment Method */}
                <div className="space-y-1.5">
                  <label htmlFor="methodFilter" className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                    <Filter className="h-3.5 w-3.5" />
                    Mode de règlement
                  </label>
                  <Select
                    id="methodFilter"
                    value={selectedMethod}
                    onChange={(e) => setSelectedMethod(e.target.value)}
                    className="h-9 text-xs"
                  >
                    <option value="">Tous les règlements</option>
                    <option value="ESPECES">Espèces</option>
                    <option value="CHEQUE">Chèque</option>
                    <option value="CNAM">CNAM</option>
                  </Select>
                </div>

                {/* Start Date */}
                <div className="space-y-1.5">
                  <label htmlFor="startDate" className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                    <CalendarDays className="h-3.5 w-3.5" />
                    Date de début
                  </label>
                  <Input
                    id="startDate"
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="h-9 text-xs"
                  />
                </div>

                {/* End Date */}
                <div className="space-y-1.5">
                  <label htmlFor="endDate" className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                    <CalendarDays className="h-3.5 w-3.5" />
                    Date de fin
                  </label>
                  <Input
                    id="endDate"
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="h-9 text-xs"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Content lists */}
          {isLoading ? (
            <TableSkeleton rows={6} cols={7} />
          ) : filteredPayments.length === 0 ? (
            <EmptyState
              icon={CreditCard}
              title="Aucun règlement enregistré"
              description="Aucun règlement ne correspond à vos filtres de recherche. Veuillez modifier vos filtres ou enregistrer un nouveau règlement."
            />
          ) : (
            <div className="border border-border bg-card/45 dark:bg-slate-950/45 backdrop-blur-md rounded-2xl shadow-lg p-6 overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm select-none">
                <thead>
                  <tr className="border-b border-border/60 text-muted-foreground text-xs font-bold uppercase">
                    <th className="pb-3">Date</th>
                    <th className="pb-3">Patient</th>
                    <th className="pb-3">Mode</th>
                    <th className="pb-3">Séance associée</th>
                    <th className="pb-3">Notes</th>
                    <th className="pb-3 text-right">Montant</th>
                    <th className="pb-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/40 font-medium">
                  {filteredPayments.map((p) => (
                    <tr key={p.id} className="hover:bg-muted/15 transition-colors">
                      <td className="py-3.5">{formatDate(p.paymentDate)}</td>
                      <td className="py-3.5 font-bold text-foreground">
                        <Link to={`/patients/${p.patientId}`} className="hover:underline text-primary">
                          {p.patient?.firstName} {p.patient?.lastName}
                        </Link>
                      </td>
                      <td className="py-3.5">
                        <Badge variant="outline" className={getMethodBadgeClass(p.paymentMethod)}>
                          {getMethodLabel(p.paymentMethod)}
                        </Badge>
                        {p.isCnam && p.cnamReference && (
                          <span className="block text-[10px] text-muted-foreground mt-0.5">
                            Ref: {p.cnamReference}
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 text-xs text-muted-foreground">
                        {p.appointment ? (
                          <Link
                            to={`/appointments/${p.appointmentId}`}
                            className="hover:underline text-foreground"
                          >
                            {p.appointment.sessionType} ({formatDate(p.appointment.startTime)})
                          </Link>
                        ) : (
                          'Paiement libre'
                        )}
                      </td>
                      <td className="py-3.5 text-xs text-muted-foreground truncate max-w-[200px]" title={p.notes || ''}>
                        {p.notes || '—'}
                      </td>
                      <td className="py-3.5 text-right font-extrabold text-foreground">
                        {formatCurrency(p.amount, 'DT')}
                      </td>
                      <td className="py-3.5 text-right">
                        <div className="flex justify-end gap-1.5">
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleOpenEditModal(p.id)}
                            className="h-8 w-8 text-muted-foreground hover:text-foreground"
                            aria-label="Modifier le règlement"
                          >
                            <Edit2 className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => handleDelete(p.id)}
                            className="h-8 w-8 text-muted-foreground hover:text-destructive hover:bg-destructive/10"
                            aria-label="Supprimer le règlement"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      <PaymentModal
        isOpen={isModalOpen}
        onClose={() => {
          setIsModalOpen(false)
          setSelectedPaymentId(null)
        }}
        onSuccess={() => {
          fetchPayments()
          triggerRefresh()
        }}
        paymentId={selectedPaymentId}
      />
    </div>
  )
}

export default BillingPage
