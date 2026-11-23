import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  FolderOpen,
  Upload,
  ClipboardList,
  Users,
} from 'lucide-react'
import { useAuthStore } from '@/store/authStore'
import { clsx } from 'clsx'

interface SidebarItem {
  label: string
  to: string
  icon: React.ReactNode
  adminOnly?: boolean
}

const SIDEBAR_ITEMS: SidebarItem[] = [
  { label: 'Dashboard', to: '/', icon: <LayoutDashboard className="h-5 w-5" /> },
  { label: 'Studies', to: '/studies', icon: <FolderOpen className="h-5 w-5" /> },
  { label: 'Upload', to: '/upload', icon: <Upload className="h-5 w-5" /> },
  {
    label: 'Audit Log',
    to: '/audit',
    icon: <ClipboardList className="h-5 w-5" />,
    adminOnly: true,
  },
  {
    label: 'Users',
    to: '/admin/users',
    icon: <Users className="h-5 w-5" />,
    adminOnly: true,
  },
]

/**
 * Sidebar
 * Left sidebar with icon + label navigation links.
 * Admin-only links are hidden for non-admin users.
 */
export function Sidebar() {
  const user = useAuthStore((s) => s.user)
  const isAdmin = user?.role === 'admin'

  const visibleItems = SIDEBAR_ITEMS.filter(
    (item) => !item.adminOnly || isAdmin,
  )

  return (
    <aside className="hidden md:flex flex-col w-56 min-h-0 border-r border-gray-200 bg-white py-4">
      <nav className="flex flex-col gap-1 px-2" aria-label="Main navigation">
        {visibleItems.map(({ label, to, icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary-50 text-primary-700'
                  : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900',
              )
            }
          >
            {icon}
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
