import './globals.css';
export const metadata = { title: 'AI Sarkari Sahayak', description: 'सरकारी योजनाओं की जानकारी, अब आसान भाषा में' };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="hi"><body>{children}</body></html>;
}
