import React, { useEffect, useState } from 'react'
import { Plus, Search, Edit2, History } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { EmptyState, LoadingSkeleton, Modal, Pagination, StatusBadge } from '../components/UI'
import { formatDateTime, formatVND, vehicleTypeLabel } from '../utils/format'

export const VehiclesPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [vtype, setVtype] = useState('')
  const [loading, setLoading] = useState(true)

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [form, setForm] = useState({
    plate_number: '',
    vehicle_type: 'MOTORBIKE',
    owner_name: '',
    owner_phone: '',
    color: '',
    notes: '',
    status: 'ACTIVE',
  })
  const [historyData, setHistoryData] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/vehicles', {
        params: { search: search || undefined, vehicle_type: vtype || undefined, page, page_size: 15 },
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
  }, [page, vtype])

  const openCreate = () => {
    setEditing(null)
    setForm({
      plate_number: '',
      vehicle_type: 'MOTORBIKE',
      owner_name: '',
      owner_phone: '',
      color: '',
      notes: '',
      status: 'ACTIVE',
    })
    setModalOpen(true)
  }

  const openEdit = (v: any) => {
    setEditing(v)
    setForm({
      plate_number: v.plate_number,
      vehicle_type: v.vehicle_type,
      owner_name: v.owner_name || '',
      owner_phone: v.owner_phone || '',
      color: v.color || '',
      notes: v.notes || '',
      status: v.status || 'ACTIVE',
    })
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      if (editing) {
        await api.put(`/api/vehicles/${editing.id}`, form)
        showToast('Đã cập nhật thông tin phương tiện.', 'success')
      } else {
        await api.post('/api/vehicles', form)
        showToast('Đã thêm phương tiện mới.', 'success')
      }
      setModalOpen(false)
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const openHistory = async (v: any) => {
    try {
      const res = await api.get(`/api/vehicles/${v.id}/history`)
      setHistoryData(res.data)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quản lý Phương tiện</h1>
          <p className="text-sm text-slate-500">Danh bạ biển số, thông tin chủ xe và lịch sử gửi xe.</p>
        </div>
        <button onClick={openCreate} className="btn-primary">
          <Plus className="w-4 h-4" />
          Thêm phương tiện
        </button>
      </div>

      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())}
            placeholder="Tìm theo biển số, tên chủ xe, SĐT..."
            className="input-field pl-10"
          />
        </div>
        <select
          value={vtype}
          onChange={(e) => {
            setVtype(e.target.value)
            setPage(1)
          }}
          className="input-field w-auto"
        >
          <option value="">Tất cả loại xe</option>
          <option value="MOTORBIKE">Xe máy</option>
          <option value="CAR">Ô tô</option>
        </select>
        <button onClick={() => (setPage(1), load())} className="btn-secondary">
          Tìm kiếm
        </button>
      </div>

      <div className="card p-5">
        {loading ? (
          <LoadingSkeleton rows={6} />
        ) : items.length === 0 ? (
          <EmptyState title="Chưa có phương tiện nào" description="Thêm phương tiện mới hoặc tiếp nhận xe vào bãi." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-4">Biển số</th>
                    <th className="py-2.5 pr-4">Loại xe</th>
                    <th className="py-2.5 pr-4">Chủ xe</th>
                    <th className="py-2.5 pr-4">SĐT</th>
                    <th className="py-2.5 pr-4">Màu sắc</th>
                    <th className="py-2.5 pr-4">Số lượt gửi</th>
                    <th className="py-2.5 pr-4">Trạng thái</th>
                    <th className="py-2.5 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {items.map((v) => (
                    <tr key={v.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                      <td className="py-3 pr-4 font-bold">{v.plate_number}</td>
                      <td className="py-3 pr-4">{vehicleTypeLabel(v.vehicle_type)}</td>
                      <td className="py-3 pr-4">{v.owner_name || '—'}</td>
                      <td className="py-3 pr-4">{v.owner_phone || '—'}</td>
                      <td className="py-3 pr-4">{v.color || '—'}</td>
                      <td className="py-3 pr-4 font-semibold">{v.session_count}</td>
                      <td className="py-3 pr-4">
                        <StatusBadge status={v.active_session_id ? 'ACTIVE' : v.status} />
                      </td>
                      <td className="py-3 text-right space-x-1">
                        <button onClick={() => openHistory(v)} className="btn-secondary py-1 px-2 text-xs">
                          <History className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={() => openEdit(v)} className="btn-secondary py-1 px-2 text-xs">
                          <Edit2 className="w-3.5 h-3.5" />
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

      <Modal open={modalOpen} title={editing ? 'Sửa phương tiện' : 'Thêm phương tiện mới'} onClose={() => setModalOpen(false)}>
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Biển số *</label>
              <input
                required
                value={form.plate_number}
                onChange={(e) => setForm({ ...form, plate_number: e.target.value.toUpperCase() })}
                className="input-field uppercase"
                placeholder="29H1-123.45"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Loại xe</label>
              <select
                value={form.vehicle_type}
                onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
                className="input-field"
              >
                <option value="MOTORBIKE">Xe máy</option>
                <option value="CAR">Ô tô</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Tên chủ xe</label>
              <input
                value={form.owner_name}
                onChange={(e) => setForm({ ...form, owner_name: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Số điện thoại</label>
              <input
                value={form.owner_phone}
                onChange={(e) => setForm({ ...form, owner_phone: e.target.value })}
                className="input-field"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Màu sắc</label>
              <input
                value={form.color}
                onChange={(e) => setForm({ ...form, color: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Trạng thái</label>
              <select
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
                className="input-field"
              >
                <option value="ACTIVE">Bình thường</option>
                <option value="VIP">Khách VIP</option>
                <option value="BLACKLISTED">Cảnh báo</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn-primary w-full">
            Lưu phương tiện
          </button>
        </form>
      </Modal>

      <Modal
        open={!!historyData}
        title={`Lịch sử gửi xe — ${historyData?.vehicle?.plate_number || ''}`}
        onClose={() => setHistoryData(null)}
        maxWidth="max-w-2xl"
      >
        {historyData && (
          <div className="space-y-3">
            {historyData.sessions.length === 0 ? (
              <EmptyState title="Chưa có lượt gửi xe nào" />
            ) : (
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b text-slate-500">
                    <th className="py-2">Mã phiên</th>
                    <th className="py-2">Giờ vào</th>
                    <th className="py-2">Giờ ra</th>
                    <th className="py-2">Phí</th>
                    <th className="py-2">Trạng thái</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {historyData.sessions.map((s: any) => (
                    <tr key={s.id}>
                      <td className="py-2 font-mono">{s.session_code}</td>
                      <td className="py-2">{formatDateTime(s.entry_time)}</td>
                      <td className="py-2">{formatDateTime(s.exit_time)}</td>
                      <td className="py-2 font-semibold">{formatVND(s.final_fee)}</td>
                      <td className="py-2">
                        <StatusBadge status={s.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}

