import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getStudies } from '@/api/endpoints'
import { StatusBadge } from '@/components/ui/StatusBadge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import {
  Search,
  Filter,
  ChevronLeft,
  ChevronRight,
  Eye,
  Upload,
} from 'lucide-react'

export function StudiesListPage() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(10)
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState('')

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['studies', page, pageSize, statusFilter],
    queryFn: () =>
      getStudies({
        page,
        size: pageSize,
        status: statusFilter === 'all' ? undefined : statusFilter,
      }),
  })

  const studies = data?.items || []
  const total = data?.total || 0
  const totalPages = Math.ceil(total / pageSize) || 1

  // Filter client-side by search query if user typed patient ID or modality
  const filteredStudies = studies.filter((study) => {
    if (!searchQuery) return true
    const q = searchQuery.toLowerCase()
    return (
      study.patient_id.toLowerCase().includes(q) ||
      (study.description && study.description.toLowerCase().includes(q)) ||
      study.modality.toLowerCase().includes(q)
    )
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight">
            Medical Imaging Studies
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Browse and review chest radiography examinations and AI-generated inferences.
          </p>
        </div>
        <Link to="/upload" className="btn-primary self-start sm:self-auto">
          <Upload className="h-4 w-4" />
          Upload Study
        </Link>
      </div>

      {/* Filters & Search */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4 items-center justify-between">
          <div className="relative w-full sm:w-80">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search by Patient ID or Modality..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="input pl-9"
            />
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            <Filter className="h-4 w-4 text-gray-400" />
            <span className="text-xs font-medium text-gray-600">Status:</span>
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value)
                setPage(1)
              }}
              className="input py-1.5 text-xs w-full sm:w-auto"
            >
              <option value="all">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="processing">Processing</option>
              <option value="reviewed">Reviewed</option>
              <option value="failed">Failed</option>
            </select>
          </div>
        </div>
      </div>

      {/* Studies Table */}
      <div className="card overflow-hidden">
        {isLoading ? (
          <LoadingSpinner label="Loading studies catalog..." />
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600 space-y-2">
            <p>Failed to load studies list from the server.</p>
            <button
              onClick={() => refetch()}
              className="btn-secondary text-xs"
            >
              Retry
            </button>
          </div>
        ) : filteredStudies.length === 0 ? (
          <div className="p-12 text-center text-gray-500">
            <p className="text-base font-medium">No imaging studies found.</p>
            <p className="text-xs text-gray-400 mt-1">
              Try adjusting your search criteria or upload a new DICOM study.
            </p>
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
                    Date Added
                  </th>
                  <th className="px-5 py-3 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {filteredStudies.map((study) => (
                  <tr
                    key={study.id}
                    className="hover:bg-gray-50 transition-colors"
                  >
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm font-semibold text-gray-900">
                      {study.patient_id}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm text-gray-600">
                      <span className="font-mono bg-slate-100 text-slate-800 px-2 py-0.5 rounded text-xs font-medium">
                        {study.modality || 'CR'}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm text-gray-500">
                      {study.description || 'Frontal Chest Radiograph'}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap">
                      <StatusBadge status={study.status} />
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-xs text-gray-500">
                      {new Date(study.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-right">
                      <Link
                        to={`/studies/${study.id}`}
                        className="btn-secondary py-1 px-2.5 text-xs inline-flex items-center gap-1.5"
                      >
                        <Eye className="h-3.5 w-3.5 text-gray-500" />
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        <div className="p-4 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
          <div>
            Showing <span className="font-semibold text-gray-700">{filteredStudies.length}</span> of{' '}
            <span className="font-semibold text-gray-700">{total}</span> total studies
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="btn-secondary py-1 px-2 text-xs"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Previous
            </button>
            <span className="text-gray-700 font-medium">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="btn-secondary py-1 px-2 text-xs"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
