import React from 'react'
import { X, Inbox, AlertTriangle } from 'lucide-react'

export const StatCard: React.FC<{
  title: string
  value: string | number
  subtitle?: string
  icon: React.ReactNode
  accent?: 'blue' | 'emerald' | 'amber' | 'rose' | 'indigo'
}> = ({ title, value, subtitle, icon, accent = 'blue' }) => {
  const accentMap = {
    blue: 'bg-brand-50 text-brand-700 dark:bg-brand-950/60 dark:text-brand-300',
    emerald: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300',
    amber: 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300',
    rose: 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300',
    indigo: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300',
  }
  return (
    <div className="card p-5 flex items-start justify-between gap-4 hover:shadow-md transition-shadow">
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {title}
        </p>
        <p className="mt-2 text-2xl font-bold text-slate-900 dark:text-white truncate">{value}</p>
        {subtitle && (
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 truncate">{subtitle}</p>
        )}
      </div>
      <div className={`p-3 rounded-xl shrink-0 ${accentMap[accent]}`}>{icon}</div>
    </div>
  )
}

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const styles: Record<string, { cls: string; label: string }> = {
    ACTIVE: { cls: 'bg-brand-100 text-brand-800 dark:bg-brand-900/50 dark:text-brand-200', label: 'Đang gửi' },
    COMPLETED: { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200', label: 'Hoàn tất' },
    CANCELLED: { cls: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300', label: 'Đã hủy' },
    PAID: { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200', label: 'Đã thanh toán' },
    UNPAID: { cls: 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200', label: 'Chưa thanh toán' },
    WAIVED: { cls: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/50 dark:text-indigo-200', label: 'Miễn phí' },
    AVAILABLE: { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200', label: 'Còn trống' },
    OCCUPIED: { cls: 'bg-rose-100 text-rose-800 dark:bg-rose-900/50 dark:text-rose-200', label: 'Đang sử dụng' },
    RESERVED: { cls: 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200', label: 'Đã đặt' },
    MAINTENANCE: { cls: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300', label: 'Bảo trì' },
    SUCCESS: { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200', label: 'Thành công' },
    LOW_CONFIDENCE: { cls: 'bg-amber-100 text-amber-800 dark:bg-amber-900/50 dark:text-amber-200', label: 'Độ tin cậy thấp' },
    NO_PLATE: { cls: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300', label: 'Không thấy biển' },
    ERROR: { cls: 'bg-rose-100 text-rose-800 dark:bg-rose-900/50 dark:text-rose-200', label: 'Lỗi' },
    ONLINE: { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200', label: 'Trực tuyến' },
    OFFLINE: { cls: 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300', label: 'Ngoại tuyến' },
  }
  const s = styles[status] || { cls: 'bg-slate-100 text-slate-700', label: status }
  return <span className={`badge ${s.cls}`}>{s.label}</span>
}

export const LoadingSkeleton: React.FC<{ rows?: number }> = ({ rows = 4 }) => (
  <div className="space-y-3 animate-pulse">
    {Array.from({ length: rows }).map((_, i) => (
      <div key={i} className="h-12 rounded-xl bg-slate-200/70 dark:bg-slate-800/70" />
    ))}
  </div>
)

export const EmptyState: React.FC<{ title: string; description?: string }> = ({ title, description }) => (
  <div className="flex flex-col items-center justify-center py-12 text-center">
    <div className="p-4 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-400 mb-3">
      <Inbox className="w-8 h-8" />
    </div>
    <p className="text-sm font-semibold text-slate-700 dark:text-slate-200">{title}</p>
    {description && <p className="mt-1 text-xs text-slate-500 max-w-sm">{description}</p>}
  </div>
)

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="card p-6 border-rose-200 dark:border-rose-900 flex items-center justify-between gap-4">
    <div className="flex items-center gap-3 text-rose-700 dark:text-rose-300">
      <AlertTriangle className="w-5 h-5 shrink-0" />
      <span className="text-sm font-medium">{message}</span>
    </div>
    {onRetry && (
      <button onClick={onRetry} className="btn-secondary text-xs">
        Thử lại
      </button>
    )}
  </div>
)

export const Modal: React.FC<{
  open: boolean
  title: string
  onClose: () => void
  children: React.ReactNode
  maxWidth?: string
}> = ({ open, title, onClose, children, maxWidth = 'max-w-lg' }) => {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-xs p-4">
      <div className={`card w-full ${maxWidth} max-h-[90vh] flex flex-col overflow-hidden`}>
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 dark:border-slate-800">
          <h3 className="text-base font-bold text-slate-900 dark:text-white">{title}</h3>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-6 overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}

export const Pagination: React.FC<{
  page: number
  pageSize: number
  total: number
  onChange: (p: number) => void
}> = ({ page, pageSize, total, onChange }) => {
  const totalPages = Math.max(1, Math.ceil(total / pageSize))
  if (totalPages <= 1) return null
  return (
    <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800 text-sm">
      <span className="text-slate-500 dark:text-slate-400">
        Trang <b>{page}</b> / {totalPages} ({total} bản ghi)
      </span>
      <div className="flex gap-2">
        <button
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
          className="btn-secondary py-1.5 px-3 text-xs"
        >
          Trước
        </button>
        <button
          disabled={page >= totalPages}
          onClick={() => onChange(page + 1)}
          className="btn-secondary py-1.5 px-3 text-xs"
        >
          Sau
        </button>
      </div>
    </div>
  )
}

