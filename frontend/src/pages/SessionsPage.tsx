import React, { useEffect, useState } from 'react'
import { Download, Eye, Search } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { EmptyState, LoadingSkeleton, Modal, Pagination, StatusBadge } from '../components/UI'
import { formatDateTime, formatDuration, formatVND, vehicleTypeLabel } from '../utils/format'

export const SessionsPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [vtype, setVtype] = useState('')
  const [loading, setLoading] = useState(true)
  const [detail, setDetail] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/sessions', {
        params: {
          search: search || undefined,
          status: status || undefined,
          vehicle_type: vtype || undefined,
          page,
          page_size: 15,
        },
      })
      setItems(res.data.items || [])
      setTotal(res.data.total || 0)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [page, status, vtype])

  const exportCsv = async () => {
    try {
      const res = await api.get('/api/sessions/export/csv', {
        params: { status: status || undefined, vehicle_type: vtype || undefined },
        responseType: 'blob',
      })
      const url = URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = 'lich_su_gui_xe.csv'
      a.click()
      URL.revokeObjectURL(url)
      showToast('Đã xuất file CSV lịch sử gửi xe.', 'success')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const openDetail = async (id: number) => {
    try {
      const res = await api.get(`/api/sessions/${id}`)
      setDetail(res.data)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Lịch sử Gửi xe</h1>
          <p className="text-sm text-slate-500">Tra cứu toàn bộ phiên xe vào/ra, ảnh bằng chứng và xuất CSV.</p>
        </div>
        <button onClick={exportCsv} className="btn-secondary">
          <Download className="w-4 h-4" />
          Xuất CSV
        </button>
      </div>

      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())}
            placeholder="Tìm biển số hoặc mã phiên..."
            className="input-field pl-10"
          />
        </div>
        <select value={vtype} onChange={(e) => (setVtype(e.target.value), setPage(1))} className="input-field w-auto">
          <option value="">Tất cả loại xe</option>
          <option value="MOTORBIKE">Xe máy</option>
          <option value="CAR">Ô tô</option>
        </select>
        <select value={status} onChange={(e) => (setStatus(e.target.value), setPage(1))} className="input-field w-auto">
          <option value="">Tất cả trạng thái</option>
          <option value="ACTIVE">Đang gửi</option>
          <option value="COMPLETED">Hoàn tất</option>
          <option value="CANCELLED">Đã hủy</option>
        </select>
        <button onClick={() => (setPage(1), load())} className="btn-primary">
          Lọc
        </button>
      </div>

      <div className="card p-5">
        {loading ? (
          <LoadingSkeleton rows={6} />
        ) : items.length === 0 ? (
          <EmptyState title="Không tìm thấy phiên gửi xe nào" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-3">Mã phiên</th>
                    <th className="py-2.5 pr-3">Biển số</th>
                    <th className="py-2.5 pr-3">Loại xe</th>
                    <th className="py-2.5 pr-3">Vị trí</th>
                    <th className="py-2.5 pr-3">Giờ vào</th>
                    <th className="py-2.5 pr-3">Giờ ra</th>
                    <th className="py-2.5 pr-3">Thời lượng</th>
                    <th className="py-2.5 pr-3">Thành tiền</th>
                    <th className="py-2.5 pr-3">Trạng thái</th>
                    <th className="py-2.5 text-right">Chi tiết</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {items.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                      <td className="py-3 pr-3 font-mono text-xs">{s.session_code}</td>
                      <td className="py-3 pr-3 font-bold">{s.plate_number}</td>
                      <td className="py-3 pr-3">{vehicleTypeLabel(s.vehicle_type)}</td>
                      <td className="py-3 pr-3">{s.spot_code || '—'}</td>
                      <td className="py-3 pr-3 text-xs text-slate-500">{formatDateTime(s.entry_time)}</td>
                      <td className="py-3 pr-3 text-xs text-slate-500">{formatDateTime(s.exit_time)}</td>
                      <td className="py-3 pr-3 text-xs">{formatDuration(s.duration_minutes)}</td>
                      <td className="py-3 pr-3 font-semibold">{formatVND(s.final_fee)}</td>
                      <td className="py-3 pr-3">
                        <StatusBadge status={s.status} />
                      </td>
                      <td className="py-3 text-right">
                        <button onClick={() => openDetail(s.id)} className="btn-secondary py-1 px-2 text-xs">
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} pageSize={15} total={total} onChange={setPage} />
          </>
        )}
      </div>

      <Modal open={!!detail} title={`Chi tiết phiên ${detail?.session_code || ''}`} onClose={() => setDetail(null)} maxWidth="max-w-2xl">
        {detail && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-xs text-slate-500">Biển số</p>
                <p className="font-bold text-base">{detail.plate_number}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Trạng thái</p>
                <div className="flex gap-2 mt-1">
                  <StatusBadge status={detail.status} />
                  <StatusBadge status={detail.payment_status} />
                </div>
              </div>
              <div>
                <p className="text-xs text-slate-500">Giờ vào</p>
                <p>{formatDateTime(detail.entry_time)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Giờ ra</p>
                <p>{formatDateTime(detail.exit_time)}</p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Phí gốc / Giảm giá / Thực thu</p>
                <p className="font-semibold">
                  {formatVND(detail.calculated_fee)} / {formatVND(detail.discount_amount)} /{' '}
                  <span className="text-emerald-600">{formatVND(detail.final_fee)}</span>
                </p>
              </div>
              <div>
                <p className="text-xs text-slate-500">Vị trí đỗ</p>
                <p>{detail.spot_code ? `${detail.spot_code} (${detail.zone_name || ''})` : '—'}</p>
              </div>
            </div>

            {(detail.entry_image_path || detail.exit_image_path) && (
              <div className="grid grid-cols-2 gap-3 pt-2">
                {detail.entry_image_path && (
                  <div>
                    <p className="text-xs font-semibold mb-1">Ảnh xe vào</p>
                    <img src={`/uploads/${detail.entry_image_path}`} alt="Entry" className="rounded-xl border max-h-48 w-full object-cover" />
                  </div>
                )}
                {detail.exit_image_path && (
                  <div>
                    <p className="text-xs font-semibold mb-1">Ảnh xe ra</p>
                    <img src={`/uploads/${detail.exit_image_path}`} alt="Exit" className="rounded-xl border max-h-48 w-full object-cover" />
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}

