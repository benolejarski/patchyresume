import './globals.css';
import type { ReactNode } from 'react';

export const metadata = {
  title: 'Resume Patcher RAG',
  description: 'Local-first resume patching with RAG.'
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
