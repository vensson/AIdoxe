import React, { useEffect, useState } from 'react'
import { Receipt, CheckCircle2, Search } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { EmptyState, LoadingSkeleton, Modal, Pagination, StatusBadge } from '../components/UI'
import { formatDateTime, formatVND, paymentMethodLabel, vehicleTypeLabel } from '../utils/format'

export const PaymentsPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [method, setMethod] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)
  const [receipt, setReceipt] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/payments', {
        params: {
          search: search || undefined,
          payment_method: method || undefined,
          payment_status: status || undefined,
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
  }, [page, method, status])

  const markPaid = async (p: any) => {
    try {
      await api.post('/api/payments', {
        session_id: p.session_id,
        amount: p.amount,
        discount_amount: p.discount_amount,
        payment_method: p.payment_method,
        reference_note: 'Xác nhận thu tiền thủ công',
      })
      showToast('Đã xác nhận thanh toán thành công!', 'success')
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quản lý Thanh toán & Biên nhận</h1>
        <p className="text-sm text-slate-500">Theo dõi giao dịch tiền mặt, chuyển khoản xác nhận thủ công và in biên nhận.</p>
      </div>

      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())}
            placeholder="Tìm mã biên nhận, biển số..."
            className="input-field pl-10"
          />
        </div>
        <select value={method} onChange={(e) => (setMethod(e.target.value), setPage(1))} className="input-field w-auto">
          <option value="">Tất cả phương thức</option>
          <option value="CASH">Tiền mặt</option>
          <option value="BANK_TRANSFER">Chuyển khoản</option>
          <option value="WAIVED">Miễn phí</option>
        </select>
        <select value={status} onChange={(e) => (setStatus(e.target.value), setPage(1))} className="input-field w-auto">
          <option value="">Tất cả trạng thái</option>
          <option value="PAID">Đã thanh toán</option>
          <option value="UNPAID">Chưa thanh toán</option>
        </select>
        <button onClick={() => (setPage(1), load())} className="btn-primary">
          Lọc
        </button>
      </div>

      <div className="card p-5">
        {loading ? (
          <LoadingSkeleton rows={6} />
        ) : items.length === 0 ? (
          <EmptyState title="Chưa có giao dịch thanh toán nào" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-3">Mã biên nhận</th>
                    <th className="py-2.5 pr-3">Biển số</th>
                    <th className="py-2.5 pr-3">Phương thức</th>
                    <th className="py-2.5 pr-3">Thực thu</th>
                    <th className="py-2.5 pr-3">Thời gian</th>
                    <th className="py-2.5 pr-3">Trạng thái</th>
                    <th className="py-2.5 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {items.map((p) => (
                    <tr key={p.id}>
                      <td className="py-3 pr-3 font-mono text-xs">{p.receipt_code}</td>
                      <td className="py-3 pr-3 font-bold">{p.plate_number || '—'}</td>
                      <td className="py-3 pr-3">{paymentMethodLabel(p.payment_method)}</td>
                      <td className="py-3 pr-3 font-bold text-emerald-600">{formatVND(p.net_amount)}</td>
                      <td className="py-3 pr-3 text-xs text-slate-500">{formatDateTime(p.paid_at || p.created_at)}</td>
                      <td className="py-3 pr-3">
                        <StatusBadge status={p.payment_status} />
                      </td>
                      <td className="py-3 text-right space-x-1">
                        {p.payment_status === 'UNPAID' && (
                          <button onClick={() => markPaid(p)} className="btn-primary py-1 px-2.5 text-xs">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Thu tiền
                          </button>
                        )}
                        <button onClick={() => setReceipt(p)} className="btn-secondary py-1 px-2.5 text-xs">
                          <Receipt className="w-3.5 h-3.5" />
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

      <Modal open={!!receipt} title={`Biên nhận ${receipt?.receipt_code || ''}`} onClose={() => setReceipt(null)}>
        {receipt && (
          <div className="space-y-2.5 text-sm">
            <div className="flex justify-between"><span className="text-slate-500">Biển số:</span><b>{receipt.plate_number}</b></div>
            <div className="flex justify-between"><span className="text-slate-500">Loại xe:</span><span>{vehicleTypeLabel(receipt.vehicle_type)}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Phí gốc:</span><span>{formatVND(receipt.amount)}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Giảm giá:</span><span>{formatVND(receipt.discount_amount)}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Phương thức:</span><span>{paymentMethodLabel(receipt.payment_method)}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Nhân viên:</span><span>{receipt.processed_by_name || '—'}</span></div>
            <div className="flex justify-between"><span className="text-slate-500">Ghi chú:</span><span>{receipt.reference_note || '—'}</span></div>
            <div className="flex justify-between pt-3 border-t text-base font-extrabold">
              <span>Thực thu:</span>
              <span className="text-emerald-600">{formatVND(receipt.net_amount)}</span>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

