import React, { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { Upload, CheckCircle2, AlertTriangle, LogIn, Sparkles } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { RecognitionResponse } from '../types'
import { StatusBadge } from '../components/UI'
import { formatDateTime, vehicleTypeLabel } from '../utils/format'

export const VehicleEntryPage: React.FC = () => {
  const { showToast } = useToast()
  const location = useLocation()
  const initialRec = (location.state as any)?.recognition as RecognitionResponse | undefined

  const [plate, setPlate] = useState(initialRec?.formatted_plate || initialRec?.raw_plate || '')
  const [vehicleType, setVehicleType] = useState<'MOTORBIKE' | 'CAR'>(
    initialRec?.suggested_vehicle_type || 'MOTORBIKE'
  )
  const [spots, setSpots] = useState<any[]>([])
  const [spotId, setSpotId] = useState<string>('')
  const [ownerName, setOwnerName] = useState('')
  const [ownerPhone, setOwnerPhone] = useState('')
  const [notes, setNotes] = useState('')
  const [rec, setRec] = useState<RecognitionResponse | null>(initialRec || null)
  const [recognizing, setRecognizing] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [plateCheck, setPlateCheck] = useState<any>(null)
  const [lastCreated, setLastCreated] = useState<any>(null)
  const fileRef = useRef<HTMLInputElement | null>(null)

  const loadAvailableSpots = async (vtype: string) => {
    try {
      const res = await api.get(`/api/parking/spots/available?vehicle_type=${vtype}`)
      setSpots(res.data.items || [])
      if (res.data.items?.length > 0) {
        setSpotId(String(res.data.items[0].id))
      } else {
        setSpotId('')
      }
    } catch {
      setSpots([])
    }
  }

  useEffect(() => {
    loadAvailableSpots(vehicleType)
  }, [vehicleType])

  useEffect(() => {
    const clean = plate.trim()
    if (clean.length < 4) {
      setPlateCheck(null)
      return
    }
    const t = setTimeout(async () => {
      try {
        const res = await api.get(`/api/vehicles/check/${encodeURIComponent(clean)}`)
        setPlateCheck(res.data)
        if (res.data.vehicle) {
          if (!ownerName && res.data.vehicle.owner_name) setOwnerName(res.data.vehicle.owner_name)
          if (!ownerPhone && res.data.vehicle.owner_phone) setOwnerPhone(res.data.vehicle.owner_phone)
        }
      } catch {
        setPlateCheck(null)
      }
    }, 350)
    return () => clearTimeout(t)
  }, [plate])

  const handleUploadRecognize = async (file: File) => {
    setRecognizing(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('mode', 'UPLOAD')
      const res = await api.post<RecognitionResponse>('/api/recognition/image', fd)
      setRec(res.data)
      if (res.data.formatted_plate || res.data.raw_plate) {
        setPlate(res.data.formatted_plate || res.data.raw_plate || '')
      }
      if (res.data.suggested_vehicle_type) {
        setVehicleType(res.data.suggested_vehicle_type)
      }
      showToast(res.data.message, res.data.success ? 'success' : 'info')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setRecognizing(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!plate.trim()) {
      showToast('Vui lòng nhập hoặc quét biển số xe.', 'error')
      return
    }
    if (plateCheck?.has_active_session) {
      showToast('Xe này đang có phiên gửi mở trong bãi, không thể tạo phiên trùng!', 'error')
      return
    }
    setSubmitting(true)
    try {
      const res = await api.post('/api/sessions/entry', {
        plate_number: plate.trim(),
        vehicle_type: vehicleType,
        spot_id: spotId ? Number(spotId) : null,
        recognition_log_id: rec?.recognition_log_id || null,
        entry_image_path: rec?.full_image_path || null,
        entry_plate_crop_path: rec?.crop_image_path || null,
        owner_name: ownerName.trim() || null,
        owner_phone: ownerPhone.trim() || null,
        notes: notes.trim() || null,
      })
      setLastCreated(res.data)
      showToast(`Đã tiếp nhận xe ${res.data.plate_number} vào vị trí ${res.data.spot_code}!`, 'success')
      setPlate('')
      setOwnerName('')
      setOwnerPhone('')
      setNotes('')
      setRec(null)
      setPlateCheck(null)
      loadAvailableSpots(vehicleType)
    } catch (err) {
      showToast(getErrorMessage(err, 'Không thể tạo phiên xe vào.'), 'error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quy trình Xe vào bãi</h1>
        <p className="text-sm text-slate-500">
          Quét biển số bằng AI PTMLe2 hoặc nhập thủ công, kiểm tra trùng phiên, phân bổ vị trí và xác nhận.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left: AI Recognition Panel */}
        <div className="card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-brand-600" />
              Bước 1: Nhận diện biển số AI
            </h3>
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              disabled={recognizing}
              className="btn-primary py-2 text-xs"
            >
              <Upload className="w-4 h-4" />
              {recognizing ? 'Đang xử lý AI...' : 'Tải ảnh xe vào'}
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
          </div>

          {rec ? (
            <div className="space-y-3">
              {rec.full_image_url && (
                <img
                  src={rec.full_image_url}
                  alt="Ảnh xe vào"
                  className="w-full max-h-64 object-contain rounded-xl bg-slate-950"
                />
              )}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
                <div>
                  <p className="text-slate-500">OCR nhận diện</p>
                  <p className="text-base font-extrabold text-brand-700 dark:text-brand-300">
                    {rec.formatted_plate || rec.raw_plate || 'Không đọc được'}
                  </p>
                </div>
                <div className="text-right">
                  <StatusBadge status={rec.status} />
                  <p className="text-slate-500 mt-1">
                    Tin cậy: {(rec.confidence * 100).toFixed(1)}% • {rec.ocr_mode}
                  </p>
                </div>
              </div>
              {rec.crop_image_url && (
                <div className="flex items-center gap-3">
                  <img
                    src={rec.crop_image_url}
                    alt="Crop"
                    className="h-14 rounded-lg border border-slate-300 bg-white"
                  />
                  <p className="text-xs text-slate-500">{rec.message}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="h-56 rounded-xl border-2 border-dashed border-slate-200 dark:border-slate-800 flex flex-col items-center justify-center text-slate-400 text-sm p-6 text-center">
              <Upload className="w-8 h-8 mb-2 opacity-60" />
              <p>Tải ảnh xe vào để AI tự động nhận diện biển số</p>
              <p className="text-xs mt-1">Hoặc nhập biển số trực tiếp ở biểu mẫu bên phải</p>
            </div>
          )}
        </div>

        {/* Right: Entry Confirmation Form */}
        <form onSubmit={handleSubmit} className="card p-6 space-y-4">
          <h3 className="font-bold">Bước 2: Xác nhận thông tin & Phân bổ vị trí</h3>

          <div>
            <label className="block text-xs font-semibold mb-1.5">
              Biển số xe <span className="text-rose-500">*</span> (Cho phép sửa kết quả OCR)
            </label>
            <input
              type="text"
              value={plate}
              onChange={(e) => setPlate(e.target.value.toUpperCase())}
              placeholder="VD: 29H1-123.45 hoặc 30A-888.88"
              className="input-field text-lg font-bold tracking-wider uppercase"
              required
            />
            {plateCheck?.has_active_session && (
              <p className="mt-1.5 text-xs text-rose-600 font-semibold flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5" />
                Cảnh báo: Biển số này đang có phiên gửi mở trong bãi!
              </p>
            )}
            {plateCheck?.exists && !plateCheck?.has_active_session && (
              <p className="mt-1.5 text-xs text-emerald-600 font-medium">
                Phương tiện đã có trong danh bạ ({vehicleTypeLabel(plateCheck.vehicle?.vehicle_type)}).
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Loại xe</label>
              <select
                value={vehicleType}
                onChange={(e) => setVehicleType(e.target.value as 'MOTORBIKE' | 'CAR')}
                className="input-field"
              >
                <option value="MOTORBIKE">Xe máy</option>
                <option value="CAR">Ô tô</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1.5">
                Vị trí đỗ trống ({spots.length} chỗ trống)
              </label>
              <select
                value={spotId}
                onChange={(e) => setSpotId(e.target.value)}
                className="input-field"
                disabled={spots.length === 0}
              >
                {spots.length === 0 ? (
                  <option value="">Hết chỗ trống</option>
                ) : (
                  spots.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.spot_code} — {s.zone_name}
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Tên chủ xe (tùy chọn)</label>
              <input
                type="text"
                value={ownerName}
                onChange={(e) => setOwnerName(e.target.value)}
                placeholder="Nguyễn Văn A"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Số điện thoại (tùy chọn)</label>
              <input
                type="text"
                value={ownerPhone}
                onChange={(e) => setOwnerPhone(e.target.value)}
                placeholder="0912345678"
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Ghi chú</label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Ghi chú tình trạng xe (nếu có)"
              className="input-field"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || spots.length === 0 || plateCheck?.has_active_session}
            className="btn-primary w-full py-3"
          >
            <LogIn className="w-4 h-4" />
            {submitting ? 'Đang lưu phiên vào...' : 'Xác nhận cho xe vào bãi'}
          </button>
        </form>
      </div>

      {lastCreated && (
        <div className="card p-5 border-emerald-200 dark:border-emerald-800 bg-emerald-50/50 dark:bg-emerald-950/20 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="w-6 h-6 text-emerald-600" />
            <div>
              <p className="font-bold text-emerald-900 dark:text-emerald-200">
                Đã tạo phiên gửi xe {lastCreated.session_code}
              </p>
              <p className="text-xs text-emerald-700 dark:text-emerald-300">
                Biển số: <b>{lastCreated.plate_number}</b> • Vị trí: <b>{lastCreated.spot_code}</b> • Giờ vào:{' '}
                {formatDateTime(lastCreated.entry_time)}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

