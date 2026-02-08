import './globals.css';
import { AuthProvider } from './context/AuthContext';
import FloatingChatIcon from './components/FloatingChatIcon';
import AIHeader from './components/AIHeader';

export const metadata = {
  title: 'Task Manager',
  description: 'A Next.js 14 task management application',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">
        <AuthProvider>
          <AIHeader />
          {children}
          <FloatingChatIcon />
        </AuthProvider>
      </body>
    </html>
  );
}
