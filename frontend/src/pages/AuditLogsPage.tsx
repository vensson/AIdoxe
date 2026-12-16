import React, { useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { EmptyState, LoadingSkeleton, Pagination } from '../components/UI'
import { formatDateTime } from '../utils/format'

export const AuditLogsPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/audit-logs', {
        params: { search: search || undefined, page, page_size: 25 },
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
  }, [page])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Nhật ký Hệ thống (Audit Logs)</h1>
        <p className="text-sm text-slate-500">Ghi nhận mọi thao tác đăng nhập, xe vào/ra, thanh toán, chỉnh sửa bảng giá và lỗi AI.</p>
      </div>

      <div className="card p-4 flex gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())}
            placeholder="Tìm theo tài khoản, hành động, chi tiết..."
            className="input-field pl-10"
          />
        </div>
        <button onClick={() => (setPage(1), load())} className="btn-primary">
          Tìm
        </button>
      </div>

      <div className="card p-5">
        {loading ? (
          <LoadingSkeleton rows={6} />
        ) : items.length === 0 ? (
          <EmptyState title="Chưa có nhật ký hệ thống" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 uppercase text-slate-500">
                    <th className="py-2.5 pr-3">Thời gian</th>
                    <th className="py-2.5 pr-3">Người dùng</th>
                    <th className="py-2.5 pr-3">Hành động</th>
                    <th className="py-2.5 pr-3">Đối tượng</th>
                    <th className="py-2.5 pr-3">Chi tiết</th>
                    <th className="py-2.5">IP</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {items.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2.5 pr-3 text-slate-500 whitespace-nowrap">{formatDateTime(l.created_at)}</td>
                      <td className="py-2.5 pr-3 font-semibold">{l.username || 'system'}</td>
                      <td className="py-2.5 pr-3 font-mono font-bold text-brand-700 dark:text-brand-300">{l.action}</td>
                      <td className="py-2.5 pr-3">{l.entity_type ? `${l.entity_type}#${l.entity_id || ''}` : '—'}</td>
                      <td className="py-2.5 pr-3 max-w-md truncate text-slate-500" title={l.details_json || ''}>
                        {l.details_json || '—'}
                      </td>
                      <td className="py-2.5 text-slate-400">{l.ip_address || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} pageSize={25} total={total} onChange={setPage} />
          </>
        )}
      </div>
    </div>
  )
}

