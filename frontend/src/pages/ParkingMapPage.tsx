import React, { useEffect, useState } from 'react'
import { Wrench, CheckCircle2, Car, Bike, Plus, RefreshCw } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { LoadingSkeleton, Modal, StatusBadge } from '../components/UI'
import { formatDateTime, vehicleTypeLabel } from '../utils/format'

export const ParkingMapPage: React.FC = () => {
  const { hasRole } = useAuth()
  const { showToast } = useToast()
  const [lots, setLots] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [filterStatus, setFilterStatus] = useState('')
  const [selectedSpot, setSelectedSpot] = useState<any>(null)
  const [zoneModal, setZoneModal] = useState(false)
  const [zoneForm, setZoneForm] = useState({
    lot_id: 1,
    code: '',
    name: '',
    vehicle_type: 'MOTORBIKE',
    capacity: 10,
    floor: 'Tầng 1',
  })

  const loadMap = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/parking/map')
      setLots(res.data.lots || [])
      if (res.data.lots?.length) {
        setZoneForm((f) => ({ ...f, lot_id: res.data.lots[0].id }))
      }
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMap()
  }, [])

  const toggleMaintenance = async (spot: any) => {
    const nextStatus = spot.status === 'MAINTENANCE' ? 'AVAILABLE' : 'MAINTENANCE'
    try {
      await api.put(`/api/parking/spots/${spot.id}`, { status: nextStatus })
      showToast(
        nextStatus === 'MAINTENANCE'
          ? `Đã khóa bảo trì vị trí ${spot.spot_code}.`
          : `Đã mở lại vị trí ${spot.spot_code}.`,
        'success'
      )
      setSelectedSpot(null)
      loadMap()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const handleCreateZone = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.post('/api/parking/zones', { ...zoneForm, auto_create_spots: true })
      showToast('Đã tạo khu vực và sinh vị trí đỗ thành công!', 'success')
      setZoneModal(false)
      setZoneForm((f) => ({ ...f, code: '', name: '' }))
      loadMap()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const spotColor = (status: string) => {
    switch (status) {
      case 'AVAILABLE':
        return 'bg-emerald-50 border-emerald-300 text-emerald-900 hover:bg-emerald-100 dark:bg-emerald-950/40 dark:border-emerald-800 dark:text-emerald-200'
      case 'OCCUPIED':
        return 'bg-rose-50 border-rose-300 text-rose-900 hover:bg-rose-100 dark:bg-rose-950/40 dark:border-rose-800 dark:text-rose-200'
      case 'MAINTENANCE':
        return 'bg-slate-200 border-slate-400 text-slate-700 dark:bg-slate-800 dark:border-slate-600 dark:text-slate-300'
      default:
        return 'bg-amber-50 border-amber-300 text-amber-900'
    }
  }

  if (loading && !lots.length) return <LoadingSkeleton rows={6} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Sơ đồ & Quản lý Bãi đỗ</h1>
          <p className="text-sm text-slate-500">
            Theo dõi trạng thái từng vị trí đỗ theo khu vực (cập nhật trực tiếp theo phiên xe vào/ra).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="input-field w-auto py-2 text-xs"
          >
            <option value="">Tất cả trạng thái</option>
            <option value="AVAILABLE">Chỉ hiện chỗ trống</option>
            <option value="OCCUPIED">Chỉ hiện đang sử dụng</option>
            <option value="MAINTENANCE">Chỉ hiện bảo trì</option>
          </select>
          <button onClick={loadMap} className="btn-secondary py-2 text-xs">
            <RefreshCw className="w-4 h-4" />
            Làm mới
          </button>
          {hasRole(['ADMIN', 'MANAGER']) && (
            <button onClick={() => setZoneModal(true)} className="btn-primary py-2 text-xs">
              <Plus className="w-4 h-4" />
              Thêm khu vực
            </button>
          )}
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-4 text-xs font-medium">
        <span className="flex items-center gap-1.5">
          <span className="w-3.5 h-3.5 rounded bg-emerald-400" /> Còn trống
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3.5 h-3.5 rounded bg-rose-500" /> Đang có xe
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-3.5 h-3.5 rounded bg-slate-400" /> Đang bảo trì
        </span>
      </div>

      {lots.map((lot) => (
        <div key={lot.id} className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">{lot.name}</h2>
              <p className="text-xs text-slate-500">{lot.address}</p>
            </div>
          </div>

          <div className="space-y-5">
            {lot.zones.map((z: any) => {
              const filteredSpots = filterStatus
                ? z.spots.filter((s: any) => s.status === filterStatus)
                : z.spots
              return (
                <div key={z.id} className="card p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-slate-900 dark:text-white">
                        {z.name} <span className="text-xs font-normal text-slate-500">({z.floor})</span>
                      </h3>
                      <p className="text-xs text-slate-500">Loại xe: {vehicleTypeLabel(z.vehicle_type)}</p>
                    </div>
                    <div className="flex gap-2 text-xs">
                      <span className="badge bg-emerald-100 text-emerald-800">Trống: {z.available_count}</span>
                      <span className="badge bg-rose-100 text-rose-800">Đang dùng: {z.occupied_count}</span>
                      <span className="badge bg-slate-200 text-slate-700">Bảo trì: {z.maintenance_count}</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-5 lg:grid-cols-8 gap-3">
                    {filteredSpots.map((sp: any) => (
                      <button
                        key={sp.id}
                        onClick={() => setSelectedSpot(sp)}
                        className={`p-3 rounded-xl border-2 text-left transition-all ${spotColor(sp.status)}`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-bold text-sm">{sp.spot_code}</span>
                          {sp.vehicle_type === 'CAR' ? (
                            <Car className="w-4 h-4 opacity-70" />
                          ) : (
                            <Bike className="w-4 h-4 opacity-70" />
                          )}
                        </div>
                        <p className="text-[11px] font-semibold truncate">
                          {sp.active_session
                            ? sp.active_session.plate_number
                            : sp.status === 'MAINTENANCE'
                            ? 'Bảo trì'
                            : 'Trống'}
                        </p>
                      </button>
                    ))}
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      ))}

      {/* Spot detail modal */}
      <Modal
        open={!!selectedSpot}
        title={`Chi tiết vị trí ${selectedSpot?.spot_code || ''}`}
        onClose={() => setSelectedSpot(null)}
      >
        {selectedSpot && (
          <div className="space-y-4 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Trạng thái:</span>
              <StatusBadge status={selectedSpot.status} />
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-500">Loại xe:</span>
              <span className="font-semibold">{vehicleTypeLabel(selectedSpot.vehicle_type)}</span>
            </div>
            {selectedSpot.active_session && (
              <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-950/40 space-y-1">
                <p className="font-bold text-rose-900 dark:text-rose-200">
                  Xe đang đỗ: {selectedSpot.active_session.plate_number}
                </p>
                <p className="text-xs text-rose-700 dark:text-rose-300">
                  Mã phiên: {selectedSpot.active_session.session_code}
                </p>
                <p className="text-xs text-rose-700 dark:text-rose-300">
                  Giờ vào: {formatDateTime(selectedSpot.active_session.entry_time)}
                </p>
              </div>
            )}
            {!selectedSpot.active_session && (
              <button
                onClick={() => toggleMaintenance(selectedSpot)}
                className={selectedSpot.status === 'MAINTENANCE' ? 'btn-primary w-full' : 'btn-secondary w-full'}
              >
                {selectedSpot.status === 'MAINTENANCE' ? (
                  <>
                    <CheckCircle2 className="w-4 h-4" /> Mở lại vị trí (Sẵn sàng)
                  </>
                ) : (
                  <>
                    <Wrench className="w-4 h-4" /> Khóa vị trí để bảo trì
                  </>
                )}
              </button>
            )}
          </div>
        )}
      </Modal>

      {/* Add zone modal */}
      <Modal open={zoneModal} title="Thêm khu vực bãi đỗ mới" onClose={() => setZoneModal(false)}>
        <form onSubmit={handleCreateZone} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Mã khu vực *</label>
              <input
                required
                value={zoneForm.code}
                onChange={(e) => setZoneForm({ ...zoneForm, code: e.target.value.toUpperCase() })}
                placeholder="VD: D"
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Tầng</label>
              <input
                value={zoneForm.floor}
                onChange={(e) => setZoneForm({ ...zoneForm, floor: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Tên khu vực *</label>
            <input
              required
              value={zoneForm.name}
              onChange={(e) => setZoneForm({ ...zoneForm, name: e.target.value })}
              placeholder="Khu D - Ô tô mở rộng"
              className="input-field"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Loại xe</label>
              <select
                value={zoneForm.vehicle_type}
                onChange={(e) => setZoneForm({ ...zoneForm, vehicle_type: e.target.value })}
                className="input-field"
              >
                <option value="MOTORBIKE">Xe máy</option>
                <option value="CAR">Ô tô</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Số vị trí đỗ</label>
              <input
                type="number"
                min={1}
                max={100}
                value={zoneForm.capacity}
                onChange={(e) => setZoneForm({ ...zoneForm, capacity: Number(e.target.value) })}
                className="input-field"
              />
            </div>
          </div>
          <button type="submit" className="btn-primary w-full">
            Tạo khu vực & Sinh vị trí tự động
          </button>
        </form>
      </Modal>
    </div>
  )
}

