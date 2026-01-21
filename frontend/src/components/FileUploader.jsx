import React, { useState } from 'react';

const FileUploader = ({ onUpload }) => {
    const [isDragOver, setIsDragOver] = useState(false);

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragOver(false);
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            onUpload(Array.from(e.dataTransfer.files));
        }
    };

    const handleChange = (e) => {
        if (e.target.files && e.target.files.length > 0) {
            onUpload(Array.from(e.target.files));
        }
    };

    return (
        <div
            onDrop={handleDrop}
            onDragOver={(e) => { e.preventDefault(); setIsDragOver(true); }}
            onDragLeave={() => setIsDragOver(false)}
            className={`
        relative overflow-hidden group rounded-2xl p-12 text-center transition-all duration-300 cursor-pointer
        border-2 border-dashed
        ${isDragOver
                    ? 'border-blue-400 bg-blue-500/10 scale-[1.02]'
                    : 'border-slate-700/50 hover:border-blue-400/50 hover:bg-slate-800/50'
                }
      `}
        >
            {/* Glow Effect */}
            <div className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-purple-500/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />

            <input
                type="file"
                id="fileInput"
                className="hidden"
                accept="audio/*"
                multiple
                onChange={handleChange}
            />

            <label htmlFor="fileInput" className="relative z-10 cursor-pointer w-full h-full flex flex-col items-center justify-center">
                <div className={`
          p-5 rounded-full mb-6 transition-all duration-300
          ${isDragOver ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/25' : 'bg-slate-800 text-blue-400 shadow-md group-hover:scale-110 group-hover:bg-blue-500 group-hover:text-white'}
        `}>
                    <svg className="w-10 h-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                </div>

                <h3 className="text-2xl font-bold text-white mb-2 group-hover:text-blue-200 transition-colors">
                    Upload Audio Files
                </h3>

                <p className="text-slate-400 max-w-sm mx-auto mb-6 group-hover:text-slate-300 transition-colors">
                    Drag & drop your files here or click to browse. Supports simultaneous batch processing.
                </p>

                <span className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 border border-slate-600 rounded-full text-sm font-semibold text-slate-200 transition-all shadow-lg group-hover:shadow-blue-500/20 group-hover:border-blue-400/30">
                    Select Files
                </span>
            </label>
        </div>
    );
};

export default FileUploader;
