import React, { useEffect, useState } from 'react'
import { Plus, Edit2, Calculator } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { PricingRule } from '../types'
import { LoadingSkeleton, Modal } from '../components/UI'
import { formatVND, pricingModeLabel, vehicleTypeLabel } from '../utils/format'

export const PricingPage: React.FC = () => {
  const { hasRole } = useAuth()
  const { showToast } = useToast()
  const [rules, setRules] = useState<PricingRule[]>([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<PricingRule | null>(null)
  const [form, setForm] = useState({
    name: '',
    vehicle_type: 'MOTORBIKE',
    pricing_mode: 'HOURLY',
    base_price: 5000,
    hourly_price: 3000,
    first_hours_included: 2,
    overnight_price: 15000,
    daily_price: 25000,
    max_daily_price: 25000,
    rounding_rule: 'CEIL_HOUR',
    grace_period_minutes: 15,
    is_default: false,
    is_active: true,
    description: '',
  })

  const [simRuleId, setSimRuleId] = useState<number>(0)
  const [simMinutes, setSimMinutes] = useState<number>(150)
  const [simResult, setSimResult] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/pricing')
      const list = res.data.items || []
      setRules(list)
      if (list.length && !simRuleId) setSimRuleId(list[0].id)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm({
      name: '',
      vehicle_type: 'MOTORBIKE',
      pricing_mode: 'HOURLY',
      base_price: 5000,
      hourly_price: 3000,
      first_hours_included: 2,
      overnight_price: 15000,
      daily_price: 25000,
      max_daily_price: 25000,
      rounding_rule: 'CEIL_HOUR',
      grace_period_minutes: 15,
      is_default: false,
      is_active: true,
      description: '',
    })
    setModalOpen(true)
  }

  const openEdit = (r: PricingRule) => {
    setEditing(r)
    setForm({
      name: r.name,
      vehicle_type: r.vehicle_type,
      pricing_mode: r.pricing_mode,
      base_price: r.base_price,
      hourly_price: r.hourly_price,
      first_hours_included: r.first_hours_included,
      overnight_price: r.overnight_price,
      daily_price: r.daily_price,
      max_daily_price: r.max_daily_price || 0,
      rounding_rule: r.rounding_rule,
      grace_period_minutes: r.grace_period_minutes,
      is_default: r.is_default,
      is_active: r.is_active,
      description: r.description || '',
    })
    setModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const payload = { ...form, max_daily_price: form.max_daily_price || null }
      if (editing) {
        await api.put(`/api/pricing/${editing.id}`, payload)
        showToast('Đã cập nhật bảng giá.', 'success')
      } else {
        await api.post('/api/pricing', payload)
        showToast('Đã tạo bảng giá mới.', 'success')
      }
      setModalOpen(false)
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const runSimulate = async () => {
    if (!simRuleId) return
    try {
      const res = await api.get('/api/pricing/simulate', {
        params: { rule_id: simRuleId, duration_minutes: simMinutes },
      })
      setSimResult(res.data)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  if (loading) return <LoadingSkeleton rows={5} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quản lý Bảng giá</h1>
          <p className="text-sm text-slate-500">
            Cấu hình giá xe máy, ô tô theo giờ/lượt/ngày/qua đêm, quy tắc làm tròn và mức trần tối đa.
          </p>
        </div>
        {hasRole(['ADMIN', 'MANAGER']) && (
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" />
            Thêm bảng giá
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {rules.map((r) => (
          <div key={r.id} className="card p-5 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-bold text-slate-900 dark:text-white">{r.name}</h3>
                  {r.is_default && (
                    <span className="badge bg-brand-100 text-brand-800 dark:bg-brand-900/50 dark:text-brand-200">
                      Mặc định
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  {vehicleTypeLabel(r.vehicle_type)} • {pricingModeLabel(r.pricing_mode)} • Miễn phí {r.grace_period_minutes} phút đầu
                </p>
              </div>
              {hasRole(['ADMIN', 'MANAGER']) && (
                <button onClick={() => openEdit(r)} className="btn-secondary py-1.5 px-2.5 text-xs">
                  <Edit2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
            <div className="grid grid-cols-3 gap-2 text-xs pt-2 border-t border-slate-100 dark:border-slate-800">
              <div>
                <p className="text-slate-500">Giá cơ bản</p>
                <p className="font-bold text-sm">{formatVND(r.base_price)}</p>
              </div>
              <div>
                <p className="text-slate-500">Giá mỗi giờ thêm</p>
                <p className="font-bold text-sm">{formatVND(r.hourly_price)}</p>
              </div>
              <div>
                <p className="text-slate-500">Trần ngày</p>
                <p className="font-bold text-sm">{r.max_daily_price ? formatVND(r.max_daily_price) : 'Không giới hạn'}</p>
              </div>
            </div>
            {r.description && <p className="text-xs text-slate-500">{r.description}</p>}
          </div>
        ))}
      </div>

      {/* Live Fee Simulator */}
      <div className="card p-5 space-y-4">
        <h3 className="font-bold flex items-center gap-2 text-sm">
          <Calculator className="w-4 h-4 text-brand-600" />
          Công cụ tính thử phí gửi xe
        </h3>
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[220px]">
            <label className="block text-xs font-semibold mb-1">Chọn bảng giá</label>
            <select
              value={simRuleId}
              onChange={(e) => setSimRuleId(Number(e.target.value))}
              className="input-field"
            >
              {rules.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name} ({vehicleTypeLabel(r.vehicle_type)})
                </option>
              ))}
            </select>
          </div>
          <div className="w-44">
            <label className="block text-xs font-semibold mb-1">Thời gian gửi (phút)</label>
            <input
              type="number"
              min={1}
              value={simMinutes}
              onChange={(e) => setSimMinutes(Number(e.target.value))}
              className="input-field"
            />
          </div>
          <button onClick={runSimulate} className="btn-primary">
            Tính thử
          </button>
          {simResult && (
            <div className="px-4 py-2 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-200 text-sm font-bold">
              Kết quả: {formatVND(simResult.final_fee)}
            </div>
          )}
        </div>
      </div>

      <Modal open={modalOpen} title={editing ? 'Sửa bảng giá' : 'Thêm bảng giá mới'} onClose={() => setModalOpen(false)} maxWidth="max-w-xl">
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Tên bảng giá *</label>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input-field" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Loại xe</label>
              <select
                value={form.vehicle_type}
                onChange={(e) => setForm({ ...form, vehicle_type: e.target.value })}
                className="input-field"
                disabled={!!editing}
              >
                <option value="MOTORBIKE">Xe máy</option>
                <option value="CAR">Ô tô</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Chế độ tính phí</label>
              <select
                value={form.pricing_mode}
                onChange={(e) => setForm({ ...form, pricing_mode: e.target.value })}
                className="input-field"
              >
                <option value="HOURLY">Theo giờ</option>
                <option value="PER_TURN">Theo lượt</option>
                <option value="DAILY">Theo ngày</option>
                <option value="OVERNIGHT">Qua đêm</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Giá cơ bản (VNĐ)</label>
              <input type="number" value={form.base_price} onChange={(e) => setForm({ ...form, base_price: Number(e.target.value) })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Giá giờ thêm</label>
              <input type="number" value={form.hourly_price} onChange={(e) => setForm({ ...form, hourly_price: Number(e.target.value) })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Số giờ đầu gồm</label>
              <input type="number" value={form.first_hours_included} onChange={(e) => setForm({ ...form, first_hours_included: Number(e.target.value) })} className="input-field" />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Trần tối đa/ngày</label>
              <input type="number" value={form.max_daily_price} onChange={(e) => setForm({ ...form, max_daily_price: Number(e.target.value) })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Miễn phí đầu (phút)</label>
              <input type="number" value={form.grace_period_minutes} onChange={(e) => setForm({ ...form, grace_period_minutes: Number(e.target.value) })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Làm tròn</label>
              <select value={form.rounding_rule} onChange={(e) => setForm({ ...form, rounding_rule: e.target.value })} className="input-field">
                <option value="CEIL_HOUR">Làm tròn lên 1 giờ</option>
                <option value="CEIL_30MIN">Làm tròn lên 30 phút</option>
                <option value="EXACT_MINUTE">Chính xác theo phút</option>
              </select>
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.is_default} onChange={(e) => setForm({ ...form, is_default: e.target.checked })} />
            Đặt làm bảng giá mặc định cho loại xe này
          </label>
          <button type="submit" className="btn-primary w-full">
            Lưu bảng giá
          </button>
        </form>
      </Modal>
    </div>
  )
}

