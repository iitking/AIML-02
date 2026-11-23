import { NavLink, useNavigate } from 'react-router-dom'
import { LogOut, User as UserIcon } from 'lucide-react'
import { useAuthStore } from '@/store/authStore'
import { clsx } from 'clsx'

const NAV_LINKS = [
  { label: 'Dashboard', to: '/' },
  { label: 'Studies', to: '/studies' },
  { label: 'Upload', to: '/upload' },
]

/**
 * Navbar
 * Top navigation bar with logo, page links, and user account info.
 */
export function Navbar() {
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const roleBadgeColor: Record<string, string> = {
    admin: 'bg-purple-100 text-purple-700',
    radiologist: 'bg-blue-100 text-blue-700',
    viewer: 'bg-gray-100 text-gray-700',
  }

  return (
    <header className="sticky top-0 z-40 border-b border-gray-200 bg-white shadow-sm">
      <div className="mx-auto flex h-14 max-w-screen-2xl items-center gap-4 px-4">
        {/* Logo */}
        <span className="flex items-center gap-2 text-lg font-bold text-primary-700 select-none">
          🏥 MedImgAI
        </span>

        {/* Centre nav links */}
        <nav className="hidden md:flex flex-1 items-center justify-center gap-6">
          {NAV_LINKS.map(({ label, to }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                clsx(
                  'text-sm font-medium transition-colors',
                  isActive
                    ? 'text-primary-700 border-b-2 border-primary-600 pb-0.5'
                    : 'text-gray-600 hover:text-primary-600',
                )
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Right: user info + logout */}
        <div className="ml-auto flex items-center gap-3">
          {user && (
            <div className="flex items-center gap-2">
              <UserIcon className="h-4 w-4 text-gray-400" aria-hidden="true" />
              <span className="hidden sm:inline text-sm text-gray-700 font-medium">
                {user.full_name}
              </span>
              <span
                className={clsx(
                  'hidden sm:inline rounded-full px-2 py-0.5 text-xs font-medium',
                  roleBadgeColor[user.role] ?? 'bg-gray-100 text-gray-700',
                )}
              >
                {user.role}
              </span>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="inline-flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50 transition-colors focus:outline-none focus:ring-2 focus:ring-primary-500"
            aria-label="Logout"
          >
            <LogOut className="h-4 w-4" />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}
