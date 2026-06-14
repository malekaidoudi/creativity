import React, { useState, useEffect } from 'react'
import { useAuth } from '../../providers/auth-provider'
import { userService } from '../../services/user.service'
import { appointmentService } from '../../services/appointment.service'
import { AppointmentModal } from '../../components/calendar/appointment-modal'
import { CardPopover } from '../../components/calendar/card-popover'
import { PaymentModal } from '../../components/billing/payment-modal'
import type { Appointment, AppointmentStatus } from '../../types/appointment'
import type { User } from '../../types/auth'
import { Button } from '../../components/ui/button'
import { Select } from '../../components/ui/select'
import {
  ChevronLeft,
  ChevronRight,
  Plus,
  Loader2,
  CalendarDays,
  CalendarRange,
  Users,
  RefreshCw,
  AlertCircle,
} from 'lucide-react'
import { cn } from '../../lib/utils'
import {
  startOfWeek,
  endOfWeek,
  eachDayOfInterval,
  addWeeks,
  subWeeks,
  addMonths,
  subMonths,
  isSameDay,
  isToday,
  startOfMonth,
  endOfMonth,
  addDays,
} from 'date-fns'

const FRENCH_DAYS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi']
const FRENCH_DAYS_FULL = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi']
const FRENCH_MONTHS = [
  'Janvier',
  'Février',
  'Mars',
  'Avril',
  'Mai',
  'Juin',
  'Juillet',
  'Août',
  'Septembre',
  'Octobre',
  'Novembre',
  'Décembre',
]

const START_HOUR = 8
const END_HOUR = 19
const TOTAL_HOURS = END_HOUR - START_HOUR // 11 hours
const SLOT_HEIGHT = 30 // 30 minutes = 30px

const timeStringToMinutes = (timeStr: string) => {
  const [h, m] = timeStr.split(':').map(Number)
  return h * 60 + m
}

