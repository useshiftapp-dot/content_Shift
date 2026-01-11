import { useState, useEffect } from 'react'
import {
  PenSquare,
  Bell
} from 'lucide-react'

function App() {
  const [contentType, setContentType] = useState('Daily Log')
  const [inputText, setInputText] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [status, setStatus] = useState(null) // { type: 'success' | 'error', message: string, draftId?: string }
  const [queueCount, setQueueCount] = useState(0)
  const [queueItems, setQueueItems] = useState([])

  const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8080'

  const handleSubmit = async () => {
    if (!inputText.trim()) return

    setIsLoading(true)
    setStatus(null)

    try {
      const response = await fetch(`${API_BASE}/api/generate-and-queue`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          input_text: inputText,
          content_type: contentType
        })
      })

      const data = await response.json()

      if (!response.ok) throw new Error(data.detail || 'Failed to queue')

      setStatus({
        type: 'success',
        message: 'Added to queue! Will be published automatically.',
        draftId: 'QUEUED'
      })
      setInputText('') // Clear form
    } catch (error) {
      console.error(error)
      setStatus({
        type: 'error',
        message: error.message || 'Something went wrong. Check the console.'
      })
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    // Poll queue status every 5 seconds
    const fetchQueue = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/queue-status`)
        if (res.ok) {
          const data = await res.json()
          setQueueCount(data.count)
          setQueueItems(data.items || [])
        }
      } catch (e) {
        console.error("Queue poll failed", e)
      }
    }

    fetchQueue()
    const interval = setInterval(fetchQueue, 5000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex min-h-screen bg-gray-50 text-slate-900 font-sans">

      {/* Sidebar - Minimized to just Profile */}
      <aside className="w-[280px] bg-white border-r border-gray-200 fixed h-full z-50 flex flex-col p-6 hidden md:flex">

        {/* User Profile / Brand */}
        <div className="mb-10">
          <div className="flex items-center gap-3 p-3 rounded-full hover:bg-gray-100 transition-colors cursor-pointer group">
            <img
              src="/profile.png"
              alt="Profile"
              className="w-10 h-10 rounded-full object-cover border border-gray-200"
            />
            <div className="flex flex-col">
              <span className="text-sm font-bold text-slate-900 leading-tight">Lucas Raymond</span>
              <div className="flex items-center gap-1 text-xs text-slate-500 font-medium group-hover:text-slate-700">
                <span>@Lucas_useshift</span>
                {/* Simple X logo SVG */}
                <svg viewBox="0 0 24 24" aria-hidden="true" className="h-3 w-3 fill-current"><g><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"></path></g></svg>
              </div>
            </div>
          </div>
        </div>

        {/* Queue Status Panel */}
        <div className="mb-8">
          <div className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-4 px-2">Processing Queue</div>

          <div className="bg-slate-50 border border-slate-100 rounded-xl overflow-hidden">
            {/* Header */}
            <div className="p-4 flex items-center justify-between border-b border-slate-100/50 bg-white/50">
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${queueCount > 0 ? 'bg-amber-400 animate-pulse' : 'bg-green-400'}`}></div>
                <span className="text-xs font-bold text-slate-700 uppercase">Status</span>
              </div>
              <span className="text-xs font-bold text-slate-900">{queueCount} pending</span>
            </div>

            {/* List */}
            <div className="max-h-60 overflow-y-auto">
              {queueCount === 0 || !queueItems.length ? (
                <div className="p-8 text-center text-xs text-slate-400 italic">
                  Queue is empty.<br />All drafts passed to Typefully.
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {queueItems.map((item) => (
                    <div key={item.id} className="p-3 hover:bg-white transition-colors">
                      <div className="flex justify-between items-start mb-1">
                        <span className="text-[10px] font-bold uppercase text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">{item.type}</span>
                        <span className="text-[10px] font-bold text-amber-600 bg-amber-50 px-1.5 py-0.5 rounded border border-amber-100">
                          {item.eta_label}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 line-clamp-2 leading-relaxed">
                        {item.text_preview}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Empty Nav - keeping structure for future or just spacer */}
        <div className="flex-1"></div>

      </aside>

      {/* Main Content */}
      <div className="flex-1 md:ml-[280px]">
        {/* Top Bar */}
        <header className="h-16 bg-white/80 backdrop-blur-md border-b border-gray-200 sticky top-0 z-40 px-8 flex items-center justify-between">
          <h2 className="text-xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
            New Content
          </h2>
          <div className="flex items-center gap-4">
            {status && status.type === 'success' && (
              <span className="text-sm font-medium text-green-600 bg-green-50 px-3 py-1 rounded-full border border-green-100 flex items-center gap-2 animate-pulse">
                ✨ Draft created (ID: {status.draftId})
              </span>
            )}
            <button className="p-2 text-slate-400 hover:text-slate-900 hover:bg-gray-100 rounded-full transition-all">
              <Bell size={20} />
            </button>
          </div>
        </header>

        {/* Dashboard Content - Single Focused Column */}
        <main className="p-8 max-w-3xl mx-auto flex flex-col gap-8 mt-8">

          {/* Input Card */}
          <div className="bg-white rounded-2xl border border-gray-200 p-8 shadow-sm shadow-gray-200/50 relative overflow-hidden">

            {status && status.type === 'error' && (
              <div className="mb-6 p-4 bg-red-50 text-red-600 rounded-xl border border-red-100 text-sm font-medium flex items-center gap-2">
                ⚠️ {status.message}
              </div>
            )}

            <div className="flex justify-between items-center mb-8">
              <h3 className="font-bold text-xl text-slate-800">Compose Draft</h3>
              <span className="px-3 py-1 bg-gray-100 text-gray-500 text-xs font-bold uppercase tracking-wider rounded-full">Typefully Sync</span>
            </div>

            <div className="space-y-6">
              <div>
                <label className="block text-sm font-semibold text-slate-500 mb-2">Strategy</label>
                <select
                  value={contentType}
                  onChange={(e) => setContentType(e.target.value)}
                  className="w-full p-4 bg-gray-50 border-gray-200 border rounded-xl focus:ring-2 focus:ring-slate-900 focus:border-transparent outline-none transition-all font-medium text-base appearance-none cursor-pointer hover:bg-white"
                >
                  <option value="Daily Log">Daily Log (Building in Public)</option>
                  <option value="Idea">Thought Leadership (Idea)</option>
                  <option value="Sales">Sales (PAS Framework)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-semibold text-slate-500 mb-2">Topic or Rough Notes</label>
                <textarea
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  disabled={isLoading}
                  className="w-full p-4 bg-gray-50 border-gray-200 border rounded-xl focus:ring-2 focus:ring-slate-900 focus:border-transparent outline-none h-64 resize-none transition-all placeholder:text-gray-400 text-base leading-relaxed disabled:opacity-50 disabled:cursor-not-allowed"
                  placeholder="What's going on today? Just dump your thoughts here..."
                ></textarea>
              </div>
              <div className="flex justify-end pt-4">
                <button
                  onClick={handleSubmit}
                  disabled={isLoading || !inputText.trim()}
                  className={`bg-slate-900 text-white px-8 py-4 rounded-full font-bold text-base hover:bg-slate-800 hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center gap-3 shadow-xl shadow-slate-900/10 disabled:opacity-70 disabled:hover:scale-100 ${isLoading ? 'cursor-wait' : ''}`}
                >
                  {isLoading ? (
                    <>
                      <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      Generating Magic...
                    </>
                  ) : (
                    <>
                      <PenSquare size={18} />
                      Create Draft in Typefully
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>

        </main>
      </div>
    </div>
  )
}

export default App
