import React, { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard,
  Camera,
  LogIn,
  LogOut,
  Map,
  Car,
  History,
  Tag,
  CreditCard,
  BarChart3,
  Video,
  Users,
  ScanLine,
  FileText,
  Settings,
  UserCircle,
  Moon,
  Sun,
  Menu,
  X,
  ShieldCheck,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { roleLabel } from '../utils/format'
import { UserRole } from '../types'

interface NavItem {
  to: string
  label: string
  icon: React.ReactNode
  roles?: UserRole[]
  group: string
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Tổng quan', icon: <LayoutDashboard className="w-4 h-4" />, group: 'Vận hành' },
  { to: '/camera-monitor', label: 'Giám sát Camera AI', icon: <Camera className="w-4 h-4" />, group: 'Vận hành' },
  { to: '/entry', label: 'Xe vào bãi', icon: <LogIn className="w-4 h-4" />, group: 'Vận hành' },
  { to: '/exit', label: 'Xe ra & Thu phí', icon: <LogOut className="w-4 h-4" />, group: 'Vận hành' },
  { to: '/parking-map', label: 'Sơ đồ bãi đỗ', icon: <Map className="w-4 h-4" />, group: 'Quản lý bãi' },
  { to: '/vehicles', label: 'Phương tiện', icon: <Car className="w-4 h-4" />, group: 'Quản lý bãi' },
  { to: '/sessions', label: 'Lịch sử gửi xe', icon: <History className="w-4 h-4" />, group: 'Quản lý bãi' },
  { to: '/pricing', label: 'Bảng giá', icon: <Tag className="w-4 h-4" />, group: 'Tài chính' },
  { to: '/payments', label: 'Thanh toán', icon: <CreditCard className="w-4 h-4" />, group: 'Tài chính' },
  { to: '/reports', label: 'Báo cáo thống kê', icon: <BarChart3 className="w-4 h-4" />, group: 'Tài chính' },
  { to: '/cameras', label: 'Quản lý Camera', icon: <Video className="w-4 h-4" />, roles: ['ADMIN', 'MANAGER'], group: 'Hệ thống' },
  { to: '/recognition-history', label: 'Lịch sử AI OCR', icon: <ScanLine className="w-4 h-4" />, group: 'Hệ thống' },
  { to: '/staff', label: 'Nhân viên', icon: <Users className="w-4 h-4" />, roles: ['ADMIN', 'MANAGER'], group: 'Hệ thống' },
  { to: '/audit-logs', label: 'Nhật ký hệ thống', icon: <FileText className="w-4 h-4" />, roles: ['ADMIN', 'MANAGER'], group: 'Hệ thống' },
  { to: '/settings', label: 'Cài đặt', icon: <Settings className="w-4 h-4" />, roles: ['ADMIN', 'MANAGER'], group: 'Hệ thống' },
]

export const DashboardLayout: React.FC = () => {
  const { user, logout, hasRole } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [dark, setDark] = useState(() => localStorage.getItem('sp_theme') === 'dark')

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('sp_theme', dark ? 'dark' : 'light')
  }, [dark])

  const visibleItems = NAV_ITEMS.filter((item) => !item.roles || hasRole(item.roles))
  const groups = Array.from(new Set(visibleItems.map((i) => i.group)))

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-30 bg-slate-950/60 lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-brand-950 text-slate-200 flex flex-col transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center shadow-lg shadow-brand-600/30">
              <ShieldCheck className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="font-bold text-white text-sm leading-tight">SmartParking AI</p>
              <p className="text-[11px] text-brand-300">Computer Vision System</p>
            </div>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden p-1 text-slate-400">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {groups.map((grp) => (
            <div key={grp}>
              <p className="px-3 mb-1.5 text-[10px] font-bold uppercase tracking-widest text-slate-400">
                {grp}
              </p>
              <div className="space-y-0.5">
                {visibleItems
                  .filter((i) => i.group === grp)
                  .map((item) => (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={() => setSidebarOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                          isActive
                            ? 'bg-brand-600 text-white shadow-md shadow-brand-900/40'
                            : 'text-slate-300 hover:bg-white/5 hover:text-white'
                        }`
                      }
                    >
                      {item.icon}
                      <span>{item.label}</span>
                    </NavLink>
                  ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-white/10">
          <NavLink
            to="/profile"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-3 p-2.5 rounded-xl hover:bg-white/5 transition"
          >
            <div className="w-9 h-9 rounded-full bg-brand-700 flex items-center justify-center text-white font-bold text-sm">
              {user?.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-white truncate">{user?.full_name}</p>
              <p className="text-xs text-brand-300 truncate">{roleLabel(user?.role)}</p>
            </div>
          </NavLink>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              Hệ thống vận hành trực tuyến — SQLite + YOLO11n + PaddleOCR V2
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setDark((d) => !d)}
              className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
              title="Đổi giao diện Sáng / Tối"
            >
              {dark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>
            <NavLink
              to="/profile"
              className="p-2 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
              title="Hồ sơ cá nhân"
            >
              <UserCircle className="w-5 h-5" />
            </NavLink>
            <button
              onClick={handleLogout}
              className="btn-secondary py-2 px-3 text-xs text-rose-600 dark:text-rose-400"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Đăng xuất</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

