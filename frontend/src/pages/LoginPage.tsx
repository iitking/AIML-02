import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/store/authStore'
import { login, getMe } from '@/api/endpoints'
import { Lock, Mail, Stethoscope, AlertCircle } from 'lucide-react'

export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const setToken = useAuthStore((s) => s.setToken)
  const setUser = useAuthStore((s) => s.setUser)
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setIsLoading(true)

    try {
      const tokenData = await login(email, password)
      setToken(tokenData.access_token)

      // Retrieve authenticated user profile
      const userData = await getMe()
      setUser(userData)

      navigate('/')
    } catch (err: any) {
      const rawDetail = err?.response?.data?.detail
      let msg: string
      if (typeof rawDetail === 'string') {
        msg = rawDetail
      } else if (Array.isArray(rawDetail) && rawDetail.length > 0) {
        // Pydantic validation error array → extract first message
        msg = rawDetail[0]?.msg || JSON.stringify(rawDetail[0])
      } else if (rawDetail && typeof rawDetail === 'object') {
        msg = rawDetail.msg || JSON.stringify(rawDetail)
      } else {
        msg = err?.message || 'Failed to sign in. Please verify your credentials.'
      }
      setError(msg)
    } finally {
      setIsLoading(false)
    }
  }

  const fillDemoAccount = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail)
    setPassword(demoPass)
  }

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      {/* Educational Banner */}
      <div className="sm:mx-auto sm:w-full sm:max-w-md mb-6">
        <div className="bg-orange-500/10 border border-orange-500/30 rounded-lg p-3 text-center">
          <p className="text-xs font-semibold text-orange-400 uppercase tracking-wide">
            ⚠️ Research Prototype — Educational Use Only
          </p>
          <p className="text-[11px] text-orange-200/80 mt-0.5">
            Not cleared for clinical decision making or medical treatment.
          </p>
        </div>
      </div>

      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="flex justify-center">
          <div className="h-14 w-14 rounded-2xl bg-primary-600 flex items-center justify-center shadow-lg shadow-primary-500/30">
            <Stethoscope className="h-8 w-8 text-white" />
          </div>
        </div>
        <h2 className="mt-4 text-center text-2xl font-extrabold text-white tracking-tight">
          MedImgAI Portal
        </h2>
        <p className="mt-1 text-center text-sm text-slate-400">
          Sign in to the AI-Assisted Medical Imaging Platform
        </p>
      </div>

      <div className="mt-6 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-slate-800/80 border border-slate-700 py-8 px-4 shadow-xl sm:rounded-xl sm:px-10 backdrop-blur-sm">
          {error && (
            <div className="mb-4 rounded-md bg-red-950/60 border border-red-800 p-3 flex items-start gap-2 text-xs text-red-300">
              <AlertCircle className="h-4 w-4 text-red-400 flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit}>
            <div>
              <label
                htmlFor="email"
                className="block text-xs font-medium text-slate-300 uppercase tracking-wider mb-1"
              >
                Email Address
              </label>
              <div className="relative rounded-md shadow-sm">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
                  <Mail className="h-4 w-4 text-slate-400" />
                </div>
                <input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="radiologist@hospital.org"
                  className="block w-full rounded-md border border-slate-600 bg-slate-900/60 pl-10 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="password"
                className="block text-xs font-medium text-slate-300 uppercase tracking-wider mb-1"
              >
                Password
              </label>
              <div className="relative rounded-md shadow-sm">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
                  <Lock className="h-4 w-4 text-slate-400" />
                </div>
                <input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="block w-full rounded-md border border-slate-600 bg-slate-900/60 pl-10 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-md shadow-sm text-sm font-semibold text-white bg-primary-600 hover:bg-primary-500 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50 transition-colors"
            >
              {isLoading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          {/* Quick Demo Logins Helper */}
          <div className="mt-6 border-t border-slate-700 pt-4">
            <p className="text-xs text-slate-400 mb-2 font-medium">
              Demo Credentials (Click to prefill):
            </p>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <button
                type="button"
                onClick={() =>
                  fillDemoAccount('radiologist@hospital.org', 'RadiologistPass123!')
                }
                className="p-2 rounded bg-slate-900/60 border border-slate-700 text-slate-300 hover:border-slate-500 text-left transition-colors"
              >
                <span className="font-semibold block text-primary-400">Radiologist</span>
                <span className="text-[10px] text-slate-500 block truncate">
                  radiologist@hospital.org
                </span>
              </button>
              <button
                type="button"
                onClick={() =>
                  fillDemoAccount('admin@hospital.org', 'AdminSecurePass123!')
                }
                className="p-2 rounded bg-slate-900/60 border border-slate-700 text-slate-300 hover:border-slate-500 text-left transition-colors"
              >
                <span className="font-semibold block text-purple-400">Admin</span>
                <span className="text-[10px] text-slate-500 block truncate">
                  admin@hospital.org
                </span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
