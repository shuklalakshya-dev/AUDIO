import React, { useState, useEffect } from 'react';
import FileUploader from './components/FileUploader';
import ResultsDisplay from './components/ResultsDisplay';

const API_BASE = 'http://localhost:8000';

function App() {
    const [items, setItems] = useState([]);

    const handleUpload = async (files) => {
        const newItems = files.map(f => ({
            id: Math.random().toString(36).substr(2, 9),
            file: f,
            jobId: null,
            status: 'idle',
            result: null,
            error: null
        }));

        setItems(prev => [...prev, ...newItems]);
        newItems.forEach(item => uploadItem(item));
    };

    const uploadItem = async (item) => {
        updateItemStatus(item.id, 'uploading');
        const formData = new FormData();
        formData.append('file', item.file);

        try {
            const response = await fetch(`${API_BASE}/detect`, { method: 'POST', body: formData });
            if (!response.ok) throw new Error('Upload failed');
            const data = await response.json();
            updateItemState(item.id, { jobId: data.job_id, status: 'processing' });
        } catch (err) {
            console.error(err);
            updateItemState(item.id, { status: 'error', error: 'Upload failed' });
        }
    };

    const updateItemStatus = (id, status) => {
        setItems(prev => prev.map(i => i.id === id ? { ...i, status } : i));
    };

    const updateItemState = (id, updates) => {
        setItems(prev => prev.map(i => i.id === id ? { ...i, ...updates } : i));
    };

    useEffect(() => {
        const interval = setInterval(async () => {
            const processingItems = items.filter(i => i.status === 'processing' && i.jobId);
            if (processingItems.length === 0) return;

            processingItems.forEach(async (item) => {
                try {
                    const res = await fetch(`${API_BASE}/status/${item.jobId}`);
                    const data = await res.json();
                    if (data.status === 'completed') updateItemState(item.id, { status: 'completed', result: data.result });
                    else if (data.status === 'failed') updateItemState(item.id, { status: 'error', error: data.error || 'Failed' });
                } catch (err) { console.error("Polling error", err); }
            });
        }, 1500);
        return () => clearInterval(interval);
    }, [items]);

    const clearCompleted = () => {
        setItems(prev => prev.filter(i => i.status !== 'completed' && i.status !== 'error'));
    }

    return (
        <div className="min-h-screen text-slate-200 font-sans p-6 md:p-12">
            <div className="max-w-7xl mx-auto">
                <header className="mb-16 text-center relative">
                    <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-blue-500/20 rounded-full blur-[100px] -z-10 pointer-events-none"></div>

                    <h1 className="text-5xl md:text-6xl font-black bg-clip-text text-transparent bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400 mb-4 tracking-tight drop-shadow-sm">
                        SonicLingua
                    </h1>
                    <p className="text-slate-400 text-lg max-w-2xl mx-auto leading-relaxed">
                        AI-Powered Language Identification. <br />
                        <span className="text-slate-500 text-sm">Upload massive audio batches and let our neural networks detect dialects in seconds.</span>
                    </p>
                </header>

                <section className="mb-16 max-w-3xl mx-auto">
                    <FileUploader onUpload={handleUpload} />
                </section>

                {items.length > 0 && (
                    <div className="animate-fade-in">
                        <div className="flex justify-between items-end mb-8 border-b border-slate-700/50 pb-4">
                            <div>
                                <h2 className="text-2xl font-bold text-white flex items-center gap-2">
                                    <span>Processing Queue</span>
                                    <span className="px-2.5 py-0.5 rounded-full bg-slate-800 border border-slate-700 text-sm text-slate-400">
                                        {items.length}
                                    </span>
                                </h2>
                            </div>
                            {items.some(i => i.status === 'completed' || i.status === 'error') && (
                                <button
                                    onClick={clearCompleted}
                                    className="text-sm font-medium text-slate-400 hover:text-white transition-colors px-4 py-2 hover:bg-slate-800 rounded-lg"
                                >
                                    Clear Finished
                                </button>
                            )}
                        </div>

                        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-6">
                            {items.map(item => (
                                <div key={item.id} className="glass-card rounded-2xl p-6 flex flex-col relative overflow-hidden group">
                                    {/* Status Indicator Stripe */}
                                    <div className={`absolute top-0 left-0 right-0 h-1 transition-colors duration-500 ${item.status === 'processing' ? 'bg-indigo-500 animate-pulse' :
                                            item.status === 'completed' ? 'bg-green-500' :
                                                item.status === 'error' ? 'bg-red-500' :
                                                    'bg-slate-700'
                                        }`} />

                                    <div className="flex items-center justify-between mb-4 mt-2">
                                        <div className="flex items-center gap-4 overflow-hidden">
                                            <div className={`
                                w-12 h-12 rounded-xl flex-shrink-0 flex items-center justify-center text-xl shadow-lg transition-colors duration-300
                                ${item.status === 'completed' ? 'bg-green-500/20 text-green-400' : 'bg-slate-800 text-slate-400 group-hover:bg-indigo-500/20 group-hover:text-indigo-300'}
                              `}>
                                                {item.status === 'completed' ? '✓' : '♪'}
                                            </div>
                                            <div className="min-w-0">
                                                <p className="font-semibold text-slate-200 truncate" title={item.file.name}>{item.file.name}</p>
                                                <p className="text-xs text-slate-500 font-mono mt-0.5">{(item.file.size / 1024 / 1024).toFixed(2)} MB</p>
                                            </div>
                                        </div>

                                        {/* Mini Status */}
                                        <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 bg-slate-900/50 px-2 py-1 rounded">
                                            {item.status}
                                        </div>
                                    </div>

                                    {item.status === 'processing' && (
                                        <div className="w-full bg-slate-700/30 rounded-full h-1 mb-4 overflow-hidden">
                                            <div className="bg-indigo-500 h-1 rounded-full animate-progress w-full origin-left-right"></div>
                                        </div>
                                    )}

                                    {item.error && (
                                        <div className="text-red-400 text-xs bg-red-500/10 border border-red-500/20 p-3 rounded-lg mt-auto">
                                            {item.error}
                                        </div>
                                    )}

                                    {item.result && (
                                        <div className="mt-auto">
                                            <ResultsDisplay result={item.result} compact={true} />
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

export default App;
