import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ShieldCheck, Lock, User, ArrowRight, Eye, EyeOff } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useToast } from '../contexts/ToastContext'
import { getErrorMessage } from '../api/client'

export const LoginPage: React.FC = () => {
  const { login } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPwd, setShowPwd] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!username.trim() || !password) {
      setError('Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.')
      return
    }
    setLoading(true)
    try {
      await login(username.trim(), password)
      showToast('Đăng nhập thành công!', 'success')
      navigate('/', { replace: true })
    } catch (err) {
      setError(getErrorMessage(err, 'Đăng nhập thất bại.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-slate-50 dark:bg-slate-950">
      {/* Left branding panel */}
      <div className="hidden lg:flex flex-col justify-between p-12 bg-gradient-to-br from-brand-950 via-brand-900 to-brand-800 text-white relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 rounded-full bg-brand-500/20 blur-3xl" />
        <div className="absolute -left-24 -bottom-24 w-96 h-96 rounded-full bg-sky-500/20 blur-3xl" />

        <div className="relative flex items-center gap-3">
          <div className="w-11 h-11 rounded-2xl bg-brand-600 flex items-center justify-center shadow-lg">
            <ShieldCheck className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">SmartParking AI</h1>
            <p className="text-xs text-brand-200">Computer Vision Parking Management</p>
          </div>
        </div>

        <div className="relative space-y-6 max-w-lg">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-xs font-medium text-brand-100">
            YOLO11n + PaddleOCR V2 • SQLite Real-Time
          </span>
          <h2 className="text-4xl font-extrabold leading-tight">
            Giám sát & Quản lý Bãi đỗ xe Thông minh
          </h2>
          <p className="text-brand-100/90 text-sm leading-relaxed">
            Hệ thống nhận diện biển số tự động 1 dòng & 2 dòng, kiểm soát xe vào/ra theo thời gian thực,
            tính phí minh bạch và quản trị doanh thu toàn diện.
          </p>
          <div className="grid grid-cols-3 gap-4 pt-4">
            <div className="p-4 rounded-2xl bg-white/10 backdrop-blur">
              <p className="text-2xl font-bold">2-Stage</p>
              <p className="text-xs text-brand-200 mt-1">YOLO11n & OCR</p>
            </div>
            <div className="p-4 rounded-2xl bg-white/10 backdrop-blur">
              <p className="text-2xl font-bold">RBAC</p>
              <p className="text-xs text-brand-200 mt-1">Admin / Manager / Staff</p>
            </div>
            <div className="p-4 rounded-2xl bg-white/10 backdrop-blur">
              <p className="text-2xl font-bold">100%</p>
              <p className="text-xs text-brand-200 mt-1">Dữ liệu thực SQLite</p>
            </div>
          </div>
        </div>

        <p className="relative text-xs text-brand-300">
          © 2026 SmartParking AI — Đồ án Tốt nghiệp Ứng dụng Thị giác Máy tính
        </p>
      </div>

      {/* Right login form */}
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-8">
          <div className="text-center lg:text-left">
            <div className="lg:hidden inline-flex items-center gap-2 mb-4">
              <div className="w-10 h-10 rounded-xl bg-brand-700 flex items-center justify-center text-white">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <span className="font-bold text-lg">SmartParking AI</span>
            </div>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Đăng nhập hệ thống</h2>
            <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
              Nhập thông tin tài khoản nhân sự được cấp để vận hành bãi đỗ xe.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="card p-6 sm:p-8 space-y-5">
            {error && (
              <div className="p-3.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
                {error}
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                Tên đăng nhập
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Nhập tên đăng nhập (vd: admin)"
                  className="input-field pl-10"
                  autoComplete="username"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                Mật khẩu
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPwd ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Nhập mật khẩu"
                  className="input-field pl-10 pr-10"
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  onClick={() => setShowPwd((s) => !s)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                >
                  {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? 'Đang xác thực...' : 'Đăng nhập'}
              <ArrowRight className="w-4 h-4" />
            </button>

            <div className="pt-4 border-t border-slate-200 dark:border-slate-800">
              <p className="text-xs font-medium text-slate-500 mb-2">Tài khoản mặc định (môi trường nội bộ):</p>
              <div className="grid grid-cols-3 gap-2">
                {[
                  { u: 'admin', p: 'Admin@123', label: 'Admin' },
                  { u: 'manager', p: 'Manager@123', label: 'Quản lý' },
                  { u: 'staff', p: 'Staff@123', label: 'Nhân viên' },
                ].map((acc) => (
                  <button
                    key={acc.u}
                    type="button"
                    onClick={() => {
                      setUsername(acc.u)
                      setPassword(acc.p)
                    }}
                    className="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-brand-50 dark:bg-slate-800 dark:hover:bg-slate-700 text-xs font-medium text-slate-700 dark:text-slate-200 transition"
                  >
                    {acc.label}
                  </button>
                ))}
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

