/**
 * Admin Dashboard Page
 *
 * @description Overview dashboard with stats cards and navigation to ingestion and users.
 */
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/login'); };

  const cards = [
    { title: 'File Ingestion', desc: 'Upload PDFs, documents, and manage Confluence sync', icon: '📄', path: '/ingestion', color: 'from-blue-500 to-cyan-500' },
    { title: 'User Management', desc: 'Manage users, roles, and SID permissions', icon: '👥', path: '/users', color: 'from-violet-500 to-fuchsia-500' },
    { title: 'Meeting Bot', desc: 'Dispatch bots to record and transcribe meetings', icon: '🎙️', path: '/ingestion', color: 'from-emerald-500 to-teal-500' },
  ];

  return (
    <div className="min-h-screen bg-gray-950">
      {/* Header */}
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
              Admin Control Panel
            </h1>
            <p className="text-xs text-gray-500">Knowledge Transfer Platform</p>
          </div>
          <div className="flex items-center gap-4">
            <nav className="flex gap-2">
              <button onClick={() => navigate('/dashboard')} className="px-3 py-1.5 text-sm rounded-lg bg-gray-800 text-white">Dashboard</button>
              <button onClick={() => navigate('/ingestion')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:text-white hover:bg-gray-800 transition">Ingestion</button>
              <button onClick={() => navigate('/users')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:text-white hover:bg-gray-800 transition">Users</button>
            </nav>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400">{user?.username}</span>
              <button onClick={handleLogout} className="text-gray-500 hover:text-red-400 transition text-sm">Logout</button>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-white mb-6">Welcome back, {user?.username}</h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {cards.map(card => (
            <button key={card.title} onClick={() => navigate(card.path)}
              className="text-left bg-gray-900 border border-gray-800 rounded-2xl p-6 hover:border-gray-700 transition group">
              <div className={`inline-flex items-center justify-center w-12 h-12 rounded-xl bg-gradient-to-br ${card.color} mb-4 text-2xl`}>
                {card.icon}
              </div>
              <h3 className="text-lg font-semibold text-white group-hover:text-violet-300 transition">{card.title}</h3>
              <p className="mt-2 text-sm text-gray-400">{card.desc}</p>
            </button>
          ))}
        </div>
      </main>
    </div>
  );
}
