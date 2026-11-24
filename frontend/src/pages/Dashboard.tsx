import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getStudies } from '@/api/endpoints'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import {
  FolderOpen,
  Clock,
  CheckCircle2,
  RefreshCw,
  Upload,
  ArrowRight,
  ChevronRight,
  TrendingUp,
} from 'lucide-react'

export function Dashboard() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard-studies'],
    queryFn: () => getStudies({ page: 1, size: 10 }),
    refetchInterval: 10000,
  })

  const studies = data?.items || []
  const totalStudies = data?.total || 0

  // Derived stats from recent items or total count
  const pendingCount = studies.filter((s) => s.status === 'pending').length
  const processingCount = studies.filter((s) => s.status === 'processing').length
  const reviewedCount = studies.filter((s) => s.status === 'reviewed').length

  const stats = [
    {
      title: 'Total Studies',
      value: totalStudies,
      icon: <FolderOpen className="h-6 w-6 text-primary-600" />,
      bg: 'bg-primary-50',
      description: 'Indexed in DICOM PACS',
    },
    {
      title: 'Pending Review',
      value: pendingCount,
      icon: <Clock className="h-6 w-6 text-yellow-600" />,
      bg: 'bg-yellow-50',
      description: 'Awaiting radiologist sign-off',
    },
    {
      title: 'Processing AI',
      value: processingCount,
      icon: <RefreshCw className="h-6 w-6 text-blue-600 animate-spin" />,
      bg: 'bg-blue-50',
      description: 'Model inference running',
    },
    {
      title: 'Reviewed Today',
      value: reviewedCount,
      icon: <CheckCircle2 className="h-6 w-6 text-emerald-600" />,
      bg: 'bg-emerald-50',
      description: 'Signed off with AI assistance',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Top Banner & Quick Action */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight">
            Radiology AI Dashboard
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Overview of DICOM imaging queues, deep learning inference, and radiologist approvals.
          </p>
        </div>
        <Link
          to="/upload"
          className="btn-primary self-start sm:self-auto shadow-sm"
        >
          <Upload className="h-4 w-4" />
          Upload New DICOM
        </Link>
      </div>

      {/* 4 Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.title} className="card p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-medium text-gray-500 uppercase tracking-wider">
                  {stat.title}
                </p>
                <p className="text-2xl font-extrabold text-gray-900 mt-1">
                  {stat.value}
                </p>
              </div>
              <div className={`p-3 rounded-xl ${stat.bg}`}>{stat.icon}</div>
            </div>
            <p className="text-xs text-gray-400 mt-3 flex items-center gap-1">
              <TrendingUp className="h-3 w-3 text-emerald-500" />
              {stat.description}
            </p>
          </div>
        ))}
      </div>

      {/* Recent Studies Queue */}
      <div className="card overflow-hidden">
        <div className="p-5 border-b border-gray-100 flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-gray-900">
              Recent Imaging Studies
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Latest DICOM studies received and their diagnostic processing status
            </p>
          </div>
          <Link
            to="/studies"
            className="text-xs font-semibold text-primary-600 hover:text-primary-700 flex items-center gap-1"
          >
            View all studies <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {isLoading ? (
          <LoadingSpinner label="Fetching recent studies..." />
        ) : error ? (
          <div className="p-8 text-center text-sm text-red-600">
            Failed to load studies list. Check network or backend connection.
          </div>
        ) : studies.length === 0 ? (
          <div className="p-10 text-center text-gray-500">
            <p className="text-sm font-medium">No imaging studies uploaded yet.</p>
            <p className="text-xs text-gray-400 mt-1">
              Upload a Chest X-ray DICOM (.dcm) file to test the AI pipeline.
            </p>
            <Link to="/upload" className="btn-primary mt-4 inline-flex">
              <Upload className="h-4 w-4" /> Upload First Study
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Patient ID
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Modality
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Description
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Date
                  </th>
                  <th className="px-5 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {studies.map((study) => (
                  <tr key={study.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm font-medium text-gray-900">
                      {study.patient_id}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm text-gray-600">
                      <span className="font-mono bg-slate-100 px-2 py-0.5 rounded text-xs">
                        {study.modality || 'CR'}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm text-gray-500">
                      {study.description || 'Chest PA/AP View'}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap">
                      <StatusBadge status={study.status} />
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-xs text-gray-500">
                      {new Date(study.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-right">
                      <Link
                        to={`/studies/${study.id}`}
                        className="inline-flex items-center gap-1 text-xs font-semibold text-primary-600 hover:text-primary-800"
                      >
                        Inspect <ChevronRight className="h-3.5 w-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
