import { useState, useCallback } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import { uploadDicom, triggerInference } from '@/api/endpoints'
import type { Study } from '@/types'
import {
  UploadCloud,
  FileCheck,
  AlertTriangle,
  CheckCircle2,
  ArrowRight,
  RefreshCw,
  X,
} from 'lucide-react'

export function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadedStudy, setUploadedStudy] = useState<Study | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isTriggeringAI, setIsTriggeringAI] = useState(false)

  const navigate = useNavigate()

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setSelectedFile(acceptedFiles[0])
      setError(null)
      setUploadedStudy(null)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    maxFiles: 1,
    accept: {
      'application/dicom': ['.dcm', '.DCM'],
      'application/octet-stream': ['.dcm'],
      'image/x-dicom': ['.dcm'],
    },
  })

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`
  }

  const handleUpload = async () => {
    if (!selectedFile) return

    setIsUploading(true)
    setUploadProgress(0)
    setError(null)

    try {
      const study = await uploadDicom(selectedFile, (pct) => {
        setUploadProgress(pct)
      })

      setUploadedStudy(study)

      // Automatically trigger AI inference on upload
      setIsTriggeringAI(true)
      try {
        await triggerInference(study.id)
      } catch (e) {
        console.warn('AI inference trigger caught error (may run asynchronously):', e)
      } finally {
        setIsTriggeringAI(false)
      }
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          err?.message ||
          'Failed to upload DICOM file. Please ensure it is a valid format.',
      )
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Title */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 tracking-tight">
          Upload DICOM Medical Scan
        </h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload frontal chest radiographs (.dcm) into Orthanc PACS for automated AI classification and Grad-CAM generation.
        </p>
      </div>

      {/* Educational Notice Banner in Upload Form */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 flex items-start gap-3">
        <AlertTriangle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="text-xs text-amber-800 space-y-1">
          <p className="font-semibold">
            Educational & Research Use Notice
          </p>
          <p>
            Please anonymize all Protected Health Information (PHI) before uploading.
            This experimental AI model evaluates 14 chest pathologies for instructional demonstrations.
          </p>
        </div>
      </div>

      {/* Upload Box or Success State */}
      {uploadedStudy ? (
        <div className="card text-center py-10 px-6 space-y-4 border-green-200 bg-green-50/30">
          <div className="mx-auto h-12 w-12 rounded-full bg-green-100 flex items-center justify-center">
            <CheckCircle2 className="h-6 w-6 text-green-600" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-gray-900">
              Study Uploaded Successfully!
            </h3>
            <p className="text-xs text-gray-500 mt-1">
              Patient ID: <span className="font-semibold text-gray-800">{uploadedStudy.patient_id}</span> •
              Modality: <span className="font-semibold text-gray-800">{uploadedStudy.modality}</span>
            </p>
            <p className="text-sm text-primary-700 font-medium mt-2 flex items-center justify-center gap-1.5">
              <RefreshCw className="h-4 w-4 animate-spin text-primary-600" />
              Running deep learning classification and explainability heatmaps...
            </p>
          </div>

          <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              onClick={() => {
                setSelectedFile(null)
                setUploadedStudy(null)
                setUploadProgress(0)
              }}
              className="btn-secondary w-full sm:w-auto"
            >
              Upload Another Scan
            </button>
            <Link
              to={`/studies/${uploadedStudy.id}`}
              className="btn-primary w-full sm:w-auto"
            >
              Open Study Viewer <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      ) : (
        <div className="card space-y-6">
          {error && (
            <div className="rounded-md bg-red-50 p-3 text-xs text-red-700 border border-red-200">
              {error}
            </div>
          )}

          {/* Dropzone Area */}
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
              isDragActive
                ? 'border-primary-500 bg-primary-50/50'
                : 'border-gray-300 hover:border-primary-400 bg-gray-50/50'
            }`}
          >
            <input {...getInputProps()} />
            <div className="mx-auto h-12 w-12 rounded-full bg-primary-100 flex items-center justify-center mb-3">
              <UploadCloud className="h-6 w-6 text-primary-600" />
            </div>
            <p className="text-sm font-semibold text-gray-700">
              {isDragActive
                ? 'Drop the DICOM file here...'
                : 'Click to select or drag & drop DICOM file'}
            </p>
            <p className="text-xs text-gray-500 mt-1">
              Standard DICOM format (.dcm) • Up to 100MB
            </p>
          </div>

          {/* Selected File Details */}
          {selectedFile && (
            <div className="rounded-lg border border-gray-200 p-4 bg-gray-50 flex items-center justify-between">
              <div className="flex items-center gap-3 min-w-0">
                <FileCheck className="h-6 w-6 text-primary-600 flex-shrink-0" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-gray-500">
                    {formatFileSize(selectedFile.size)}
                  </p>
                </div>
              </div>
              {!isUploading && (
                <button
                  type="button"
                  onClick={() => setSelectedFile(null)}
                  className="text-gray-400 hover:text-gray-600 p-1"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
          )}

          {/* Upload Progress Bar */}
          {isUploading && (
            <div className="space-y-1.5">
              <div className="flex justify-between text-xs text-gray-600">
                <span>Uploading scan to Orthanc PACS...</span>
                <span>{uploadProgress}%</span>
              </div>
              <div className="h-2 w-full rounded-full bg-gray-200 overflow-hidden">
                <div
                  className="h-full bg-primary-600 transition-all duration-200"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex justify-end gap-3">
            <button
              type="button"
              disabled={isUploading}
              onClick={() => navigate('/studies')}
              className="btn-secondary"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={!selectedFile || isUploading || isTriggeringAI}
              onClick={handleUpload}
              className="btn-primary"
            >
              {isUploading || isTriggeringAI ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  {isTriggeringAI ? 'Triggering AI Analysis...' : `Uploading (${uploadProgress}%)...`}
                </>
              ) : (
                <>
                  <UploadCloud className="h-4 w-4" />
                  Upload & Analyze
                </>
              )}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
