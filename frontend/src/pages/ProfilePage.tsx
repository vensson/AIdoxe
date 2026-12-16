import React, { useState } from 'react'
import { Save, KeyRound } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { roleLabel } from '../utils/format'

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth()
  const { showToast } = useToast()

  const [fullName, setFullName] = useState(user?.full_name || '')
  const [email, setEmail] = useState(user?.email || '')
  const [phone, setPhone] = useState(user?.phone || '')
  const [saving, setSaving] = useState(false)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [changingPwd, setChangingPwd] = useState(false)

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.put('/api/auth/profile', { full_name: fullName, email, phone })
      await refreshUser()
      showToast('Đã cập nhật hồ sơ cá nhân.', 'success')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setChangingPwd(true)
    try {
      await api.post('/api/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      })
      showToast('Đổi mật khẩu thành công!', 'success')
      setCurrentPassword('')
      setNewPassword('')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setChangingPwd(false)
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Hồ sơ Cá nhân</h1>
        <p className="text-sm text-slate-500">
          Tài khoản: <b>{user?.username}</b> • Vai trò: <b>{roleLabel(user?.role)}</b>
        </p>
      </div>

      <form onSubmit={handleUpdateProfile} className="card p-6 space-y-4">
        <h3 className="font-bold">Thông tin tài khoản</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Họ và tên</label>
            <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input-field" />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Số điện thoại</label>
            <input value={phone} onChange={(e) => setPhone(e.target.value)} className="input-field" />
          </div>
        </div>
        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="w-4 h-4" />
          {saving ? 'Đang lưu...' : 'Cập nhật hồ sơ'}
        </button>
      </form>

      <form onSubmit={handleChangePassword} className="card p-6 space-y-4">
        <h3 className="font-bold flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-brand-600" />
          Đổi mật khẩu
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Mật khẩu hiện tại</label>
            <input
              required
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Mật khẩu mới (tối thiểu 6 ký tự)</label>
            <input
              required
              minLength={6}
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="input-field"
            />
          </div>
        </div>
        <button type="submit" disabled={changingPwd} className="btn-primary">
          {changingPwd ? 'Đang xử lý...' : 'Đổi mật khẩu'}
        </button>
      </form>
    </div>
  )
}

