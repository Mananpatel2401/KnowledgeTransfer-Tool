/**
 * Users Page — Admin user & SID management (SRS §3.2C).
 */
import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { listUsers, updateUserSids } from '../api/client';

export default function UsersPage() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editingUser, setEditingUser] = useState(null);
  const [sidInput, setSidInput] = useState('');
  const [msg, setMsg] = useState('');

  useEffect(() => { loadUsers(); }, []);

  const loadUsers = async () => {
    try { const u = await listUsers(); setUsers(u); } catch {} finally { setLoading(false); }
  };

  const handleSaveSids = async () => {
    if (!editingUser) return;
    const sids = sidInput.split(',').map(s => s.trim()).filter(Boolean);
    try {
      await updateUserSids(editingUser.id, sids);
      setMsg(`✅ SIDs updated for ${editingUser.username}`);
      setEditingUser(null); setSidInput('');
      loadUsers();
    } catch (err) { setMsg(`❌ ${err.message}`); }
  };

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">Admin Panel</h1>
          <nav className="flex gap-2">
            <button onClick={() => navigate('/dashboard')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:bg-gray-800 transition">Dashboard</button>
            <button onClick={() => navigate('/ingestion')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:bg-gray-800 transition">Ingestion</button>
            <button className="px-3 py-1.5 text-sm rounded-lg bg-gray-800 text-white">Users</button>
            <button onClick={() => {logout();navigate('/login');}} className="text-gray-500 hover:text-red-400 text-sm ml-2">Logout</button>
          </nav>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-white mb-6">User & Permission Management</h2>
        {msg && <div className="mb-4 p-3 rounded-lg bg-gray-900 border border-gray-800 text-sm text-gray-300">{msg}</div>}
        {loading ? (
          <div className="text-gray-400">Loading users...</div>
        ) : (
          <div className="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-800 text-left text-xs uppercase text-gray-500">
                  <th className="px-6 py-4">Username</th><th className="px-6 py-4">Email</th>
                  <th className="px-6 py-4">Role</th><th className="px-6 py-4">SIDs</th>
                  <th className="px-6 py-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map(u => (
                  <tr key={u.id} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition">
                    <td className="px-6 py-4 text-sm text-white font-medium">{u.username}</td>
                    <td className="px-6 py-4 text-sm text-gray-400">{u.email || '—'}</td>
                    <td className="px-6 py-4"><span className={`text-xs px-2 py-1 rounded-full ${u.role==='admin'?'bg-violet-900/40 text-violet-300':'bg-blue-900/40 text-blue-300'}`}>{u.role}</span></td>
                    <td className="px-6 py-4">
                      <div className="flex flex-wrap gap-1">
                        {u.sids?.map(s => <span key={s} className="text-xs px-2 py-0.5 rounded bg-gray-800 text-gray-400">{s}</span>)}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <button onClick={() => {setEditingUser(u);setSidInput(u.sids?.join(', ')||'');}}
                        className="text-xs text-violet-400 hover:text-violet-300 transition">Edit SIDs</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {editingUser && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setEditingUser(null)}>
            <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 w-full max-w-md" onClick={e => e.stopPropagation()}>
              <h3 className="text-lg font-semibold text-white mb-4">Edit SIDs — {editingUser.username}</h3>
              <input value={sidInput} onChange={e => setSidInput(e.target.value)} placeholder="Comma-separated SIDs"
                className="w-full px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:ring-2 focus:ring-violet-500 focus:outline-none mb-4"/>
              <div className="flex gap-3">
                <button onClick={handleSaveSids} className="flex-1 py-2 bg-violet-600 text-white rounded-xl hover:bg-violet-700 transition">Save</button>
                <button onClick={() => setEditingUser(null)} className="flex-1 py-2 bg-gray-800 text-gray-300 rounded-xl hover:bg-gray-700 transition">Cancel</button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
