import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { paymentService } from '../../services/payment.service'
import { appointmentService } from '../../services/appointment.service'
import { cabinetService } from '../../services/cabinet.service'
import type { Payment } from '../../types/payment'
import type { Appointment } from '../../types/appointment'
import type { Cabinet } from '../../types/cabinet'
import {
  CalendarDays,
  DollarSign,
  TrendingUp,
  Wallet,
  Building,
  Loader2,
  AlertCircle,
} from 'lucide-react'
import { Card, CardContent } from '../../components/ui/card'
import { Button } from '../../components/ui/button'
import { Input } from '../../components/ui/input'
import { Label } from '../../components/ui/label'
import { formatDate, formatCurrency } from '../../lib/formatters'

interface FinancialDashboardProps {
  onRegisterPaymentClick: () => void
  refreshTrigger: number
}

export const FinancialDashboard = ({ onRegisterPaymentClick, refreshTrigger }: FinancialDashboardProps) => {
  const [payments, setPayments] = useState<Payment[]>([])
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [cabinet, setCabinet] = useState<Cabinet | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Filter state
  const [datePreset, setDatePreset] = useState<'month-to-date' | 'last-30' | 'year-to-date' | 'custom'>('month-to-date')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  // Chart hover state
  const [hoveredBarIndex, setHoveredBarIndex] = useState<number | null>(null)
  const [hoveredDonutIndex, setHoveredDonutIndex] = useState<number | null>(null)

  const toLocalDateString = (dateOrStr: Date | string) => {
    const d = new Date(dateOrStr)
    const yyyy = d.getFullYear()
    const mm = String(d.getMonth() + 1).padStart(2, '0')
    const dd = String(d.getDate()).padStart(2, '0')
    return `${yyyy}-${mm}-${dd}`
  }

  // Set dates on preset change
  useEffect(() => {
    const todayStr = toLocalDateString(new Date())
    if (datePreset === 'month-to-date') {
      const now = new Date()
      const start = toLocalDateString(new Date(now.getFullYear(), now.getMonth(), 1))
      setStartDate(start)
      setEndDate(todayStr)
    } else if (datePreset === 'last-30') {
      const start = new Date()
      start.setDate(start.getDate() - 29)
      setStartDate(toLocalDateString(start))
      setEndDate(todayStr)
    } else if (datePreset === 'year-to-date') {
      const now = new Date()
      const start = toLocalDateString(new Date(now.getFullYear(), 0, 1))
      setStartDate(start)
      setEndDate(todayStr)
    }
  }, [datePreset])

  const fetchData = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const [payList, apptList, cabSettings] = await Promise.all([
        paymentService.getPayments(),
        appointmentService.getAppointments(),
        cabinetService.getCabinet(),
      ])
      setPayments(payList)
      setAppointments(apptList)
      setCabinet(cabSettings)
    } catch (err) {
      console.error(err)
      setError("Impossible de charger les données financières.")
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [refreshTrigger])

  if (isLoading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm text-muted-foreground">Chargement des données du tableau de bord...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2">
        <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
        <span>{error}</span>
      </div>
    )
  }

  // 1. Core KPIs calculations (Always relative to actual current Date)
  const now = new Date()
  const todayLocalStr = toLocalDateString(now)

  // This Week range (Monday to Sunday)
  const day = now.getDay()
  const diff = now.getDate() - day + (day === 0 ? -6 : 1)
  const monday = new Date(new Date().setDate(diff))
  const sunday = new Date(monday)
  sunday.setDate(monday.getDate() + 6)
  const thisWeekStart = toLocalDateString(monday)
  const thisWeekEnd = toLocalDateString(sunday)

  // This Month / Year prefixes
  const thisMonthPrefix = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`
  const thisYearPrefix = `${now.getFullYear()}`

  let dailyRevenue = 0
  let weeklyRevenue = 0
  let monthlyRevenue = 0
  let yearlyRevenue = 0

  payments.forEach((p) => {
    const pDate = p.paymentDate.split('T')[0]
    const amount = Number(p.amount)
    if (pDate === todayLocalStr) {
      dailyRevenue += amount
    }
    if (pDate >= thisWeekStart && pDate <= thisWeekEnd) {
      weeklyRevenue += amount
    }
    if (pDate.startsWith(thisMonthPrefix)) {
      monthlyRevenue += amount
    }
    if (pDate.startsWith(thisYearPrefix)) {
      yearlyRevenue += amount
    }
  })

  // 2. Outstanding / Reliquat Calculations (Cumulative, all time)
  const priceMap = new Map<string, number>()
  cabinet?.sessionTypes?.forEach((st) => {
    priceMap.set(st.name, Number(st.price))
  })

  const completedAppts = appointments.filter(
    (a) => a.status === 'PRESENT' || a.status === 'CONFIRMED'
  )
  const totalDuesCabinet = completedAppts.reduce((sum, appt) => {
    const price = priceMap.get(appt.sessionType) || 0
    return sum + price
  }, 0)

  const totalCollectedCabinet = payments.reduce((sum, p) => sum + Number(p.amount), 0)
  const outstandingBalanceCabinet = totalDuesCabinet - totalCollectedCabinet

  // 3. Filtered Payments for Trend / Dist / Ratio
  const filteredPayments = payments.filter((p) => {
    const pDate = p.paymentDate.split('T')[0]
    const matchStart = !startDate || pDate >= startDate
    const matchEnd = !endDate || pDate <= endDate
    return matchStart && matchEnd
  })

  const filteredTotal = filteredPayments.reduce((sum, p) => sum + Number(p.amount), 0)

  const cashTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'ESPECES')
    .reduce((sum, p) => sum + Number(p.amount), 0)

  const chequeTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'CHEQUE')
    .reduce((sum, p) => sum + Number(p.amount), 0)

  const cnamTotal = filteredPayments
    .filter((p) => p.paymentMethod === 'CNAM')
    .reduce((sum, p) => sum + Number(p.amount), 0)

  const privateTotal = cashTotal + chequeTotal

  // 4. SVG Donut Segment Calculations
  const donutSegments = [
    { label: 'Espèces', value: cashTotal, strokeColor: '#3b82f6', colorClass: 'bg-blue-500' },
    { label: 'Chèque', value: chequeTotal, strokeColor: '#f59e0b', colorClass: 'bg-amber-500' },
    { label: 'CNAM', value: cnamTotal, strokeColor: '#10b981', colorClass: 'bg-emerald-500' },
  ].filter((s) => s.value > 0)

  const donutTotal = donutSegments.reduce((sum, s) => sum + s.value, 0)

  // 5. Compiling Trend Data (Daily if diff <= 31, else Monthly)
  const getDaysArray = (startStr: string, endStr: string) => {
    const dates: string[] = []
    const curr = new Date(startStr)
    const end = new Date(endStr)
    let safety = 0
    while (curr <= end && safety < 366) {
      dates.push(toLocalDateString(curr))
      curr.setDate(curr.getDate() + 1)
      safety++
    }
    return dates
  }

  const getMonthsArray = (startStr: string, endStr: string) => {
    const months: { label: string; key: string }[] = []
    const curr = new Date(startStr)
    curr.setDate(1) // Avoid overflow
    const end = new Date(endStr)
    let safety = 0
    while (curr <= end && safety < 24) {
      months.push({
        label: curr.toLocaleDateString('fr-FR', { month: 'short', year: '2-digit' }),
        key: `${curr.getFullYear()}-${String(curr.getMonth() + 1).padStart(2, '0')}`,
      })
      curr.setMonth(curr.getMonth() + 1)
      safety++
    }
    return months
  }

  const parseNumDays = Math.ceil((new Date(endDate).getTime() - new Date(startDate).getTime()) / (1000 * 60 * 60 * 24)) + 1
  const isDaily = parseNumDays <= 31

  let trendData: { label: string; value: number }[] = []

  if (isDaily) {
    const days = getDaysArray(startDate, endDate)
    const dailyMap = new Map<string, number>()
    days.forEach((dayStr) => dailyMap.set(dayStr, 0))
    filteredPayments.forEach((p) => {
      const pDate = p.paymentDate.split('T')[0]
      if (dailyMap.has(pDate)) {
        dailyMap.set(pDate, (dailyMap.get(pDate) || 0) + Number(p.amount))
      }
    })
    trendData = days.map((dayStr) => {
      const dateObj = new Date(dayStr)
      const formattedLabel = dateObj.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short' })
      return {
        label: formattedLabel,
        value: dailyMap.get(dayStr) || 0,
      }
    })
  } else {
    const months = getMonthsArray(startDate, endDate)
    const monthlyMap = new Map<string, number>()
    months.forEach((m) => monthlyMap.set(m.key, 0))
    filteredPayments.forEach((p) => {
      const pMonthKey = p.paymentDate.split('T')[0].substring(0, 7) // YYYY-MM
      if (monthlyMap.has(pMonthKey)) {
        monthlyMap.set(pMonthKey, (monthlyMap.get(pMonthKey) || 0) + Number(p.amount))
      }
    })
    trendData = months.map((m) => ({
      label: m.label,
      value: monthlyMap.get(m.key) || 0,
    }))
  }

  const maxTrendVal = Math.max(...trendData.map((d) => d.value), 0) || 10

  // 6. Recent Payments ledger (first 5 payments)
  const recentPayments = [...payments]
    .sort((a, b) => new Date(b.paymentDate).getTime() - new Date(a.paymentDate).getTime())
    .slice(0, 5)

  return (
    <div className="space-y-6">
      {/* Date Filter & Preset Selector */}
      <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
        <CardContent className="p-4 flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-end w-full md:w-auto">
            {/* Range Presets */}
            <div className="space-y-1.5 w-full sm:w-48">
              <Label htmlFor="datePreset" className="text-xs font-semibold text-muted-foreground flex items-center gap-1">
                <CalendarDays className="h-3.5 w-3.5" />
                Période d'analyse
              </Label>
              <select
                id="datePreset"
                value={datePreset}
                onChange={(e) => setDatePreset(e.target.value as 'month-to-date' | 'last-30' | 'year-to-date' | 'custom')}
                className="flex h-9 w-full rounded-md border border-input bg-background px-3 py-1 text-xs shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="month-to-date">Ce mois</option>
                <option value="last-30">30 derniers jours</option>
                <option value="year-to-date">Cette année</option>
                <option value="custom">Personnalisé</option>
              </select>
            </div>

            {/* Custom range Pickers */}
            {datePreset === 'custom' && (
              <div className="grid grid-cols-2 gap-2 w-full sm:w-auto">
                <div className="space-y-1.5">
                  <Label htmlFor="startDate" className="text-[10px] text-muted-foreground">Début</Label>
                  <Input
                    id="startDate"
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="h-9 text-xs"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="endDate" className="text-[10px] text-muted-foreground">Fin</Label>
                  <Input
                    id="endDate"
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="h-9 text-xs"
                  />
                </div>
              </div>
            )}
          </div>

          <Button onClick={onRegisterPaymentClick} className="w-full md:w-auto shrink-0">
            Enregistrer un paiement
          </Button>
        </CardContent>
      </Card>

      {/* KPI Stats Cards */}
      <div className="grid gap-4 md:grid-cols-4 select-none">
        {/* KPI 1: Today */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm hover:shadow transition-shadow">
          <CardContent className="p-5 flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-[10px] font-bold text-muted-foreground uppercase tracking-wider">Aujourd'hui</p>
              <p className="text-2xl font-extrabold text-foreground">{formatCurrency(dailyRevenue, 'DT')}</p>
              <p className="text-[10px] text-muted-foreground">Recettes du jour</p>
            </div>
            <div className="h-10 w-10 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
              <DollarSign className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        {/* KPI 2: Week */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm hover:shadow transition-shadow">
          <CardContent className="p-5 flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-[10px] font-bold text-muted-foreground uppercase tracking-wider">Cette Semaine</p>
              <p className="text-2xl font-extrabold text-blue-600 dark:text-blue-400">{formatCurrency(weeklyRevenue, 'DT')}</p>
              <p className="text-[10px] text-muted-foreground">Du lun. au dim.</p>
            </div>
            <div className="h-10 w-10 rounded-lg bg-blue-500/10 text-blue-500 flex items-center justify-center shrink-0">
              <TrendingUp className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        {/* KPI 3: Month */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm hover:shadow transition-shadow">
          <CardContent className="p-5 flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-[10px] font-bold text-muted-foreground uppercase tracking-wider">Ce Mois</p>
              <p className="text-2xl font-extrabold text-amber-600 dark:text-amber-400">{formatCurrency(monthlyRevenue, 'DT')}</p>
              <p className="text-[10px] text-muted-foreground">Mois en cours</p>
            </div>
            <div className="h-10 w-10 rounded-lg bg-amber-500/10 text-amber-500 flex items-center justify-center shrink-0">
              <Wallet className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>

        {/* KPI 4: Year */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm hover:shadow transition-shadow">
          <CardContent className="p-5 flex items-center justify-between">
            <div className="space-y-1">
              <p className="text-[10px] font-bold text-muted-foreground uppercase tracking-wider">Cette Année</p>
              <p className="text-2xl font-extrabold text-emerald-600 dark:text-emerald-400">{formatCurrency(yearlyRevenue, 'DT')}</p>
              <p className="text-[10px] text-muted-foreground">Année en cours</p>
            </div>
            <div className="h-10 w-10 rounded-lg bg-emerald-500/10 text-emerald-500 flex items-center justify-center shrink-0">
              <Building className="h-5 w-5" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Charts & Ledger Layout Grid */}
      <div className="grid gap-6 md:grid-cols-3">
        {/* Trend Bar Chart Card (Spans 2 columns) */}
        <Card className="md:col-span-2 bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
          <CardContent className="p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">Évolution des recettes</h3>
                <p className="text-xs text-muted-foreground">Revenu total sur la période : {formatCurrency(filteredTotal, 'DT')}</p>
              </div>
            </div>

            {/* Custom Responsive SVG Bar Chart */}
            <div className="relative w-full h-[220px]">
              {trendData.length === 0 ? (
                <div className="absolute inset-0 flex items-center justify-center text-xs text-muted-foreground">
                  Aucune donnée disponible sur cette période.
                </div>
              ) : (
                <svg width="100%" height="100%" viewBox="0 0 500 200" preserveAspectRatio="none" className="overflow-visible select-none">
                  <defs>
                    <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#6366f1" />
                      <stop offset="100%" stopColor="#3b82f6" />
                    </linearGradient>
                  </defs>

                  {/* Horizontal grid lines */}
                  {[0, 0.25, 0.5, 0.75, 1].map((ratio, index) => {
                    const y = 20 + 150 * (1 - ratio)
                    const labelVal = (maxTrendVal * ratio).toFixed(0)
                    return (
                      <g key={index}>
                        <line x1="45" y1={y} x2="485" y2={y} stroke="var(--border)" strokeWidth="0.5" strokeDasharray="4 4" />
                        <text x="35" y={y + 4} textAnchor="end" className="text-[9px] fill-muted-foreground font-semibold">
                          {labelVal}
                        </text>
                      </g>
                    )
                  })}

                  {/* Render Columns */}
                  {(() => {
                    const chartWidth = 440
                    const chartHeight = 150
                    const N = trendData.length
                    const step = chartWidth / N
                    const barWidth = Math.max(3, step * 0.55)

                    return trendData.map((item, idx) => {
                      const x = 45 + idx * step + (step - barWidth) / 2
                      const ratio = item.value / maxTrendVal
                      const barHeight = ratio * chartHeight
                      const y = 20 + chartHeight - barHeight

                      const isHovered = hoveredBarIndex === idx

                      return (
                        <g
                          key={idx}
                          onMouseEnter={() => setHoveredBarIndex(idx)}
                          onMouseLeave={() => setHoveredBarIndex(null)}
                          className="cursor-pointer"
                        >
                          {/* Invisible hover area trigger */}
                          <rect
                            x={45 + idx * step}
                            y="20"
                            width={step}
                            height={chartHeight}
                            fill="transparent"
                          />
                          {/* Column Bar */}
                          <rect
                            x={x}
                            y={y}
                            width={barWidth}
                            height={Math.max(1.5, barHeight)}
                            fill={isHovered ? '#4f46e5' : 'url(#barGrad)'}
                            rx="2"
                            className="transition-all duration-300 ease-out"
                          />
                          {/* X labels - draw selectively if dates count is high */}
                          {(N <= 15 || idx % Math.ceil(N / 10) === 0) && (
                            <text
                              x={45 + idx * step + step / 2}
                              y="185"
                              textAnchor="middle"
                              className="text-[9px] fill-muted-foreground font-semibold"
                            >
                              {item.label}
                            </text>
                          )}
                        </g>
                      )
                    })
                  })()}
                </svg>
              )}

              {/* Chart Tooltip Overlay */}
              {hoveredBarIndex !== null && trendData[hoveredBarIndex] && (
                <div
                  className="absolute z-10 bg-card/95 border border-border shadow-md rounded-lg p-2.5 text-[11px] font-semibold animate-in fade-in zoom-in-95 pointer-events-none"
                  style={{
                    left: `${Math.min(
                      400,
                      Math.max(
                        50,
                        45 + (hoveredBarIndex * (440 / trendData.length)) + (440 / trendData.length) / 2 - 50
                      )
                    )}px`,
                    top: '25px',
                  }}
                >
                  <p className="text-muted-foreground">{trendData[hoveredBarIndex].label}</p>
                  <p className="font-extrabold text-indigo-600 dark:text-indigo-400 mt-0.5">
                    {formatCurrency(trendData[hoveredBarIndex].value, 'DT')}
                  </p>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Donut Chart Card */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm flex flex-col justify-between">
          <CardContent className="p-6 flex flex-col justify-between h-full">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground mb-1">
                Revenu par mode de paiement
              </h3>
              <p className="text-xs text-muted-foreground">
                Distribution sur la période sélectionnée
              </p>
            </div>

            <div className="flex flex-col items-center justify-center my-4 relative">
              {donutTotal === 0 ? (
                <div className="h-[120px] w-[120px] rounded-full border-8 border-muted flex items-center justify-center text-[10px] text-muted-foreground text-center p-2 font-semibold">
                  Aucun paiement
                </div>
              ) : (
                <div className="relative shrink-0" style={{ width: '140px', height: '140px' }}>
                  <svg width="140" height="140" viewBox="0 0 140 140" style={{ width: '140px', height: '140px' }} className="block mx-auto overflow-visible">
                    {(() => {
                      const radius = 50
                      const cx = 70
                      const cy = 70
                      const circ = 2 * Math.PI * radius
                      let offset = 0

                      return donutSegments.map((segment, idx) => {
                        const pct = segment.value / donutTotal
                        const dashLen = circ * pct
                        const dashGap = circ - dashLen
                        const rotation = offset * 360 - 90
                        offset += pct

                        const isHovered = hoveredDonutIndex === idx

                        return (
                          <circle
                            key={idx}
                            cx={cx}
                            cy={cy}
                            r={radius}
                            fill="none"
                            stroke={segment.strokeColor}
                            strokeWidth={isHovered ? 18 : 14}
                            strokeDasharray={`${dashLen} ${dashGap}`}
                            transform={`rotate(${rotation} ${cx} ${cy})`}
                            onMouseEnter={() => setHoveredDonutIndex(idx)}
                            onMouseLeave={() => setHoveredDonutIndex(null)}
                            style={{ cursor: 'pointer', transition: 'stroke-width 0.2s' }}
                          />
                        )
                      })
                    })()}
                  </svg>

                  {/* Centered Total Text */}
                  <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none select-none">
                    {hoveredDonutIndex !== null && donutSegments[hoveredDonutIndex] ? (
                      <>
                        <span className="text-[10px] font-bold text-muted-foreground uppercase tracking-wide truncate max-w-[80px]">
                          {donutSegments[hoveredDonutIndex].label}
                        </span>
                        <span className="text-xs font-black text-foreground">
                          {((donutSegments[hoveredDonutIndex].value / donutTotal) * 100).toFixed(0)}%
                        </span>
                      </>
                    ) : (
                      <>
                        <span className="text-xs font-black text-foreground">{formatCurrency(donutTotal, 'DT')}</span>
                        <span className="text-[8px] font-bold text-muted-foreground uppercase tracking-wider">Total</span>
                      </>
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Donut Legend */}
            <div className="space-y-1.5 pt-2 border-t border-border/40 text-xs">
              {donutSegments.length === 0 ? (
                <p className="text-center text-[11px] text-muted-foreground font-medium py-1">{formatCurrency(0, 'DT')} collectés</p>
              ) : (
                donutSegments.map((s, idx) => {
                  const pct = ((s.value / donutTotal) * 100).toFixed(0)
                  return (
                    <div
                      key={idx}
                      className={`flex items-center justify-between p-1 rounded transition-colors ${hoveredDonutIndex === idx ? 'bg-muted/30 font-bold' : ''
                        }`}
                      onMouseEnter={() => setHoveredDonutIndex(idx)}
                      onMouseLeave={() => setHoveredDonutIndex(null)}
                    >
                      <div className="flex items-center gap-1.5">
                        <span className={`h-2.5 w-2.5 rounded-full shrink-0 ${s.colorClass}`}></span>
                        <span className="text-muted-foreground">{s.label}</span>
                      </div>
                      <span className="font-semibold text-foreground">
                        {formatCurrency(s.value, 'DT')} ({pct}%)
                      </span>
                    </div>
                  )
                })
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* CNAM vs Private Ratio & Dues Overview Grid */}
      <div className="grid gap-6 md:grid-cols-3">
        {/* CNAM vs Private comparison */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm flex flex-col justify-between">
          <CardContent className="p-5 flex flex-col justify-between h-full space-y-4">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground mb-1">
                Répartition CNAM vs Privé
              </h3>
              <p className="text-xs text-muted-foreground">
                Part des remboursements d'assurance sur la période
              </p>
            </div>

            {/* SVG Stacked progress bar */}
            <div className="space-y-3">
              <div className="w-full h-6 rounded-full overflow-hidden bg-muted flex border border-border">
                {filteredTotal === 0 ? (
                  <div className="w-full h-full bg-slate-200 dark:bg-slate-800 transition-all"></div>
                ) : (
                  <>
                    {privateTotal > 0 && (
                      <div
                        style={{ width: `${(privateTotal / filteredTotal) * 100}%` }}
                        className="h-full bg-blue-500 hover:bg-blue-600 transition-all duration-500 ease-out"
                        title={`Privé: ${((privateTotal / filteredTotal) * 100).toFixed(1)}%`}
                      />
                    )}
                    {cnamTotal > 0 && (
                      <div
                        style={{ width: `${(cnamTotal / filteredTotal) * 100}%` }}
                        className="h-full bg-emerald-500 hover:bg-emerald-600 transition-all duration-500 ease-out"
                        title={`CNAM: ${((cnamTotal / filteredTotal) * 100).toFixed(1)}%`}
                      />
                    )}
                  </>
                )}
              </div>

              {/* Stack Legend */}
              <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-blue-500"></span>
                    <span className="font-semibold">Privé</span>
                  </div>
                  <p className="text-muted-foreground pl-4 font-semibold text-[10px]">
                    {formatCurrency(privateTotal, 'DT')}
                  </p>
                  <p className="text-muted-foreground pl-4 text-[9px]">
                    {filteredTotal > 0 ? ((privateTotal / filteredTotal) * 100).toFixed(0) : 0}% du total
                  </p>
                </div>

                <div className="space-y-0.5 border-l border-border/60 pl-3">
                  <div className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-500"></span>
                    <span className="font-semibold">CNAM</span>
                  </div>
                  <p className="text-muted-foreground pl-4 font-semibold text-[10px]">
                    {formatCurrency(cnamTotal, 'DT')}
                  </p>
                  <p className="text-muted-foreground pl-4 text-[9px]">
                    {filteredTotal > 0 ? ((cnamTotal / filteredTotal) * 100).toFixed(0) : 0}% du total
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Outstanding Situation overview */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm flex flex-col justify-between">
          <CardContent className="p-5 flex flex-col justify-between h-full space-y-4">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground mb-1">
                Situation des créances
              </h3>
              <p className="text-xs text-muted-foreground">
                Suivi global cumulé des honoraires du cabinet
              </p>
            </div>

            <div className="space-y-3 font-semibold text-xs">
              <div className="flex justify-between items-center py-1.5 border-b border-border/40">
                <span className="text-muted-foreground">Honoraires Dûs</span>
                <span className="text-foreground font-bold">{formatCurrency(totalDuesCabinet, 'DT')}</span>
              </div>
              <div className="flex justify-between items-center py-1.5 border-b border-border/40">
                <span className="text-muted-foreground">Montant Collecté</span>
                <span className="text-emerald-600 dark:text-emerald-400 font-bold">
                  {formatCurrency(totalCollectedCabinet, 'DT')}
                </span>
              </div>
              <div className="flex justify-between items-center py-1.5">
                <span className="text-muted-foreground">Solde Restant (Reliquat)</span>
                <span
                  className={`font-extrabold text-sm px-2 py-0.5 rounded ${outstandingBalanceCabinet > 0
                    ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400'
                    : 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                    }`}
                >
                  {formatCurrency(outstandingBalanceCabinet, 'DT')}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Recent payments Ledger list */}
        <Card className="bg-card/65 dark:bg-slate-900/65 border border-border shadow-sm">
          <CardContent className="p-5 flex flex-col justify-between h-full space-y-3">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-wider text-muted-foreground mb-1">
                Derniers règlements
              </h3>
              <p className="text-xs text-muted-foreground">
                Les 5 transactions les plus récentes
              </p>
            </div>

            <div className="divide-y divide-border/40 overflow-hidden font-semibold text-xs select-none">
              {recentPayments.length === 0 ? (
                <div className="py-6 text-center text-muted-foreground text-[11px] font-medium">
                  Aucun règlement enregistré.
                </div>
              ) : (
                recentPayments.map((p) => {
                  const methodLabel = p.paymentMethod === 'ESPECES' ? 'Espèces' : p.paymentMethod === 'CHEQUE' ? 'Chèque' : 'CNAM'
                  return (
                    <div key={p.id} className="py-2.5 flex items-center justify-between hover:bg-muted/15 transition-colors">
                      <div className="space-y-0.5">
                        <Link to={`/patients/${p.patientId}`} className="font-bold hover:underline text-primary">
                          {p.patient?.firstName} {p.patient?.lastName}
                        </Link>
                        <p className="text-[10px] text-muted-foreground flex items-center gap-1.5 font-medium">
                          <span>{formatDate(p.paymentDate)}</span>
                          <span className="inline-block h-1 w-1 rounded-full bg-border"></span>
                          <span>{methodLabel}</span>
                        </p>
                      </div>
                      <span className="font-extrabold text-foreground">{formatCurrency(p.amount, 'DT')}</span>
                    </div>
                  )
                })
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
