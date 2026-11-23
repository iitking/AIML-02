import type { ReactNode } from 'react'
import { DisclaimerBanner } from '@/components/ui/DisclaimerBanner'
import { Navbar } from './Navbar'
import { Sidebar } from './Sidebar'

interface LayoutProps {
  children: ReactNode
}

/**
 * Layout
 * Root page shell: DisclaimerBanner + Navbar fixed at top, Sidebar on left,
 * main content area on the right.
 */
export function Layout({ children }: LayoutProps) {
  return (
    <div className="flex min-h-screen flex-col">
      {/* Disclaimer banner — always rendered at the very top */}
      <DisclaimerBanner />

      {/* Top nav */}
      <Navbar />

      {/* Body: sidebar + main */}
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-auto bg-gray-50 p-6">
          {children}
        </main>
      </div>
    </div>
  )
}
