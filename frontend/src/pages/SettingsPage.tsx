import React, { useEffect, useState } from 'react'
import { Save } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { LoadingSkeleton } from '../components/UI'

export const SettingsPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [values, setValues] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/settings')
      const list = res.data.items || []
      setItems(list)
      const map: Record<string, string> = {}
      list.forEach((r: any) => {
        map[r.key] = r.value
      })
      setValues(map)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.put('/api/settings', { settings: values })
      showToast('Đã lưu cài đặt hệ thống.', 'success')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSkeleton rows={5} />

  const categories = Array.from(new Set(items.map((i) => i.category)))

  return (
    <form onSubmit={handleSave} className="space-y-6 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Cài đặt Hệ thống</h1>
          <p className="text-sm text-slate-500">Thông tin bãi đỗ, ngưỡng nhận diện AI, lưu ảnh và thông số vận hành.</p>
        </div>
        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="w-4 h-4" />
          {saving ? 'Đang lưu...' : 'Lưu cài đặt'}
        </button>
      </div>

      {categories.map((cat) => (
        <div key={cat} className="card p-6 space-y-4">
          <h3 className="font-bold text-sm uppercase tracking-wider text-brand-700 dark:text-brand-300">{cat}</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {items
              .filter((i) => i.category === cat)
              .map((item) => (
                <div key={item.key}>
                  <label className="block text-xs font-semibold mb-1">{item.description || item.key}</label>
                  {item.value_type === 'BOOL' ? (
                    <select
                      value={values[item.key] || 'false'}
                      onChange={(e) => setValues({ ...values, [item.key]: e.target.value })}
                      className="input-field"
                    >
                      <option value="true">Bật (True)</option>
                      <option value="false">Tắt (False)</option>
                    </select>
                  ) : (
                    <input
                      type={item.value_type === 'FLOAT' || item.value_type === 'INT' ? 'number' : 'text'}
                      step={item.value_type === 'FLOAT' ? '0.01' : undefined}
                      value={values[item.key] ?? ''}
                      onChange={(e) => setValues({ ...values, [item.key]: e.target.value })}
                      className="input-field"
                    />
                  )}
                </div>
              ))}
          </div>
        </div>
      ))}
    </form>
  )
}