export const CalendarPage = () => {
  const { user: currentUser } = useAuth()

  // View settings
  const [viewMode, setViewMode] = useState<'week' | 'month'>('week')
  const [currentDate, setCurrentDate] = useState<Date>(new Date())

  // Filters
  const [practitioners, setPractitioners] = useState<User[]>([])
  const [selectedPracId, setSelectedPracId] = useState<string>('')

  // Data fetching
  const [appointments, setAppointments] = useState<Appointment[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [fetchError, setFetchError] = useState<string | null>(null)

  // Modal states
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [targetApptId, setTargetApptId] = useState<string | null>(null)
  const [targetDateStr, setTargetDateStr] = useState<string | null>(null)
  const [targetTimeStr, setTargetTimeStr] = useState<string | null>(null)

  // Popover States
  const [popoverOpen, setPopoverOpen] = useState(false)
  const [popoverAppt, setPopoverAppt] = useState<Appointment | null>(null)
  const [popoverAnchorRect, setPopoverAnchorRect] = useState<DOMRect | null>(null)
  const [popoverActionLoading, setPopoverActionLoading] = useState(false)

  // Drag and Drop States
  const [draggedAppt, setDraggedAppt] = useState<Appointment | null>(null)
  const [dragOverSlot, setDragOverSlot] = useState<{ dateStr: string; timeStr: string } | null>(null)
  const [undoState, setUndoState] = useState<{ apptId: string; oldStartTime: string; oldEndTime: string } | null>(null)
  const [undoMessage, setUndoMessage] = useState<string | null>(null)

  // Quick Payment States
  const [isPaymentModalOpen, setIsPaymentModalOpen] = useState(false)
  const [paymentPrefillPatientId, setPaymentPrefillPatientId] = useState<string | null>(null)
  const [paymentPrefillApptId, setPaymentPrefillApptId] = useState<string | null>(null)
  const [successToast, setSuccessToast] = useState<string | null>(null)

  const handleRecordPaymentFromPopover = (appt: Appointment) => {
    setPaymentPrefillPatientId(appt.patientId)
    setPaymentPrefillApptId(appt.id)
    setIsPaymentModalOpen(true)
  }

  // Fetch practitioners options list
  useEffect(() => {
    userService
      .getUsers()
      .then((users) => {
        const prats = users.filter((u) => u.role === 'PRATICIEN' && u.isActive)
        setPractitioners(prats)
        if (currentUser?.role === 'PRATICIEN') {
          setSelectedPracId(currentUser.id)
        } else if (prats.length > 0) {
          setSelectedPracId(prats[0].id)
        }
      })
      .catch(() => { })
  }, [currentUser])

  // Fetch appointments matched to calendar date bounds
  const fetchAppointments = async () => {
    setIsLoading(true)
    setFetchError(null)
    try {
      let startDate: string
      let endDate: string

      if (viewMode === 'week') {
        const start = startOfWeek(currentDate, { weekStartsOn: 1 })
        const end = endOfWeek(currentDate, { weekStartsOn: 1 })
        startDate = start.toISOString()
        endDate = end.toISOString()
      } else {
        const start = startOfWeek(startOfMonth(currentDate), { weekStartsOn: 1 })
        const end = endOfWeek(endOfMonth(currentDate), { weekStartsOn: 1 })
        startDate = start.toISOString()
        endDate = end.toISOString()
      }

      const list = await appointmentService.getAppointments({
        startDate,
        endDate,
        practitionerId: selectedPracId || undefined,
      })
      setAppointments(list)
    } catch {
      setFetchError('Impossible de charger l\'agenda.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    fetchAppointments()
  }, [viewMode, currentDate, selectedPracId])

  // Navigation handlers
  const handlePrev = () => {
    if (viewMode === 'week') {
      setCurrentDate((d) => subWeeks(d, 1))
    } else {
      setCurrentDate((d) => subMonths(d, 1))
    }
  }

  const handleNext = () => {
    if (viewMode === 'week') {
      setCurrentDate((d) => addWeeks(d, 1))
    } else {
      setCurrentDate((d) => addMonths(d, 1))
    }
  }

  const handleToday = () => {
    setCurrentDate(new Date())
  }

  // Scheduling trigger handlers
  const handleOpenCreateModal = (dateStr: string, timeStr?: string) => {
    setTargetApptId(null)
    setTargetDateStr(dateStr)
    setTargetTimeStr(timeStr || '09:00')
    setIsModalOpen(true)
  }

  const handleOpenEditModal = (id: string) => {
    setTargetApptId(id)
    setTargetDateStr(null)
    setTargetTimeStr(null)
    setIsModalOpen(true)
  }

  const handleOpenPopover = (appt: Appointment, event: React.MouseEvent) => {
    event.stopPropagation()
    setPopoverAppt(appt)
    setPopoverAnchorRect(event.currentTarget.getBoundingClientRect())
    setPopoverOpen(true)
  }

  const handlePopoverStatusChange = async (status: AppointmentStatus) => {
    if (!popoverAppt) return
    setPopoverActionLoading(true)
    try {
      await appointmentService.updateAppointment(popoverAppt.id, { status })
      fetchAppointments()
    } catch {
      alert('Erreur lors de la mise à jour du statut.')
    } finally {
      setPopoverActionLoading(false)
      setPopoverOpen(false)
    }
  }

  // Drag and Drop Event Handlers
  const handleDragStart = (e: React.DragEvent, appt: Appointment) => {
    if (appt.status === 'PRESENT' || appt.status === 'CANCELLED' || appt.status === 'ABSENT') {
      e.preventDefault()
      return
    }
    setDraggedAppt(appt)
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', appt.id)
  }

  const handleDragEnd = () => {
    setDraggedAppt(null)
    setDragOverSlot(null)
  }

  const handleDragOverSlot = (e: React.DragEvent, dateStr: string, timeStr: string) => {
    e.preventDefault()
    if (!dragOverSlot || dragOverSlot.dateStr !== dateStr || dragOverSlot.timeStr !== timeStr) {
      setDragOverSlot({ dateStr, timeStr })
    }
  }

  const handleDropOnSlot = async (e: React.DragEvent, targetDateStr: string, targetTimeStr: string) => {
    e.preventDefault()
    if (!draggedAppt) return

    const apptId = draggedAppt.id
    const oldStartTime = draggedAppt.startTime
    const oldEndTime = draggedAppt.endTime

    // Calculate duration in minutes
    const durationMin =
      (new Date(oldEndTime).getTime() - new Date(oldStartTime).getTime()) / (1000 * 60)

    // Construct target start and end datetime
    const startDateTimeStr = `${targetDateStr}T${targetTimeStr}:00`

    const [sh, sm] = targetTimeStr.split(':').map(Number)
    const totalMin = sh * 60 + sm + durationMin
    const eh = String(Math.floor(totalMin / 60) % 24).padStart(2, '0')
    const em = String(totalMin % 60).padStart(2, '0')
    const targetEndTimeStr = `${eh}:${em}`
    const endDateTimeStr = `${targetDateStr}T${targetEndTimeStr}:00`

    const startTimeIso = new Date(startDateTimeStr).toISOString()
    const endTimeIso = new Date(endDateTimeStr).toISOString()

    // Prevent redundant updates if slot is unchanged
    if (new Date(oldStartTime).getTime() === new Date(startDateTimeStr).getTime()) {
      setDraggedAppt(null)
      setDragOverSlot(null)
      return
    }

    setFetchError(null)
    setUndoMessage(null)

    try {
      setUndoState({ apptId, oldStartTime, oldEndTime })

      await appointmentService.updateAppointment(apptId, {
        startTime: startTimeIso,
        endTime: endTimeIso,
      })

      setUndoMessage(`Rendez-vous de ${draggedAppt.patient?.firstName} ${draggedAppt.patient?.lastName} déplacé avec succès.`)

      // Auto-clear undo toast after 8 seconds
      setTimeout(() => {
        setUndoMessage((prev) => {
          if (prev?.includes(draggedAppt.patient?.lastName || '')) {
            setUndoState(null)
            return null
          }
          return prev
        })
      }, 8000)

      fetchAppointments()
    } catch (err) {
      const errorObj = err as { response?: { data?: { error?: { message?: string } } } }
      setFetchError(
        errorObj.response?.data?.error?.message ||
        'Impossible de déplacer le rendez-vous. Vérifiez la disponibilité et les horaires.',
      )
      setUndoState(null)
    } finally {
      setDraggedAppt(null)
      setDragOverSlot(null)
    }
  }

  const handleUndoReschedule = async () => {
    if (!undoState) return
    const { apptId, oldStartTime, oldEndTime } = undoState
    setFetchError(null)
    try {
      await appointmentService.updateAppointment(apptId, {
        startTime: oldStartTime,
        endTime: oldEndTime,
      })
      fetchAppointments()
    } catch {
      setFetchError('Impossible d\'annuler le déplacement.')
    } finally {
      setUndoState(null)
      setUndoMessage(null)
    }
  }

  // Gettings status theme styling classes
  const getStatusClasses = (status: string) => {
    switch (status) {
      case 'SCHEDULED':
        return 'bg-blue-50/80 border-blue-200 text-blue-700 hover:bg-blue-100/90 dark:bg-blue-950/45 dark:border-blue-900/60 dark:text-blue-300 dark:hover:bg-blue-950/70'
      case 'CONFIRMED':
        return 'bg-emerald-50/80 border-emerald-200 text-emerald-700 hover:bg-emerald-100/90 dark:bg-emerald-950/45 dark:border-emerald-900/60 dark:text-emerald-300 dark:hover:bg-emerald-950/70'
      case 'WAITING':
        return 'bg-amber-50/80 border-amber-200 text-amber-700 hover:bg-amber-100/90 dark:bg-amber-950/45 dark:border-amber-900/60 dark:text-amber-300 dark:hover:bg-amber-950/70'
      case 'PRESENT':
        return 'bg-teal-50/80 border-teal-200 text-teal-700 hover:bg-teal-100/90 dark:bg-teal-950/45 dark:border-teal-900/60 dark:text-teal-300 dark:hover:bg-teal-950/70'
      case 'ABSENT':
        return 'bg-rose-50/80 border-rose-200 text-rose-700 hover:bg-rose-100/90 dark:bg-rose-950/45 dark:border-rose-900/60 dark:text-rose-300 dark:hover:bg-rose-950/70'
      case 'CANCELLED':
      default:
        return 'bg-slate-50/80 border-slate-200 text-slate-500 line-through hover:bg-slate-100/90 dark:bg-slate-900/45 dark:border-slate-800 dark:text-slate-400 dark:hover:bg-slate-900/70'
    }
  }

  // Format month name in French
  const getHeaderDateLabel = () => {
    const month = FRENCH_MONTHS[currentDate.getMonth()]
    const year = currentDate.getFullYear()
    if (viewMode === 'month') {
      return `${month} ${year}`
    } else {
      const start = startOfWeek(currentDate, { weekStartsOn: 1 })
      const end = addDays(start, 5) // Mon-Sat
      const startDay = start.getDate()
      const endDay = end.getDate()
      const startMonth = FRENCH_MONTHS[start.getMonth()].substring(0, 4)
      const endMonth = FRENCH_MONTHS[end.getMonth()].substring(0, 4)
      return `${startDay} ${startMonth} - ${endDay} ${endMonth} ${year}`
    }
  }

  // Render Week Grid Column Helper
  const renderWeekView = () => {
    const start = startOfWeek(currentDate, { weekStartsOn: 1 })
    const days = Array.from({ length: 6 }).map((_, i) => addDays(start, i)) // Mon-Sat

    const slotTimes = Array.from({ length: TOTAL_HOURS * 2 }).map((_, i) => {
      const hour = START_HOUR + Math.floor(i / 2)
      const min = i % 2 === 0 ? '00' : '30'
      return `${String(hour).padStart(2, '0')}:${min}`
    })

    return (
      <div className="flex border border-border bg-card/45 dark:bg-slate-950/45 backdrop-blur-md rounded-2xl shadow-lg p-6 pl-14 select-none overflow-x-auto min-w-[768px]">
        {/* Hour markers Gutter */}
        <div className="relative w-0" style={{ height: `${TOTAL_HOURS * 60}px` }}>
          {Array.from({ length: TOTAL_HOURS + 1 }).map((_, i) => (
            <span
              key={i}
              className="absolute -left-12 text-[10px] font-semibold text-muted-foreground"
              style={{ top: `${i * 60 - 6}px` }}
            >
              {String(START_HOUR + i).padStart(2, '0')}:00
            </span>
          ))}
        </div>

        {/* Day Columns */}
        <div className="grid grid-cols-6 flex-1 gap-2 relative">
          {days.map((day) => {
            const dateStr = day.toISOString().split('T')[0]
            const isDayToday = isToday(day)

            // Filtering appointments matching this day
            const dayAppts = appointments.filter((appt) =>
              isSameDay(new Date(appt.startTime), day),
            )

            return (
              <div key={dateStr} className="flex flex-col flex-1 min-w-[100px]">
                {/* Column Header */}
                <div
                  className={cn(
                    'text-center pb-3 border-b border-border/50 mb-2 flex flex-col items-center justify-center',
                    isDayToday && 'text-primary',
                  )}
                >
                  <span className="text-xs font-semibold text-muted-foreground uppercase">
                    {FRENCH_DAYS[day.getDay() === 0 ? 6 : day.getDay() - 1].substring(0, 3)}
                  </span>
                  <span
                    className={cn(
                      'text-lg font-extrabold h-8 w-8 flex items-center justify-center rounded-full mt-0.5',
                      isDayToday && 'bg-primary text-primary-foreground shadow-sm',
                    )}
                  >
                    {day.getDate()}
                  </span>
                </div>

                {/* Column Timeline Container */}
                <div
                  className="relative rounded-xl border border-dashed border-border/30 bg-muted/5 flex-1 relative overflow-hidden"
                  style={{ height: `${TOTAL_HOURS * 60}px` }}
                  onDragLeave={() => setDragOverSlot(null)}
                >
                  {/* Grid Lines for Hours */}
                  {Array.from({ length: TOTAL_HOURS }).map((_, i) => (
                    <div
                      key={i}
                      className="absolute left-0 right-0 border-b border-border/20 pointer-events-none"
                      style={{ top: `${(i + 1) * 60}px` }}
                    />
                  ))}

                  {/* Clickable Empty Slot Areas / Drop Targets */}
                  {slotTimes.map((time, idx) => (
                    <button
                      key={time}
                      type="button"
                      onClick={() => handleOpenCreateModal(dateStr, time)}
                      onDragOver={(e) => handleDragOverSlot(e, dateStr, time)}
                      onDrop={(e) => handleDropOnSlot(e, dateStr, time)}
                      className="absolute left-0 right-0 hover:bg-primary/5 dark:hover:bg-primary/10 border-b border-border/5 transition-all text-left outline-none"
                      style={{
                        top: `${idx * SLOT_HEIGHT}px`,
                        height: `${SLOT_HEIGHT}px`,
                      }}
                      aria-label={`Créer rendez-vous à ${time}`}
                    />
                  ))}

                  {/* Dynamic Drag Ghost Preview */}
                  {draggedAppt && dragOverSlot && dragOverSlot.dateStr === dateStr && (
                    (() => {
                      const durationMin = (new Date(draggedAppt.endTime).getTime() - new Date(draggedAppt.startTime).getTime()) / (1000 * 60)
                      const startMin = timeStringToMinutes(dragOverSlot.timeStr)
                      const topPx = (startMin - START_HOUR * 60) * (60 / 60)
                      const heightPx = durationMin * (60 / 60)

                      if (topPx < 0 || topPx >= TOTAL_HOURS * 60) return null

                      return (
                        <div
                          className="absolute left-1 right-1 rounded-lg border-2 border-dashed border-primary/50 bg-primary/15 pointer-events-none z-20 flex flex-col justify-between p-2 text-xs text-primary/80 animate-pulse shadow-md"
                          style={{
                            top: `${topPx + 2}px`,
                            height: `${heightPx - 4}px`,
                          }}
                        >
                          <div className="flex flex-col min-w-0">
                            <span className="font-extrabold truncate">
                              {draggedAppt.patient?.firstName} {draggedAppt.patient?.lastName}
                            </span>
                            <span className="text-[10px] font-semibold opacity-90 truncate">
                              {draggedAppt.sessionType} (Déplacer)
                            </span>
                          </div>
                          <span className="text-[9px] font-mono tracking-tight self-end font-extrabold opacity-95 bg-primary/25 px-1 rounded">
                            {dragOverSlot.timeStr}
                          </span>
                        </div>
                      )
                    })()
                  )}

                  {/* Appointment Cards */}
                  {dayAppts.map((appt) => {
                    const startLocal = new Date(appt.startTime)
                    const endLocal = new Date(appt.endTime)

                    const startMin = startLocal.getHours() * 60 + startLocal.getMinutes()
                    const endMin = endLocal.getHours() * 60 + endLocal.getMinutes()

                    const topPx = (startMin - START_HOUR * 60) * (60 / 60)
                    const duration = endMin - startMin
                    const heightPx = duration * (60 / 60)

                    // Skip drawing cards landing outside views bounds
                    if (topPx < 0 || topPx >= TOTAL_HOURS * 60) return null

                    const isDraggable = appt.status === 'SCHEDULED' || appt.status === 'CONFIRMED' || appt.status === 'WAITING'
                    const isDragging = draggedAppt?.id === appt.id

                    return (
                      <div
                        key={appt.id}
                        onClick={(e) => handleOpenPopover(appt, e)}
                        draggable={isDraggable}
                        onDragStart={(e) => handleDragStart(e, appt)}
                        onDragEnd={handleDragEnd}
                        className={cn(
                          'absolute left-1 right-1 rounded-lg border p-2 text-xs flex flex-col justify-between overflow-hidden shadow-sm transition-all duration-300 z-10',
                          getStatusClasses(appt.status),
                          isDraggable ? 'cursor-grab active:cursor-grabbing' : 'cursor-pointer',
                          isDragging && 'opacity-40 border-2 border-dashed border-primary/50'
                        )}
                        style={{
                          top: `${topPx + 2}px`,
                          height: `${heightPx - 4}px`,
                        }}
                      >
                        <div className="flex flex-col min-w-0">
                          <span className="font-extrabold truncate flex items-center gap-1">
                            {appt.patient?.firstName} {appt.patient?.lastName}
                            {appt.recurrenceGroupId && <RefreshCw className="h-2.5 w-2.5 shrink-0 text-foreground/70" />}
                          </span>
                          <span className="text-[10px] font-semibold opacity-95 truncate">
                            {appt.sessionType}
                          </span>
                        </div>
                        <span className="text-[9px] font-mono tracking-tight self-end opacity-90">
                          {String(startLocal.getHours()).padStart(2, '0')}:
                          {String(startLocal.getMinutes()).padStart(2, '0')}
                        </span>
                      </div>
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  // Render Month grid view
  const renderMonthView = () => {
    const start = startOfWeek(startOfMonth(currentDate), { weekStartsOn: 1 })
    const end = endOfWeek(endOfMonth(currentDate), { weekStartsOn: 1 })
    const days = eachDayOfInterval({ start, end })

    return (
      <div className="border border-border bg-card/45 dark:bg-slate-950/45 backdrop-blur-md rounded-2xl shadow-lg p-6 select-none">
        {/* French GDay Columns Header */}
        <div className="grid grid-cols-7 gap-2 text-center text-xs font-bold text-muted-foreground uppercase border-b border-border/50 pb-3 mb-2">
          {FRENCH_DAYS_FULL.map((d) => (
            <div key={d}>{d.substring(0, 3)}</div>
          ))}
        </div>

        {/* Day Cells Grid */}
        <div className="grid grid-cols-7 gap-2">
          {days.map((day) => {
            const dateStr = day.toISOString().split('T')[0]
            const isCurrentMonth = day.getMonth() === currentDate.getMonth()
            const isDayToday = isToday(day)

            const dayAppts = appointments.filter((appt) =>
              isSameDay(new Date(appt.startTime), day),
            )

            return (
              <div
                key={dateStr}
                onClick={() => handleOpenCreateModal(dateStr)}
                className={cn(
                  'min-h-[100px] border border-border/50 rounded-xl p-2 flex flex-col justify-between hover:border-primary/30 dark:hover:border-primary/20 hover:bg-muted/10 cursor-pointer transition-all duration-300',
                  !isCurrentMonth && 'opacity-30 bg-muted/5 hover:opacity-50',
                  isDayToday && 'ring-1 ring-primary/45 border-primary/35 bg-primary/5',
                )}
              >
                {/* Cell date header */}
                <div className="flex justify-between items-start">
                  <span
                    className={cn(
                      'text-xs font-bold h-6 w-6 flex items-center justify-center rounded-full',
                      isDayToday && 'bg-primary text-primary-foreground shadow-sm',
                    )}
                  >
                    {day.getDate()}
                  </span>
                  {dayAppts.length > 0 && (
                    <span className="text-[9px] font-semibold text-muted-foreground px-1 bg-muted rounded">
                      {dayAppts.length}
                    </span>
                  )}
                </div>

                {/* Mini appts lists */}
                <div className="mt-2 space-y-1 overflow-y-auto max-h-[64px] flex-1">
                  {dayAppts.slice(0, 2).map((appt) => {
                    const startLocal = new Date(appt.startTime)
                    return (
                      <div
                        key={appt.id}
                        onClick={(e) => handleOpenPopover(appt, e)}
                        className={cn(
                          'text-[9px] font-extrabold px-1.5 py-0.5 rounded border truncate transition-all hover:scale-[1.02] flex items-center justify-between gap-1',
                          getStatusClasses(appt.status),
                        )}
                      >
                        <span className="truncate">
                          {String(startLocal.getHours()).padStart(2, '0')}:
                          {String(startLocal.getMinutes()).padStart(2, '0')}{' '}
                          {appt.patient?.lastName}
                        </span>
                        {appt.recurrenceGroupId && <RefreshCw className="h-2.5 w-2.5 shrink-0 text-foreground/60" />}
                      </div>
                    )
                  })}
                  {dayAppts.length > 2 && (
                    <div className="text-[8px] font-bold text-muted-foreground pl-1">
                      + {dayAppts.length - 2} autres
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  return (
    <div className="w-full space-y-6">
      <div className="w-full">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight">Agenda & Rendez-vous</h1>
            <p className="text-sm text-muted-foreground mt-1">
              Planification et suivi des séances cliniques individuelles et collectives.
            </p>
          </div>
          <Button onClick={() => handleOpenCreateModal(new Date().toISOString().split('T')[0])}>
            <Plus className="h-4 w-4 mr-2" />
            Nouveau rendez-vous
          </Button>
        </div>

        {fetchError && (
          <div className="rounded-lg bg-destructive/10 border border-destructive/20 p-4 text-destructive text-sm flex items-start gap-2 mb-6">
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
            <span>{fetchError}</span>
          </div>
        )}

        {/* Filters and Nav controls */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-center mb-6">
          {/* Practitioner filter */}
          <div className="col-span-1 md:col-span-4">
            <div className="relative flex items-center bg-card/65 border border-border rounded-xl px-3 h-10 shadow-sm backdrop-blur">
              <Users className="h-4 w-4 text-muted-foreground mr-2 shrink-0" />
              <Select
                value={selectedPracId}
                onChange={(e) => setSelectedPracId(e.target.value)}
                className="border-none bg-transparent shadow-none hover:bg-transparent focus:ring-0 h-full p-0 flex-1 bg-[url('data:image/svg+xml;charset=UTF-8,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%2224%22%20height%3D%2224%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%236b7280%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpolyline%20points%3D%226%209%2012%2015%2018%209%22%3E%3C%2Fpolyline%3E%3C%2Fsvg%3E')] bg-[length:1rem_1rem] bg-[right_0.5rem_center] bg-no-repeat pr-7"
              >
                <option value="">Tous les praticiens</option>
                {practitioners.map((p) => (
                  <option key={p.id} value={p.id}>
                    Pr. {p.firstName} {p.lastName}
                  </option>
                ))}
              </Select>
            </div>
          </div>

          {/* Nav date indicators */}
          <div className="col-span-1 md:col-span-5 flex items-center justify-center gap-3">
            <Button variant="outline" size="icon" className="h-9 w-9 shrink-0" onClick={handlePrev}>
              <ChevronLeft className="h-4.5 w-4.5" />
            </Button>
            <span className="text-sm font-extrabold text-center min-w-[140px]">
              {getHeaderDateLabel()}
            </span>
            <Button variant="outline" size="icon" className="h-9 w-9 shrink-0" onClick={handleNext}>
              <ChevronRight className="h-4.5 w-4.5" />
            </Button>
            <Button variant="ghost" size="sm" className="text-xs font-semibold shrink-0" onClick={handleToday}>
              Aujourd'hui
            </Button>
          </div>

          {/* Toggle Tab Buttons */}
          <div className="col-span-1 md:col-span-3 flex justify-end">
            <div className="flex bg-muted/65 p-1 rounded-xl border border-border backdrop-blur shadow-sm select-none">
              <Button
                variant={viewMode === 'week' ? 'secondary' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('week')}
                className="h-8 text-xs font-bold rounded-lg"
              >
                <CalendarRange className="h-3.5 w-3.5 mr-1.5" />
                Semaine
              </Button>
              <Button
                variant={viewMode === 'month' ? 'secondary' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('month')}
                className="h-8 text-xs font-bold rounded-lg"
              >
                <CalendarDays className="h-3.5 w-3.5 mr-1.5" />
                Mois
              </Button>
            </div>
          </div>
        </div>

        {/* Core Calendar Render Container */}
        {isLoading ? (
          <div className="py-32 flex flex-col items-center justify-center gap-3">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Chargement du calendrier...</p>
          </div>
        ) : viewMode === 'week' ? (
          renderWeekView()
        ) : (
          renderMonthView()
        )}
      </div>

      <AppointmentModal
        isOpen={isModalOpen}
        onClose={() => {
          setIsModalOpen(false)
          setTargetApptId(null)
          setTargetDateStr(null)
          setTargetTimeStr(null)
        }}
        onSuccess={fetchAppointments}
        appointmentId={targetApptId}
        selectedDate={targetDateStr}
        selectedTime={targetTimeStr}
        selectedPractitionerId={selectedPracId}
      />

      {popoverAppt && (
        <CardPopover
          isOpen={popoverOpen}
          onClose={() => setPopoverOpen(false)}
          appointment={popoverAppt}
          anchorRect={popoverAnchorRect}
          onStatusChange={handlePopoverStatusChange}
          onEdit={() => handleOpenEditModal(popoverAppt.id)}
          onRecordPayment={handleRecordPaymentFromPopover}
          actionLoading={popoverActionLoading}
        />
      )}

      {/* Undo Reschedule Toast */}
      {undoMessage && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-3 bg-slate-900 border border-slate-800 text-white rounded-xl px-4 py-3 shadow-2xl animate-in fade-in slide-in-from-bottom-5 duration-300">
          <div className="text-xs font-semibold pr-2">{undoMessage}</div>
          <Button
            size="sm"
            onClick={handleUndoReschedule}
            className="h-7 bg-primary hover:bg-primary/90 text-primary-foreground font-bold px-3 py-1 rounded-lg transition-all text-xs"
          >
            Annuler
          </Button>
          <button
            onClick={() => setUndoMessage(null)}
            className="text-white/60 hover:text-white text-xs font-bold px-1"
          >
            ✕
          </button>
        </div>
      )}

      {/* Payment Success Toast */}
      {successToast && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-3 bg-slate-900 border border-slate-800 text-white rounded-xl px-4 py-3 shadow-2xl animate-in fade-in slide-in-from-bottom-5 duration-300">
          <div className="text-xs font-semibold pr-2 text-emerald-400">{successToast}</div>
          <button
            onClick={() => setSuccessToast(null)}
            className="text-white/60 hover:text-white text-xs font-bold px-1"
          >
            ✕
          </button>
        </div>
      )}

      <PaymentModal
        isOpen={isPaymentModalOpen}
        onClose={() => {
          setIsPaymentModalOpen(false)
          setPaymentPrefillPatientId(null)
          setPaymentPrefillApptId(null)
        }}
        onSuccess={() => {
          setSuccessToast("Règlement enregistré avec succès !")
          setTimeout(() => setSuccessToast(null), 5000)
          fetchAppointments()
        }}
        patientId={paymentPrefillPatientId}
        appointmentId={paymentPrefillApptId}
      />
    </div>
  )
}

export default CalendarPage
