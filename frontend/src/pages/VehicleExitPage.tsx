import React, { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { Upload, Search, CheckCircle2, Receipt, CreditCard } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { ParkingSessionItem, RecognitionResponse } from '../types'
import { Modal, StatusBadge } from '../components/UI'
import { formatDateTime, formatDuration, formatVND, paymentMethodLabel, vehicleTypeLabel } from '../utils/format'

export const VehicleExitPage: React.FC = () => {
  const { showToast } = useToast()
  const location = useLocation()
  const initialRec = (location.state as any)?.recognition as RecognitionResponse | undefined

  const [activeSessions, setActiveSessions] = useState<ParkingSessionItem[]>([])
  const [searchPlate, setSearchPlate] = useState(initialRec?.formatted_plate || initialRec?.raw_plate || '')
  const [preview, setPreview] = useState<any>(null)
  const [discount, setDiscount] = useState(0)
  const [paymentMethod, setPaymentMethod] = useState<'CASH' | 'BANK_TRANSFER' | 'WAIVED'>('CASH')
  const [paymentStatus, setPaymentStatus] = useState<'PAID' | 'UNPAID'>('PAID')
  const [refNote, setRefNote] = useState('')
  const [rec, setRec] = useState<RecognitionResponse | null>(initialRec || null)
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [receipt, setReceipt] = useState<any>(null)
  const fileRef = useRef<HTMLInputElement | null>(null)

  const loadActive = async () => {
    try {
      const res = await api.get('/api/sessions/active')
      setActiveSessions(res.data.items || [])
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    loadActive()
    if (initialRec?.formatted_plate || initialRec?.raw_plate) {
      fetchPreview({ plate_number: initialRec.formatted_plate || initialRec.raw_plate || '' })
    }
  }, [])

  const fetchPreview = async (params: { session_id?: number; plate_number?: string; discount_amount?: number }) => {
    setLoading(true)
    try {
      const res = await api.post('/api/sessions/exit/preview', {
        ...params,
        discount_amount: params.discount_amount ?? discount,
      })
      setPreview(res.data)
    } catch (err) {
      setPreview(null)
      showToast(getErrorMessage(err, 'Không tìm thấy phiên đang gửi.'), 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleUploadRecognize = async (file: File) => {
    setLoading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('mode', 'UPLOAD')
      const res = await api.post<RecognitionResponse>('/api/recognition/image', fd)
      setRec(res.data)
      const plateStr = res.data.formatted_plate || res.data.raw_plate || ''
      if (plateStr) {
        setSearchPlate(plateStr)
        await fetchPreview({ plate_number: plateStr })
      } else {
        showToast(res.data.message, 'info')
      }
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleConfirmExit = async () => {
    if (!preview?.session?.id) return
    setSubmitting(true)
    try {
      const res = await api.post('/api/sessions/exit/confirm', {
        session_id: preview.session.id,
        discount_amount: Number(discount) || 0,
        payment_method: paymentMethod,
        payment_status: paymentStatus,
        reference_note: refNote.trim() || null,
        recognition_log_id: rec?.recognition_log_id || null,
        exit_image_path: rec?.full_image_path || null,
        exit_plate_crop_path: rec?.crop_image_path || null,
      })
      setReceipt(res.data)
      setPreview(null)
      setSearchPlate('')
      setDiscount(0)
      setRefNote('')
      setRec(null)
      showToast('Đã xác nhận xe ra và hoàn tất thanh toán!', 'success')
      loadActive()
    } catch (err) {
      showToast(getErrorMessage(err, 'Không thể hoàn tất xe ra.'), 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quy trình Xe ra & Thanh toán</h1>
        <p className="text-sm text-slate-500">
          Quét biển số hoặc chọn xe đang gửi để tính phí tự động, xác nhận thanh toán và giải phóng vị trí.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left column: Search & active vehicles */}
        <div className="card p-5 space-y-4">
          <h3 className="font-bold text-sm">Tìm phiên đang gửi ({activeSessions.length} xe)</h3>

          <div className="flex gap-2">
            <input
              type="text"
              value={searchPlate}
              onChange={(e) => setSearchPlate(e.target.value.toUpperCase())}
              placeholder="Nhập biển số..."
              className="input-field uppercase"
              onKeyDown={(e) => e.key === 'Enter' && searchPlate && fetchPreview({ plate_number: searchPlate })}
            />
            <button
              onClick={() => searchPlate && fetchPreview({ plate_number: searchPlate })}
              className="btn-primary px-3"
              title="Tìm phiên"
            >
              <Search className="w-4 h-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            disabled={loading}
            className="btn-secondary w-full text-xs"
          >
            <Upload className="w-4 h-4" />
            Quét ảnh biển số xe ra bằng AI
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0]
              if (f) handleUploadRecognize(f)
              e.target.value = ''
            }}
          />

          <div className="divide-y divide-slate-100 dark:divide-slate-800 max-h-[420px] overflow-y-auto">
            {activeSessions.map((s) => (
              <button
                key={s.id}
                onClick={() => {
                  setSearchPlate(s.plate_number)
                  fetchPreview({ session_id: s.id })
                }}
                className={`w-full text-left py-3 px-2 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800/60 transition flex items-center justify-between ${
                  preview?.session?.id === s.id ? 'bg-brand-50 dark:bg-brand-950/50' : ''
                }`}
              >
                <div>
                  <p className="font-bold text-sm text-slate-900 dark:text-white">{s.plate_number}</p>
                  <p className="text-xs text-slate-500">
                    {vehicleTypeLabel(s.vehicle_type)} • Vị trí {s.spot_code || '—'}
                  </p>
                </div>
                <span className="text-[11px] text-slate-400">{formatDateTime(s.entry_time).slice(0, 16)}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Right 2 columns: Fee calculation & Checkout */}
        <div className="card p-6 lg:col-span-2 space-y-5">
          <h3 className="font-bold text-base flex items-center gap-2">
            <CreditCard className="w-5 h-5 text-brand-600" />
            Chi tiết tính phí & Xác nhận thanh toán
          </h3>

          {preview ? (
            <div className="space-y-5">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Biển số xe</p>
                  <p className="text-lg font-extrabold text-brand-700 dark:text-brand-300 mt-0.5">
                    {preview.session.plate_number}
                  </p>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Loại xe & Vị trí</p>
                  <p className="text-sm font-bold mt-1">
                    {vehicleTypeLabel(preview.session.vehicle_type)} • {preview.session.spot_code || '—'}
                  </p>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Giờ vào</p>
                  <p className="text-xs font-semibold mt-1">{formatDateTime(preview.session.entry_time)}</p>
                </div>
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Thời gian gửi</p>
                  <p className="text-sm font-bold mt-1 text-amber-600">{formatDuration(preview.duration_minutes)}</p>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-brand-50/70 dark:bg-brand-950/40 border border-brand-200 dark:border-brand-900 space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-600 dark:text-slate-300">
                    Bảng giá áp dụng: <b>{preview.pricing_breakdown?.rule?.name}</b>
                  </span>
                  <span className="font-semibold">{formatVND(preview.calculated_fee)}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-slate-600 dark:text-slate-300">Miễn giảm (VNĐ):</span>
                  <input
                    type="number"
                    min={0}
                    step={1000}
                    value={discount}
                    onChange={(e) => {
                      const val = Number(e.target.value) || 0
                      setDiscount(val)
                      fetchPreview({ session_id: preview.session.id, discount_amount: val })
                    }}
                    className="input-field w-36 py-1 text-right"
                  />
                </div>
                <div className="pt-2 border-t border-brand-200 dark:border-brand-800 flex justify-between items-center text-base">
                  <span className="font-bold">Tổng thanh toán:</span>
                  <span className="text-2xl font-extrabold text-brand-700 dark:text-brand-300">
                    {paymentMethod === 'WAIVED' ? formatVND(0) : formatVND(preview.final_fee)}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold mb-1.5">Phương thức thanh toán</label>
                  <select
                    value={paymentMethod}
                    onChange={(e) => setPaymentMethod(e.target.value as any)}
                    className="input-field"
                  >
                    <option value="CASH">Tiền mặt</option>
                    <option value="BANK_TRANSFER">Chuyển khoản (Xác nhận thủ công)</option>
                    <option value="WAIVED">Miễn phí (0 VNĐ)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1.5">Trạng thái thanh toán</label>
                  <select
                    value={paymentStatus}
                    onChange={(e) => setPaymentStatus(e.target.value as any)}
                    className="input-field"
                    disabled={paymentMethod === 'WAIVED'}
                  >
                    <option value="PAID">Đã thanh toán</option>
                    <option value="UNPAID">Chưa thanh toán (Ghi nợ)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold mb-1.5">Ghi chú tham chiếu (mã GD ngân hàng / lý do)</label>
                <input
                  type="text"
                  value={refNote}
                  onChange={(e) => setRefNote(e.target.value)}
                  placeholder="VD: Khách chuyển khoản VCB xác nhận thủ công"
                  className="input-field"
                />
              </div>

              <button
                onClick={handleConfirmExit}
                disabled={submitting}
                className="btn-primary w-full py-3 text-base"
              >
                <CheckCircle2 className="w-5 h-5" />
                {submitting ? 'Đang hoàn tất...' : 'Xác nhận xe ra & Giải phóng chỗ đỗ'}
              </button>
            </div>
          ) : (
            <div className="h-72 rounded-xl border-2 border-dashed border-slate-200 dark:border-slate-800 flex flex-col items-center justify-center text-slate-400 text-sm p-6 text-center">
              <Receipt className="w-10 h-10 mb-2 opacity-50" />
              <p>Chọn một phương tiện đang gửi ở danh sách bên trái hoặc quét biển số để tính phí.</p>
            </div>
          )}
        </div>
      </div>

      {/* Receipt Modal */}
      <Modal open={!!receipt} title="Biên nhận Thanh toán Gửi xe" onClose={() => setReceipt(null)}>
        {receipt && (
          <div className="space-y-4 text-sm">
            <div className="text-center pb-4 border-b border-dashed border-slate-300 dark:border-slate-700">
              <p className="text-lg font-extrabold text-brand-700">SMARTPARKING AI</p>
              <p className="text-xs text-slate-500">Biên nhận: {receipt.payment.receipt_code}</p>
            </div>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-500">Biển số xe:</span>
                <span className="font-bold">{receipt.session.plate_number}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Giờ vào:</span>
                <span>{formatDateTime(receipt.session.entry_time)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Giờ ra:</span>
                <span>{formatDateTime(receipt.session.exit_time)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Thời gian gửi:</span>
                <span>{formatDuration(receipt.session.duration_minutes)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Phương thức:</span>
                <span>{paymentMethodLabel(receipt.payment.payment_method)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Trạng thái:</span>
                <StatusBadge status={receipt.payment.payment_status} />
              </div>
              <div className="flex justify-between pt-3 border-t border-slate-200 dark:border-slate-800 text-base font-extrabold">
                <span>Thực thu:</span>
                <span className="text-emerald-600">{formatVND(receipt.payment.net_amount)}</span>
              </div>
            </div>
            <button onClick={() => setReceipt(null)} className="btn-primary w-full">
              Đóng biên nhận
            </button>
          </div>
        )}
      </Modal>
    </div>
  )
}

