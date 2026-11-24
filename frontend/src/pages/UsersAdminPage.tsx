import { useQuery } from '@tanstack/react-query'
import { getUsers } from '@/api/endpoints'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Users, Shield, CheckCircle, XCircle } from 'lucide-react'
import { clsx } from 'clsx'

export function UsersAdminPage() {
  const { data: users, isLoading, isError, refetch } = useQuery({
    queryKey: ['users'],
    queryFn: getUsers,
  })

  const roleBadgeColor: Record<string, string> = {
    admin: 'bg-purple-100 text-purple-700 border-purple-200',
    radiologist: 'bg-blue-100 text-blue-700 border-blue-200',
    viewer: 'bg-gray-100 text-gray-700 border-gray-200',
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 tracking-tight flex items-center gap-2">
            <Users className="h-6 w-6 text-primary-600" />
            User Access & Permissions Administration
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage radiologist accounts, system administrators, and viewer roles.
          </p>
        </div>
      </div>

      <div className="card overflow-hidden">
        {isLoading ? (
          <LoadingSpinner label="Fetching user registry..." />
        ) : isError ? (
          <div className="p-8 text-center text-sm text-red-600 space-y-2">
            <p>Failed to load users list. Admin privilege required.</p>
            <button onClick={() => refetch()} className="btn-secondary text-xs">
              Retry
            </button>
          </div>
        ) : !users || users.length === 0 ? (
          <div className="p-8 text-center text-gray-500 text-sm">
            No registered users found.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Full Name
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Email Address
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Assigned Role
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Account Status
                  </th>
                  <th className="px-5 py-3 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                    Created At
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-100">
                {users.map((user) => (
                  <tr key={user.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm font-semibold text-gray-900">
                      {user.full_name}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-sm text-gray-600 font-mono text-xs">
                      {user.email}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap">
                      <span
                        className={clsx(
                          'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold border',
                          roleBadgeColor[user.role] ?? 'bg-gray-100 text-gray-700',
                        )}
                      >
                        <Shield className="h-3 w-3" />
                        {user.role}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap">
                      {user.is_active ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                          <CheckCircle className="h-3.5 w-3.5" /> Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-red-700 bg-red-50 px-2 py-0.5 rounded-full border border-red-200">
                          <XCircle className="h-3.5 w-3.5" /> Inactive
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 whitespace-nowrap text-xs text-gray-500">
                      {new Date(user.created_at).toLocaleDateString()}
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
