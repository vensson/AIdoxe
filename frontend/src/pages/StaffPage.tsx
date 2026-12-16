import React, { useEffect, useState } from 'react'
import { Plus, Lock, Unlock, History } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { LoadingSkeleton, Modal } from '../components/UI'
import { formatDateTime, roleLabel } from '../utils/format'

export const StaffPage: React.FC = () => {
  const { hasRole } = useAuth()
  const { showToast } = useToast()
  const [users, setUsers] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [activity, setActivity] = useState<{ user: any; logs: any[] } | null>(null)
  const [form, setForm] = useState({
    username: '',
    full_name: '',
    email: '',
    phone: '',
    role: 'STAFF',
    password: '',
  })

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/users')
      setUsers(res.data.items || [])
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
      await api.post('/api/users', form)
      showToast('Đã tạo tài khoản nhân viên mới.', 'success')
      setModalOpen(false)
      setForm({ username: '', full_name: '', email: '', phone: '', role: 'STAFF', password: '' })
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const toggleActive = async (u: any) => {
    try {
      await api.put(`/api/users/${u.id}`, { is_active: !u.is_active })
      showToast(`Đã ${u.is_active ? 'khóa' : 'mở khóa'} tài khoản ${u.username}.`, 'success')
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const changeRole = async (u: any, role: string) => {
    try {
      await api.put(`/api/users/${u.id}`, { role })
      showToast(`Đã đổi quyền ${u.username} thành ${roleLabel(role)}.`, 'success')
      load()
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  const viewActivity = async (u: any) => {
    try {
      const res = await api.get(`/api/users/${u.id}/activity`)
      setActivity({ user: u, logs: res.data.items || [] })
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  if (loading) return <LoadingSkeleton rows={5} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Quản lý Nhân viên & Phân quyền</h1>
          <p className="text-sm text-slate-500">Quản trị tài khoản ADMIN, MANAGER, STAFF và theo dõi lịch sử thao tác.</p>
        </div>
        {hasRole(['ADMIN']) && (
          <button onClick={() => setModalOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" />
            Tạo tài khoản
          </button>
        )}
      </div>

      <div className="card p-5 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <th className="py-2.5 pr-4">Tên đăng nhập</th>
              <th className="py-2.5 pr-4">Họ tên</th>
              <th className="py-2.5 pr-4">Email / SĐT</th>
              <th className="py-2.5 pr-4">Vai trò</th>
              <th className="py-2.5 pr-4">Đăng nhập cuối</th>
              <th className="py-2.5 pr-4">Trạng thái</th>
              <th className="py-2.5 text-right">Thao tác</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-3 pr-4 font-bold">{u.username}</td>
                <td className="py-3 pr-4">{u.full_name}</td>
                <td className="py-3 pr-4 text-xs text-slate-500">
                  {u.email || '—'}
                  {u.phone && <div>{u.phone}</div>}
                </td>
                <td className="py-3 pr-4">
                  {hasRole(['ADMIN']) ? (
                    <select
                      value={u.role}
                      onChange={(e) => changeRole(u, e.target.value)}
                      className="input-field py-1 px-2 text-xs w-auto"
                    >
                      <option value="ADMIN">Quản trị viên</option>
                      <option value="MANAGER">Quản lý</option>
                      <option value="STAFF">Nhân viên</option>
                    </select>
                  ) : (
                    roleLabel(u.role)
                  )}
                </td>
                <td className="py-3 pr-4 text-xs text-slate-500">{formatDateTime(u.last_login_at)}</td>
                <td className="py-3 pr-4">
                  <span className={`badge ${u.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'}`}>
                    {u.is_active ? 'Đang hoạt động' : 'Đã khóa'}
                  </span>
                </td>
                <td className="py-3 text-right space-x-1">
                  <button onClick={() => viewActivity(u)} className="btn-secondary py-1 px-2 text-xs" title="Lịch sử thao tác">
                    <History className="w-3.5 h-3.5" />
                  </button>
                  {hasRole(['ADMIN']) && (
                    <button onClick={() => toggleActive(u)} className="btn-secondary py-1 px-2 text-xs" title={u.is_active ? 'Khóa' : 'Mở khóa'}>
                      {u.is_active ? <Lock className="w-3.5 h-3.5 text-rose-600" /> : <Unlock className="w-3.5 h-3.5 text-emerald-600" />}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={modalOpen} title="Tạo tài khoản nhân viên" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Tên đăng nhập *</label>
              <input required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Vai trò</label>
              <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} className="input-field">
                <option value="STAFF">Nhân viên (STAFF)</option>
                <option value="MANAGER">Quản lý (MANAGER)</option>
                <option value="ADMIN">Quản trị viên (ADMIN)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Họ và tên *</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="input-field" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Email</label>
              <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="input-field" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Số điện thoại</label>
              <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="input-field" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Mật khẩu khởi tạo * (tối thiểu 6 ký tự)</label>
            <input required minLength={6} type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} className="input-field" />
          </div>
          <button type="submit" className="btn-primary w-full">
            Tạo tài khoản
          </button>
        </form>
      </Modal>

      <Modal open={!!activity} title={`Hoạt động gần đây — ${activity?.user?.full_name || ''}`} onClose={() => setActivity(null)} maxWidth="max-w-2xl">
        {activity && (
          <div className="space-y-2 max-h-96 overflow-y-auto text-xs">
            {activity.logs.length === 0 ? (
              <p className="text-slate-500 py-6 text-center">Chưa có hoạt động nào.</p>
            ) : (
              activity.logs.map((l) => (
                <div key={l.id} className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800 flex justify-between gap-2">
                  <div>
                    <span className="font-bold text-brand-700 dark:text-brand-300">{l.action}</span>
                    {l.details_json && <p className="text-slate-500 mt-0.5 break-all">{l.details_json}</p>}
                  </div>
                  <span className="text-slate-400 shrink-0">{formatDateTime(l.created_at)}</span>
                </div>
              ))
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}

