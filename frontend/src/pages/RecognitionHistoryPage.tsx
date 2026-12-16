import React, { useEffect, useState } from 'react'
import { Eye, Search } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { EmptyState, LoadingSkeleton, Modal, Pagination, StatusBadge } from '../components/UI'
import { formatDateTime } from '../utils/format'

export const RecognitionHistoryPage: React.FC = () => {
  const { showToast } = useToast()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.get('/api/recognition/history', {
        params: { search: search || undefined, status: status || undefined, page, page_size: 15 },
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
  }, [page, status])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Lịch sử Nhận diện Biển số AI</h1>
        <p className="text-sm text-slate-500">Toàn bộ log suy luận từ YOLO11n + PaddleOCR V2, bao gồm ảnh crop và chỉnh sửa thủ công.</p>
      </div>

      <div className="card p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (setPage(1), load())}
            placeholder="Tìm biển số..."
            className="input-field pl-10"
          />
        </div>
        <select value={status} onChange={(e) => (setStatus(e.target.value), setPage(1))} className="input-field w-auto">
          <option value="">Tất cả trạng thái</option>
          <option value="SUCCESS">Thành công</option>
          <option value="LOW_CONFIDENCE">Độ tin cậy thấp</option>
          <option value="NO_PLATE">Không thấy biển</option>
          <option value="ERROR">Lỗi</option>
        </select>
        <button onClick={() => (setPage(1), load())} className="btn-primary">
          Lọc
        </button>
      </div>

      <div className="card p-5">
        {loading ? (
          <LoadingSkeleton rows={6} />
        ) : items.length === 0 ? (
          <EmptyState title="Chưa có lịch sử nhận diện AI" description="Hãy vào trang Giám sát Camera AI hoặc Xe vào để quét ảnh." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-3">Thời gian</th>
                    <th className="py-2.5 pr-3">Nguồn</th>
                    <th className="py-2.5 pr-3">OCR gốc</th>
                    <th className="py-2.5 pr-3">Sau xác nhận</th>
                    <th className="py-2.5 pr-3">Chế độ</th>
                    <th className="py-2.5 pr-3">Tin cậy</th>
                    <th className="py-2.5 pr-3">Xử lý</th>
                    <th className="py-2.5 pr-3">Trạng thái</th>
                    <th className="py-2.5 text-right">Ảnh</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {items.map((r) => (
                    <tr key={r.id}>
                      <td className="py-3 pr-3 text-xs text-slate-500">{formatDateTime(r.created_at)}</td>
                      <td className="py-3 pr-3 text-xs">{r.mode}</td>
                      <td className="py-3 pr-3 font-bold">{r.raw_plate || '—'}</td>
                      <td className="py-3 pr-3 font-semibold text-brand-700">{r.corrected_plate || '—'}</td>
                      <td className="py-3 pr-3 text-xs">{r.ocr_mode}</td>
                      <td className="py-3 pr-3 text-xs">{(r.confidence * 100).toFixed(1)}%</td>
                      <td className="py-3 pr-3 text-xs">{r.processing_ms} ms</td>
                      <td className="py-3 pr-3">
                        <StatusBadge status={r.status} />
                      </td>
                      <td className="py-3 text-right">
                        <button onClick={() => setSelected(r)} className="btn-secondary py-1 px-2 text-xs">
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} pageSize={15} total={total} onChange={setPage} />
          </>
        )}
      </div>

      <Modal open={!!selected} title="Chi tiết Nhận diện AI" onClose={() => setSelected(null)} maxWidth="max-w-xl">
        {selected && (
          <div className="space-y-4 text-sm">
            {selected.full_image_url && (
              <img src={selected.full_image_url} alt="Full" className="w-full max-h-72 object-contain rounded-xl bg-slate-950" />
            )}
            {selected.crop_image_url && (
              <div>
                <p className="text-xs font-semibold mb-1">Ảnh crop biển số:</p>
                <img src={selected.crop_image_url} alt="Crop" className="h-16 rounded-lg border bg-white" />
              </div>
            )}
            <div className="grid grid-cols-2 gap-2 text-xs">
              <p>Biển số OCR: <b>{selected.raw_plate || '—'}</b></p>
              <p>Độ tin cậy: <b>{(selected.confidence * 100).toFixed(1)}%</b></p>
              <p>Chế độ: <b>{selected.ocr_mode}</b></p>
              <p>Thời gian xử lý: <b>{selected.processing_ms} ms</b></p>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

