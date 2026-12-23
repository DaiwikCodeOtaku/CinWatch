import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = { title: 'CinWatch | Find your next favourite movie', description: 'Discover movies using hybrid recommendations from MovieLens.' }
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>
}
