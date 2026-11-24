import type { AuditLog } from '@/types'
import { Activity, Shield, Database, User as UserIcon } from 'lucide-react'

interface AuditEntryProps {
  log: AuditLog
}

export function AuditEntry({ log }: AuditEntryProps) {
  const getActionIcon = (action: string) => {
    if (action.includes('auth') || action.includes('login')) {
      return <Shield className="h-4 w-4 text-purple-600" />
    }
    if (action.includes('study') || action.includes('dicom')) {
      return <Database className="h-4 w-4 text-blue-600" />
    }
    if (action.includes('user')) {
      return <UserIcon className="h-4 w-4 text-emerald-600" />
    }
    return <Activity className="h-4 w-4 text-gray-600" />
  }

  return (
    <tr className="hover:bg-gray-50 transition-colors border-b border-gray-100">
      <td className="px-4 py-3 whitespace-nowrap">
        <div className="flex items-center gap-2">
          {getActionIcon(log.action)}
          <span className="text-sm font-medium text-gray-900">{log.action}</span>
        </div>
      </td>
      <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
        <span className="bg-gray-100 px-2 py-0.5 rounded text-xs font-mono">
          {log.resource_type}:{log.resource_id}
        </span>
      </td>
      <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-600">
        {log.user_id || 'System'}
      </td>
      <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500 font-mono text-xs">
        {log.ip_address || '—'}
      </td>
      <td className="px-4 py-3 whitespace-nowrap text-xs text-gray-500">
        {new Date(log.created_at).toLocaleString()}
      </td>
    </tr>
  )
}
