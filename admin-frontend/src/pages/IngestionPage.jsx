/**
 * Ingestion Page — File upload, Confluence, and Meeting Bot (SRS §3.2).
 */
import { useState, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { uploadFile, configureConfluenceSync, dispatchMeetingBot } from '../api/client';

export default function IngestionPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [dragActive, setDragActive] = useState(false);
  const [uploadResults, setUploadResults] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [confUrl, setConfUrl] = useState('');
  const [confSpace, setConfSpace] = useState('');
  const [confToken, setConfToken] = useState('');
  const [confResult, setConfResult] = useState(null);
  const [meetingUrl, setMeetingUrl] = useState('');
  const [platform, setPlatform] = useState('meet');
  const [botResult, setBotResult] = useState(null);

  const handleDrop = useCallback(async (e) => {
    e.preventDefault(); setDragActive(false);
    const files = e.dataTransfer?.files || e.target?.files;
    if (!files?.length) return;
    setUploading(true);
    const results = [];
    for (const file of files) {
      try { const r = await uploadFile(file); results.push({name:file.name,status:'success',data:r}); }
      catch (err) { results.push({name:file.name,status:'error',error:err.message}); }
    }
    setUploadResults(prev => [...results,...prev]); setUploading(false);
  }, []);

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">Admin Panel</h1>
          <nav className="flex gap-2">
            <button onClick={() => navigate('/dashboard')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:bg-gray-800 transition">Dashboard</button>
            <button className="px-3 py-1.5 text-sm rounded-lg bg-gray-800 text-white">Ingestion</button>
            <button onClick={() => navigate('/users')} className="px-3 py-1.5 text-sm rounded-lg text-gray-400 hover:bg-gray-800 transition">Users</button>
            <button onClick={() => {logout();navigate('/login');}} className="text-gray-500 hover:text-red-400 text-sm ml-2">Logout</button>
          </nav>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">📄 File Upload</h2>
          <div onDragOver={e=>{e.preventDefault();setDragActive(true)}} onDragLeave={()=>setDragActive(false)} onDrop={handleDrop}
            className={`border-2 border-dashed rounded-xl p-8 text-center transition cursor-pointer ${dragActive?'border-blue-500 bg-blue-900/10':'border-gray-700'}`}>
            <input id="file-input" type="file" multiple accept=".pdf,.txt,.md" onChange={handleDrop} className="hidden"/>
            <label htmlFor="file-input" className="cursor-pointer">
              <p className="text-gray-300">{uploading?'Uploading...':'Drag & drop or click to browse'}</p>
              <p className="text-xs text-gray-500 mt-1">PDF, TXT, Markdown</p>
            </label>
          </div>
          {uploadResults.map((r,i)=>(
            <div key={i} className={`mt-2 p-3 rounded-lg text-sm ${r.status==='success'?'bg-emerald-900/20 border border-emerald-800 text-emerald-300':'bg-red-900/20 border border-red-800 text-red-300'}`}>
              {r.name} — {r.status==='success'?`✅ ${r.data.chunk_count} chunks`:`❌ ${r.error}`}
            </div>
          ))}
        </section>
        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">🔗 Confluence Sync</h2>
          <form onSubmit={async e=>{e.preventDefault();try{const r=await configureConfluenceSync({confluence_url:confUrl,space_key:confSpace,auth_token:confToken,auth_method:'pat',sync_interval_minutes:60});setConfResult({status:'success',data:r});}catch(err){setConfResult({status:'error',error:err.message})}}} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <input value={confUrl} onChange={e=>setConfUrl(e.target.value)} placeholder="Confluence URL" className="px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:ring-2 focus:ring-violet-500 focus:outline-none" required/>
            <input value={confSpace} onChange={e=>setConfSpace(e.target.value)} placeholder="Space Key" className="px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:ring-2 focus:ring-violet-500 focus:outline-none" required/>
            <input value={confToken} onChange={e=>setConfToken(e.target.value)} placeholder="API Token" type="password" className="px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:ring-2 focus:ring-violet-500 focus:outline-none" required/>
            <button type="submit" className="md:col-span-3 py-3 bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white font-semibold rounded-xl hover:from-violet-600 hover:to-fuchsia-600 transition">Sync Now</button>
          </form>
          {confResult&&<div className={`mt-4 p-3 rounded-lg text-sm ${confResult.status==='success'?'bg-emerald-900/20 text-emerald-300':'bg-red-900/20 text-red-300'}`}>{confResult.status==='success'?`✅ ${confResult.data.space_key}`:`❌ ${confResult.error}`}</div>}
        </section>
        <section className="bg-gray-900 border border-gray-800 rounded-2xl p-6">
          <h2 className="text-lg font-semibold text-white mb-4">🎙️ Meeting Bot</h2>
          <form onSubmit={async e=>{e.preventDefault();try{const r=await dispatchMeetingBot(meetingUrl,platform);setBotResult({status:'success',data:r})}catch(err){setBotResult({status:'error',error:err.message})}}} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <input value={meetingUrl} onChange={e=>setMeetingUrl(e.target.value)} placeholder="Meeting URL" className="md:col-span-2 px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white placeholder-gray-500 focus:ring-2 focus:ring-emerald-500 focus:outline-none" required/>
            <select value={platform} onChange={e=>setPlatform(e.target.value)} className="px-4 py-3 bg-gray-800 border border-gray-700 rounded-xl text-white">
              <option value="meet">Google Meet</option><option value="zoom">Zoom</option><option value="teams">MS Teams</option>
            </select>
            <button type="submit" className="md:col-span-3 py-3 bg-gradient-to-r from-emerald-500 to-teal-500 text-white font-semibold rounded-xl transition">Dispatch Bot</button>
          </form>
          {botResult&&<div className={`mt-4 p-3 rounded-lg text-sm ${botResult.status==='success'?'bg-emerald-900/20 text-emerald-300':'bg-red-900/20 text-red-300'}`}>{botResult.status==='success'?`✅ ${botResult.data.id}`:`❌ ${botResult.error}`}</div>}
        </section>
      </main>
    </div>
  );
}
