export function formatVND(amount: number | null | undefined): string {
  const val = Number(amount || 0)
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(val)
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('vi-VN', {
    hour12: false,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

export function formatDuration(minutes: number | null | undefined): string {
  if (minutes === null || minutes === undefined) return '—'
  const m = Math.max(0, Math.round(minutes))
  const h = Math.floor(m / 60)
  const rem = m % 60
  if (h === 0) return `${rem} phút`
  if (rem === 0) return `${h} giờ`
  return `${h} giờ ${rem} phút`
}

export function vehicleTypeLabel(type: string | null | undefined): string {
  if (type === 'CAR') return 'Ô tô'
  if (type === 'MOTORBIKE') return 'Xe máy'
  if (type === 'MIXED') return 'Hỗn hợp'
  return type || '—'
}

export function roleLabel(role: string | null | undefined): string {
  switch (role) {
    case 'ADMIN':
      return 'Quản trị viên'
    case 'MANAGER':
      return 'Quản lý'
    case 'STAFF':
      return 'Nhân viên'
    default:
      return role || '—'
  }
}

export function paymentMethodLabel(method: string | null | undefined): string {
  switch (method) {
    case 'CASH':
      return 'Tiền mặt'
    case 'BANK_TRANSFER':
      return 'Chuyển khoản'
    case 'WAIVED':
      return 'Miễn phí'
    default:
      return method || '—'
  }
}

export function pricingModeLabel(mode: string | null | undefined): string {
  switch (mode) {
    case 'HOURLY':
      return 'Theo giờ'
    case 'PER_TURN':
      return 'Theo lượt'
    case 'DAILY':
      return 'Theo ngày'
    case 'OVERNIGHT':
      return 'Qua đêm'
    default:
      return mode || '—'
  }
}

