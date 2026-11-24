import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getAuditLogs } from '@/api/endpoints'
import { AuditEntry } from '@/components/review/AuditEntry'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { ShieldAlert, ChevronLeft, ChevronRight, Calendar } from 'lucide-react'

export function AuditLogPage() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(15)
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['audit-logs', page, pageSize, startDate, endDate],
    queryFn: () =>
      getAuditLogs({
        page,
        size: pageSize,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      }),
  })

  const logs = data?.items || []
  const total = data?.total || 0
  const totalPages = Math.ceil(total / pageSize) || 1

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
            <ShieldAlert className="h-6 w-6 text-primary-600" />
            Security & Compliance Audit Trail
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Immutable log of all system authentication, DICOM uploads, AI inference executions, and clinical reviews.
          </p>
        </div>
      </div>

      {/* Date Filter Bar */}
      <div className="card p-4">
        <div className="flex flex-wrap items-center gap-4 text-xs">
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-gray-400" />
            <span className="font-medium text-gray-700">From Date:</span>
            <input
              type="date"
              value={startDate}
              onChange={(e) => {
                setStartDate(e.target.value)
                setPage(1)
              }}
              className="input py-1 text-xs w-auto"
            />
          </div>

          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-gray-400" />
            <span className="font-medium text-gray-700">To Date:</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => {
                setEndDate(e.target.value)
                setPage(1)
              }}
              className="input py-1 text-xs w-auto"
            />
          </div>

          {(startDate || endDate) && (
            <button
              onClick={() => {
                setStartDate('')
                setEndDate('')
                setPage(1)
              }}
              className="btn-secondary py-1 px-2 text-xs"
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* Logs Table */}
      <div className="card overflow-hidden">
        {isLoading ? (
          <LoadingSpinner label="Fetching audit events..." />
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600 space-y-2">
            <p>Unable to retrieve audit logs.</p>
            <button onClick={() => refetch()} className="btn-secondary text-xs">
              Retry
            </button>
          </div>
        ) : logs.length === 0 ? (
          <div className="p-10 text-center text-gray-500">
            <p className="text-sm font-medium">No audit events recorded for this criteria.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Action Event
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Target Resource
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    User Identifier
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    IP Address
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Timestamp
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {logs.map((log) => (
                  <AuditEntry key={log.id} log={log} />
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Bar */}
        <div className="p-4 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
          <div>
            Total <span className="font-semibold text-gray-700">{total}</span> audit records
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
