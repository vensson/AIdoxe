import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Car,
  ParkingSquare,
  LogIn,
  LogOut,
  DollarSign,
  TrendingUp,
  RefreshCw,
  ArrowUpRight,
} from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { api, getErrorMessage } from '../api/client'
import { ErrorState, LoadingSkeleton, StatCard, StatusBadge } from '../components/UI'
import { formatDateTime, formatVND, vehicleTypeLabel } from '../utils/format'

const PIE_COLORS = ['#1d4ed8', '#0ea5e9', '#10b981', '#f59e0b']

export const DashboardPage: React.FC = () => {
  const [summary, setSummary] = useState<any>(null)
  const [charts, setCharts] = useState<any>(null)
  const [days, setDays] = useState(7)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [sumRes, chartRes] = await Promise.all([
        api.get('/api/dashboard/summary'),
        api.get(`/api/dashboard/charts?days=${days}`),
      ])
      setSummary(sumRes.data)
      setCharts(chartRes.data)
    } catch (err) {
      setError(getErrorMessage(err, 'Không thể tải dữ liệu tổng quan.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [days])

  if (loading && !summary) {
    return (
      <div className="space-y-6">
        <LoadingSkeleton rows={6} />
      </div>
    )
  }

  if (error) return <ErrorState message={error} onRetry={loadData} />

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Tổng quan Bãi đỗ xe</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Số liệu thống kê thực tế theo thời gian thực từ cơ sở dữ liệu SQLite.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="input-field w-auto py-2 text-xs"
          >
            <option value={7}>7 ngày gần nhất</option>
            <option value={14}>14 ngày gần nhất</option>
            <option value={30}>30 ngày gần nhất</option>
          </select>
          <button onClick={loadData} className="btn-secondary py-2 text-xs">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Làm mới
          </button>
          <Link to="/entry" className="btn-primary py-2 text-xs">
            <LogIn className="w-4 h-4" />
            Tiếp nhận xe vào
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Vị trí đỗ (Đang dùng / Tổng)"
          value={`${summary.occupied_spots} / ${summary.total_spots}`}
          subtitle={`Còn trống: ${summary.available_spots} • Bảo trì: ${summary.maintenance_spots}`}
          icon={<ParkingSquare className="w-5 h-5" />}
          accent="blue"
        />
        <StatCard
          title="Tỷ lệ lấp đầy & Xe đang gửi"
          value={`${summary.occupancy_rate}%`}
          subtitle={`${summary.active_vehicles} phương tiện hiện có trong bãi`}
          icon={<Car className="w-5 h-5" />}
          accent="indigo"
        />
        <StatCard
          title="Lưu lượng hôm nay"
          value={`${summary.entries_today} vào / ${summary.exits_today} ra`}
          subtitle="Tổng lượt xe ghi nhận trong ngày"
          icon={<LogOut className="w-5 h-5" />}
          accent="amber"
        />
        <StatCard
          title="Doanh thu hôm nay"
          value={formatVND(summary.revenue_today)}
          subtitle={`Tháng này: ${formatVND(summary.revenue_month)}`}
          icon={<DollarSign className="w-5 h-5" />}
          accent="emerald"
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-bold text-slate-900 dark:text-white">Doanh thu theo ngày (VNĐ)</h3>
              <p className="text-xs text-slate-500">Tổng hợp từ các giao dịch đã thanh toán</p>
            </div>
            <TrendingUp className="w-5 h-5 text-emerald-600" />
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={charts?.daily_revenue || []}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1d4ed8" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#1d4ed8" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} tickFormatter={(v) => `${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v: any) => formatVND(Number(v))} />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  name="Doanh thu"
                  stroke="#1d4ed8"
                  strokeWidth={2.5}
                  fill="url(#revGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="font-bold text-slate-900 dark:text-white mb-1">Tỷ lệ loại xe</h3>
          <p className="text-xs text-slate-500 mb-4">Phân bố xe máy & ô tô theo phiên gửi</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts?.vehicle_ratio || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={88}
                  paddingAngle={4}
                >
                  {(charts?.vehicle_ratio || []).map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h3 className="font-bold text-slate-900 dark:text-white mb-1">Lượt xe vào / ra theo ngày</h3>
          <p className="text-xs text-slate-500 mb-4">So sánh lưu lượng xe vào và xe ra mỗi ngày</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.daily_traffic || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="entries" name="Xe vào" fill="#2563eb" radius={[6, 6, 0, 0]} />
                <Bar dataKey="exits" name="Xe ra" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="font-bold text-slate-900 dark:text-white mb-1">Phân bố giờ cao điểm</h3>
          <p className="text-xs text-slate-500 mb-4">Số lượt xe vào theo khung giờ trong ngày (GMT+7)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts?.peak_hours || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" name="Lượt xe" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent activities */}
      <div className="card p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-bold text-slate-900 dark:text-white">Hoạt động gần đây</h3>
          <Link to="/sessions" className="text-xs font-semibold text-brand-700 hover:underline flex items-center gap-1">
            Xem tất cả <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                <th className="py-2.5 pr-4">Mã phiên</th>
                <th className="py-2.5 pr-4">Biển số</th>
                <th className="py-2.5 pr-4">Loại xe</th>
                <th className="py-2.5 pr-4">Giờ vào</th>
                <th className="py-2.5 pr-4">Giờ ra</th>
                <th className="py-2.5 pr-4">Phí</th>
                <th className="py-2.5">Trạng thái</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(summary.recent_activities || []).map((a: any) => (
                <tr key={a.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="py-3 pr-4 font-mono text-xs">{a.session_code}</td>
                  <td className="py-3 pr-4 font-bold text-slate-900 dark:text-white">
                    {a.plate_number}
                    {a.is_demo && (
                      <span className="ml-1.5 text-[10px] px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                        DEMO
                      </span>
                    )}
                  </td>
                  <td className="py-3 pr-4">{vehicleTypeLabel(a.vehicle_type)}</td>
                  <td className="py-3 pr-4 text-xs text-slate-500">{formatDateTime(a.entry_time)}</td>
                  <td className="py-3 pr-4 text-xs text-slate-500">{formatDateTime(a.exit_time)}</td>
                  <td className="py-3 pr-4 font-semibold">{formatVND(a.final_fee)}</td>
                  <td className="py-3">
                    <StatusBadge status={a.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

