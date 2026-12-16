import React, { useEffect, useState } from 'react'
import { Plus, Power, Video } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { CameraItem } from '../types'
import { LoadingSkeleton, Modal, StatusBadge } from '../components/UI'
import { formatDateTime } from '../utils/format'

export const CamerasPage: React.FC = () => {
  const { showToast } = useToast()
  const [cameras, setCameras] = useState<CameraItem[]>([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState({
    code: '',
    name: '',
    camera_type: 'WEBCAM',
    gate_role: 'ENTRY',
    source_uri: '0',
    notes: '',
  })

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/cameras')
      setCameras(res.data.items || [])
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.post('/api/cameras', form)
      showToast('Đã thêm camera mới.', 'success')
      setModalOpen(false)
      setForm({ code: '', name: '', camera_type: 'WEBCAM', gate_role: 'ENTRY', source_uri: '0', notes: '' })
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const toggleCamera = async (c: CameraItem) => {
    try {
      await api.put(`/api/cameras/${c.id}`, { is_enabled: !c.is_enabled })
      showToast(`Đã ${!c.is_enabled ? 'bật' : 'tắt'} camera ${c.name}.`, 'success')
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  if (loading) return <LoadingSkeleton rows={4} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quản lý Camera</h1>
          <p className="text-sm text-slate-500">Cấu hình danh sách Webcam / RTSP cho cổng vào và cổng ra.</p>
        </div>
        <button onClick={() => setModalOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" />
          Thêm Camera
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {cameras.map((c) => (
          <div key={c.id} className="card p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2.5">
                <div className="p-2.5 rounded-xl bg-brand-50 dark:bg-brand-950/60 text-brand-700 dark:text-brand-300">
                  <Video className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-sm">{c.name}</h3>
                  <p className="text-xs text-slate-500 font-mono">{c.code}</p>
                </div>
              </div>
              <StatusBadge status={c.status} />
            </div>
            <div className="text-xs space-y-1 text-slate-600 dark:text-slate-400">
              <p>Loại: <b>{c.camera_type}</b> • Làn: <b>{c.gate_role}</b></p>
              <p>Nguồn: <code className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">{c.source_uri}</code></p>
              <p>Lần quét gần nhất: {formatDateTime(c.last_recognition_at)}</p>
            </div>
            <button onClick={() => toggleCamera(c)} className={c.is_enabled ? 'btn-secondary w-full text-xs' : 'btn-primary w-full text-xs'}>
              <Power className="w-3.5 h-3.5" />
              {c.is_enabled ? 'Đang bật (Nhấn để tắt)' : 'Đang tắt (Nhấn để bật)'}
            </button>
          </div>
        ))}
      </div>

      <Modal open={modalOpen} title="Thêm Camera mới" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Mã camera *</label>
              <input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} placeholder="CAM-IN-02" className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Nguồn (0, 1, rtsp://...)</label>
              <input required value={form.source_uri} onChange={(e) => setForm({ ...form, source_uri: e.target.value })} className="input-field" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Tên camera *</label>
            <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Camera Cổng Vào 02" className="input-field" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Loại camera</label>
              <select value={form.camera_type} onChange={(e) => setForm({ ...form, camera_type: e.target.value })} className="input-field">
                <option value="WEBCAM">WEBCAM</option>
                <option value="RTSP">RTSP</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Vai trò làn</label>
              <select value={form.gate_role} onChange={(e) => setForm({ ...form, gate_role: e.target.value })} className="input-field">
                <option value="ENTRY">Cổng vào (ENTRY)</option>
                <option value="EXIT">Cổng ra (EXIT)</option>
                <option value="BOTH">Cả hai (BOTH)</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn-primary w-full">
            Lưu Camera
          </button>
        </form>
      </Modal>
    </div>
  )
}

