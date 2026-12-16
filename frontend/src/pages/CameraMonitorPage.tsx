import React, { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, Upload, Play, Square, ScanLine, CheckCircle2, AlertTriangle, RefreshCw } from 'lucide-react'
import { api, getErrorMessage } from '../api/client'
import { useToast } from '../contexts/ToastContext'
import { CameraItem, RecognitionResponse } from '../types'
import { StatusBadge } from '../components/UI'
import { formatDateTime } from '../utils/format'

export const CameraMonitorPage: React.FC = () => {
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [cameras, setCameras] = useState<CameraItem[]>([])
  const [selectedCamId, setSelectedCamId] = useState<number | ''>('')
  const [aiStatus, setAiStatus] = useState<any>(null)
  const [history, setHistory] = useState<any[]>([])
  const [result, setResult] = useState<RecognitionResponse | null>(null)
  const [recognizing, setRecognizing] = useState(false)
  const [webcamActive, setWebcamActive] = useState(false)
  const [autoScan, setAutoScan] = useState(false)
  const [webcamError, setWebcamError] = useState('')

  const videoRef = useRef<HTMLVideoElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const overlayRef = useRef<HTMLCanvasElement | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const loadMeta = async () => {
    try {
      const [camRes, stRes, histRes] = await Promise.all([
        api.get('/api/cameras'),
        api.get('/api/recognition/status'),
        api.get('/api/recognition/history?page=1&page_size=10'),
      ])
      setCameras(camRes.data.items || [])
      if (camRes.data.items?.length && !selectedCamId) {
        setSelectedCamId(camRes.data.items[0].id)
      }
      setAiStatus(stRes.data)
      setHistory(histRes.data.items || [])
    } catch (err) {
      showToast(getErrorMessage(err), 'error')
    }
  }

  useEffect(() => {
    loadMeta()
    return () => stopWebcam()
  }, [])

  // Draw bounding box on overlay canvas when result updates
  useEffect(() => {
    const canvas = overlayRef.current
    if (!canvas || !result?.full_image_url) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      canvas.width = img.naturalWidth
      canvas.height = img.naturalHeight
      ctx.drawImage(img, 0, 0)
      if (result.bbox && result.bbox.length === 4) {
        const [x1, y1, x2, y2] = result.bbox
        ctx.strokeStyle = result.status === 'SUCCESS' ? '#10b981' : '#f59e0b'
        ctx.lineWidth = Math.max(3, Math.round(img.naturalWidth / 250))
        ctx.strokeRect(x1, y1, x2 - x1, y2 - y1)
        const label = `${result.formatted_plate || result.raw_plate || 'PLATE'} (${Math.round(
          result.confidence * 100
        )}%)`
        ctx.font = `bold ${Math.max(18, Math.round(img.naturalWidth / 35))}px Inter, sans-serif`
        const tw = ctx.measureText(label).width
        ctx.fillStyle = result.status === 'SUCCESS' ? '#10b981' : '#f59e0b'
        ctx.fillRect(x1, Math.max(0, y1 - 34), tw + 16, 34)
        ctx.fillStyle = '#ffffff'
        ctx.fillText(label, x1 + 8, Math.max(24, y1 - 10))
      }
    }
    img.src = result.full_image_url
  }, [result])

  const startWebcam = async () => {
    setWebcamError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      setWebcamActive(true)
    } catch (err) {
      setWebcamError(
        'Không thể truy cập webcam trình duyệt. Hãy kiểm tra quyền camera hoặc dùng chế độ tải ảnh kiểm thử bên dưới.'
      )
    }
  }

  const stopWebcam = () => {
    setAutoScan(false)
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null
    }
    setWebcamActive(false)
  }

  const recognizeFile = async (file: File | Blob, mode = 'UPLOAD') => {
    setRecognizing(true)
    try {
      const fd = new FormData()
      fd.append('file', file, 'frame.jpg')
      fd.append('mode', mode)
      if (selectedCamId) fd.append('camera_id', String(selectedCamId))
      const res = await api.post<RecognitionResponse>('/api/recognition/image', fd)
      setResult(res.data)
      if (res.data.success) {
        showToast(
          `Nhận diện: ${res.data.formatted_plate || res.data.raw_plate} (${Math.round(
            res.data.confidence * 100
          )}%)`,
          res.data.status === 'SUCCESS' ? 'success' : 'info'
        )
      } else {
        showToast(res.data.message, 'info')
      }
      const histRes = await api.get('/api/recognition/history?page=1&page_size=10')
      setHistory(histRes.data.items || [])
    } catch (err) {
      showToast(getErrorMessage(err, 'Lỗi nhận diện ảnh.'), 'error')
    } finally {
      setRecognizing(false)
    }
  }

  const captureBrowserFrame = () => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas || !webcamActive || recognizing) return
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(
      (blob) => {
        if (blob) recognizeFile(blob, 'WEBCAM')
      },
      'image/jpeg',
      0.92
    )
  }

  const captureServerWebcam = async () => {
    if (!selectedCamId) return
    setRecognizing(true)
    try {
      const res = await api.post<RecognitionResponse>(`/api/recognition/webcam/${selectedCamId}`)
      setResult(res.data)
      showToast(res.data.message, res.data.success ? 'success' : 'info')
      loadMeta()
    } catch (err) {
      showToast(getErrorMessage(err, 'Không thể chụp từ camera máy chủ.'), 'error')
    } finally {
      setRecognizing(false)
    }
  }

  useEffect(() => {
    if (!autoScan || !webcamActive) return
    const timer = setInterval(() => {
      captureBrowserFrame()
    }, 3000)
    return () => clearInterval(timer)
  }, [autoScan, webcamActive, recognizing])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Giám sát Camera & Nhận diện AI</h1>
          <p className="text-sm text-slate-500">
            Sử dụng mô hình thật PTMLe2 (YOLO11n + PaddleOCR V2 — hỗ trợ biển 1 dòng & 2 dòng).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`badge ${
              aiStatus?.models?.all_present
                ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-200'
                : 'bg-rose-100 text-rose-800'
            }`}
          >
            {aiStatus?.ready
              ? 'AI Đã nạp RAM'
              : aiStatus?.models?.all_present
              ? 'Model PTMLe2 Sẵn sàng'
              : 'Thiếu file Model'}
          </span>
          <button onClick={loadMeta} className="btn-secondary py-2 text-xs">
            <RefreshCw className="w-4 h-4" />
            Làm mới
          </button>
        </div>
      </div>

      {/* Controls */}
      <div className="card p-4 flex flex-wrap items-center gap-3">
        <select
          value={selectedCamId}
          onChange={(e) => setSelectedCamId(e.target.value ? Number(e.target.value) : '')}
          className="input-field w-auto min-w-[240px]"
        >
          {cameras.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} ({c.gate_role})
            </option>
          ))}
        </select>

        {!webcamActive ? (
          <button onClick={startWebcam} className="btn-primary">
            <Play className="w-4 h-4" />
            Bật Webcam trực tiếp
          </button>
        ) : (
          <>
            <button onClick={stopWebcam} className="btn-danger">
              <Square className="w-4 h-4" />
              Dừng Webcam
            </button>
            <button onClick={captureBrowserFrame} disabled={recognizing} className="btn-primary">
              <ScanLine className="w-4 h-4" />
              {recognizing ? 'Đang nhận diện...' : 'Chụp & Nhận diện'}
            </button>
            <label className="inline-flex items-center gap-2 text-sm font-medium px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 cursor-pointer">
              <input
                type="checkbox"
                checked={autoScan}
                onChange={(e) => setAutoScan(e.target.checked)}
                className="rounded"
              />
              Quét tự động (3s)
            </label>
          </>
        )}

        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={recognizing}
          className="btn-secondary"
        >
          <Upload className="w-4 h-4" />
          Tải ảnh kiểm thử
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0]
            if (f) recognizeFile(f, 'UPLOAD')
            e.target.value = ''
          }}
        />

        <button onClick={captureServerWebcam} disabled={recognizing || !selectedCamId} className="btn-secondary">
          <Camera className="w-4 h-4" />
          Chụp qua Camera Server
        </button>
      </div>

      {webcamError && (
        <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/50 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200 text-sm flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          {webcamError}
        </div>
      )}

      {/* Video + Result */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5 space-y-3">
          <h3 className="font-bold text-sm">Khung hình Camera / Ảnh đầu vào</h3>
          <div className="aspect-video bg-slate-950 rounded-xl overflow-hidden relative flex items-center justify-center">
            <video
              ref={videoRef}
              className={`w-full h-full object-contain ${webcamActive ? 'block' : 'hidden'}`}
              muted
              playsInline
            />
            {!webcamActive && (
              <div className="text-center text-slate-400 p-6">
                <Camera className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p className="text-sm font-medium">Chưa bật Webcam</p>
                <p className="text-xs mt-1">
                  Nhấn "Bật Webcam trực tiếp" hoặc "Tải ảnh kiểm thử" để chạy nhận diện AI thật.
                </p>
              </div>
            )}
            <canvas ref={canvasRef} className="hidden" />
          </div>
        </div>

        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-sm">Kết quả Nhận diện & Bounding Box</h3>
            {result && <StatusBadge status={result.status} />}
          </div>

          {result ? (
            <div className="space-y-4">
              <div className="aspect-video bg-slate-950 rounded-xl overflow-hidden flex items-center justify-center">
                <canvas ref={overlayRef} className="max-w-full max-h-full object-contain" />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Biển số đọc được</p>
                  <p className="text-lg font-extrabold text-brand-700 dark:text-brand-300 mt-0.5">
                    {result.formatted_plate || result.raw_plate || '—'}
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Độ tin cậy OCR</p>
                  <p className="text-lg font-bold mt-0.5">{(result.confidence * 100).toFixed(1)}%</p>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Chế độ đọc</p>
                  <p className="text-sm font-bold mt-1">{result.ocr_mode}</p>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <p className="text-slate-500">Thời gian xử lý</p>
                  <p className="text-sm font-bold mt-1">{result.processing_ms} ms</p>
                </div>
              </div>

              {result.crop_image_url && (
                <div className="flex items-center gap-4 p-3 rounded-xl border border-slate-200 dark:border-slate-800">
                  <img
                    src={result.crop_image_url}
                    alt="Crop biển số"
                    className="h-16 rounded-lg border border-slate-300 object-contain bg-white"
                  />
                  <div className="flex-1 text-xs">
                    <p className="font-semibold text-slate-700 dark:text-slate-200">{result.message}</p>
                    <p className="text-slate-500 mt-1">
                      Lưu ý: Hệ thống không tự động tạo phiên gửi xe — nhân viên luôn kiểm tra và xác nhận.
                    </p>
                  </div>
                </div>
              )}

              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() =>
                    navigate('/entry', {
                      state: { recognition: result },
                    })
                  }
                  className="btn-primary text-xs"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  Chuyển sang Xe vào
                </button>
                <button
                  onClick={() =>
                    navigate('/exit', {
                      state: { recognition: result },
                    })
                  }
                  className="btn-secondary text-xs"
                >
                  Chuyển sang Xe ra
                </button>
              </div>
            </div>
          ) : (
            <div className="aspect-video rounded-xl border-2 border-dashed border-slate-200 dark:border-slate-800 flex items-center justify-center text-slate-400 text-sm">
              Chưa có kết quả nhận diện. Hãy chụp từ camera hoặc tải ảnh biển số lên.
            </div>
          )}
        </div>
      </div>

      {/* Recent recognition history */}
      <div className="card p-5">
        <h3 className="font-bold text-sm mb-3">Lịch sử nhận diện gần nhất</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
                <th className="py-2 pr-4">Thời gian</th>
                <th className="py-2 pr-4">Nguồn</th>
                <th className="py-2 pr-4">Biển số OCR</th>
                <th className="py-2 pr-4">Chế độ</th>
                <th className="py-2 pr-4">Độ tin cậy</th>
                <th className="py-2 pr-4">Thời gian xử lý</th>
                <th className="py-2">Trạng thái</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="py-2.5 pr-4 text-xs text-slate-500">{formatDateTime(h.created_at)}</td>
                  <td className="py-2.5 pr-4 text-xs">{h.mode}</td>
                  <td className="py-2.5 pr-4 font-bold">{h.corrected_plate || h.raw_plate || '—'}</td>
                  <td className="py-2.5 pr-4 text-xs">{h.ocr_mode}</td>
                  <td className="py-2.5 pr-4 text-xs">{(h.confidence * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-4 text-xs">{h.processing_ms} ms</td>
                  <td className="py-2.5">
                    <StatusBadge status={h.status} />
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

