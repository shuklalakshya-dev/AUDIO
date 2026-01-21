import React from 'react';

const ResultsDisplay = ({ result, compact = false }) => {
    if (!result) return null;

    const { primary_language, confidence, secondary_languages } = result;

    // Convert secondary_languages dict to sorted array
    const secondaryList = Object.entries(secondary_languages || {})
        .sort(([, a], [, b]) => b - a)
        .filter(([lang]) => lang !== primary_language);

    // Compact Mode (for Grid View)
    if (compact) {
        return (
            <div className="mt-4 animate-fade-in border-t border-slate-700/50 pt-4">
                <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-blue-400"></span>
                        <div className="text-xl font-bold text-white tracking-tight" title={primary_language}>
                            {primary_language}
                        </div>
                    </div>
                    <div className="px-2 py-0.5 bg-green-500/10 border border-green-500/20 rounded text-green-400 font-mono text-xs font-bold">
                        {confidence}%
                    </div>
                </div>

                <div className="space-y-2">
                    {secondaryList.slice(0, 3).map(([lang, ratio]) => (
                        <div key={lang} className="relative h-6 bg-slate-900/50 rounded-md overflow-hidden flex items-center px-2">
                            {/* Background Bar */}
                            <div
                                className="absolute left-0 top-0 bottom-0 bg-slate-700/30 transition-all duration-500"
                                style={{ width: `${ratio * 100}%` }}
                            />

                            <div className="flex justify-between w-full relative z-10 text-[10px] items-center">
                                <span className="text-slate-300 font-medium">{lang}</span>
                                <span className="text-slate-400 font-mono">{(ratio * 100).toFixed(1)}%</span>
                            </div>
                        </div>
                    ))}
                    {secondaryList.length > 3 && (
                        <div className="text-[10px] text-center text-slate-500 mt-1">+{secondaryList.length - 3} other languages detected</div>
                    )}
                </div>
            </div>
        );
    }

    // Full Mode (Kept simple for now, as batch mode is primary)
    return <div>{JSON.stringify(result)}</div>;
};

export default ResultsDisplay;
