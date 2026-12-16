import React, { useEffect, useState } from 'react'
import { Download, DollarSign, Clock, Car, Flame } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { LoadingSkeleton, StatCard } from '../components/UI'
import { formatDuration, formatVND } from '../utils/format'

export const ReportsPage: React.FC = () => {
  const { showToast } = useToast()
  const [days, setDays] = useState(30)
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get(`/api/reports/overview?days=${days}`)
      setData(res.data)
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [days])

  const exportCsv = async () => {
    try {
      const res = await api.get(`/api/reports/export?days=${days}`, { responseType: 'blob' })
      const url = URL.createObjectURL(new Blob([res.data]))
      const a = document.createElement('a')
      a.href = url
      a.download = `bao_cao_doanh_thu_${days}ngay.csv`
      a.click()
      URL.revokeObjectURL(url)
      showToast('Đã xuất báo cáo CSV.', 'success')
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  if (loading && !data) return <LoadingSkeleton rows={5} />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Báo cáo & Thống kê</h1>
          <p className="text-sm text-slate-500">Tổng hợp doanh thu, lưu lượng xe, thời gian gửi trung bình và giờ cao điểm.</p>
        </div>
        <div className="flex gap-2">
          <select value={days} onChange={(e) => setDays(Number(e.target.value))} className="input-field w-auto py-2 text-xs">
            <option value={7}>7 ngày qua</option>
            <option value={30}>30 ngày qua</option>
            <option value={90}>90 ngày qua</option>
            <option value={365}>1 năm qua</option>
          </select>
          <button onClick={exportCsv} className="btn-primary py-2 text-xs">
            <Download className="w-4 h-4" />
            Xuất báo cáo CSV
          </button>
        </div>
      </div>

      {data && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard title="Tổng doanh thu" value={formatVND(data.total_revenue)} icon={<DollarSign className="w-5 h-5" />} accent="emerald" />
            <StatCard
              title="Tổng lượt gửi xe"
              value={data.total_sessions}
              subtitle={`Hoàn tất: ${data.completed_sessions} • Đang gửi: ${data.active_sessions}`}
              icon={<Car className="w-5 h-5" />}
              accent="blue"
            />
            <StatCard
              title="Thời gian gửi TB"
              value={formatDuration(data.avg_duration_minutes)}
              subtitle={`Tỷ lệ lấp đầy hiện tại: ${data.current_occupancy_rate}%`}
              icon={<Clock className="w-5 h-5" />}
              accent="indigo"
            />
            <StatCard title="Giờ cao điểm" value={data.peak_hour} icon={<Flame className="w-5 h-5" />} accent="amber" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="card p-5 space-y-3">
              <h3 className="font-bold">Thống kê theo loại phương tiện</h3>
              <div className="space-y-3 text-sm">
                <div className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div>
                    <p className="font-bold">Xe máy</p>
                    <p className="text-xs text-slate-500">{data.by_vehicle_type?.MOTORBIKE?.count || 0} lượt gửi</p>
                  </div>
                  <span className="font-extrabold text-brand-700 dark:text-brand-300">
                    {formatVND(data.by_vehicle_type?.MOTORBIKE?.revenue)}
                  </span>
                </div>
                <div className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <div>
                    <p className="font-bold">Ô tô</p>
                    <p className="text-xs text-slate-500">{data.by_vehicle_type?.CAR?.count || 0} lượt gửi</p>
                  </div>
                  <span className="font-extrabold text-brand-700 dark:text-brand-300">
                    {formatVND(data.by_vehicle_type?.CAR?.revenue)}
                  </span>
                </div>
              </div>
            </div>

            <div className="card p-5 space-y-3">
              <h3 className="font-bold">Thống kê theo phương thức thanh toán</h3>
              <div className="space-y-3 text-sm">
                <div className="flex justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <span>Tiền mặt</span>
                  <span className="font-bold text-emerald-600">{formatVND(data.by_payment_method?.CASH)}</span>
                </div>
                <div className="flex justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <span>Chuyển khoản (Xác nhận thủ công)</span>
                  <span className="font-bold text-brand-700">{formatVND(data.by_payment_method?.BANK_TRANSFER)}</span>
                </div>
                <div className="flex justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <span>Miễn phí</span>
                  <span className="font-bold">{formatVND(data.by_payment_method?.WAIVED)}</span>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

