import React, { useRef } from "react";
import {
  BarChart3,
  Cpu,
  Download,
  Eye,
  EyeOff,
  FileUp,
  Layers,
  Loader2,
  SlidersHorizontal,
} from "lucide-react";
import type { DocumentDetail, DocumentSummary, EngineMode } from "../types";

interface TopNavProps {
  documents: DocumentSummary[];
  activeDoc: DocumentDetail | null;
  onSelectDoc: (docId: string) => void;
  onUploadFile: (file: File) => void;
  isUploading: boolean;
  engineMode: EngineMode;
  onChangeEngineMode: (mode: EngineMode) => void;
  customCnnReady: boolean;
  minConf: number;
  onChangeMinConf: (val: number) => void;
  showBoxes: boolean;
  onToggleBoxes: () => void;
  onOpenStats: () => void;
  device: string;
}

export const TopNav: React.FC<TopNavProps> = ({
  documents,
  activeDoc,
  onSelectDoc,
  onUploadFile,
  isUploading,
  engineMode,
  onChangeEngineMode,
  customCnnReady,
  minConf,
  onChangeMinConf,
  showBoxes,
  onToggleBoxes,
  onOpenStats,
  device,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) {
      onUploadFile(f);
      e.target.value = "";
    }
  };

  return (
    <header className="h-15 border-b border-slate-800 bg-slate-900/95 px-4 flex items-center justify-between gap-3 shrink-0">
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="flex items-center gap-2.5 shrink-0">
          <div className="w-9 h-9 rounded-lg bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400 shrink-0">
            <Layers className="w-5 h-5" />
          </div>
          <div className="shrink-0">
            <div className="flex items-center gap-2 whitespace-nowrap">
              <span className="font-bold tracking-tight text-white text-base">
                StudyLens
              </span>
              <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 whitespace-nowrap">
                CNN Visual Indexer
              </span>
            </div>
            <p className="text-[11px] text-slate-400 leading-none mt-0.5 whitespace-nowrap">
              YOLOv8m-DocLayNet · Dual-CNN Engine
            </p>
          </div>
        </div>

        <div className="h-6 w-px bg-slate-800 mx-1" />

        <select
          aria-label="Select indexed PDF document"
          value={activeDoc?.id ?? ""}
          onChange={(e) => onSelectDoc(e.target.value)}
          className="bg-slate-950 border border-slate-700/80 rounded-lg px-2.5 py-1.5 text-xs text-slate-100 max-w-52 truncate focus:outline-none focus:border-indigo-500"
        >
          {documents.map((doc) => (
            <option key={doc.id} value={doc.id}>
              {doc.title} ({doc.page_count}p)
            </option>
          ))}
        </select>

        <select
          aria-label="Select CNN Vision Engine"
          disabled={isUploading}
          value={engineMode}
          onChange={(e) => onChangeEngineMode(e.target.value as EngineMode)}
          className="bg-slate-950 border border-indigo-500/40 rounded-lg px-2.5 py-1.5 text-xs text-indigo-200 font-semibold max-w-56 truncate focus:outline-none focus:border-indigo-400 cursor-pointer"
        >
          <option value="yolov8m">★ YOLOv8m-DocLayNet (Best · 94% mAP)</option>
          {customCnnReady && (
            <option value="custom_cnn">Custom 4-Block CNN (Scratch · 75% Acc)</option>
          )}
          {customCnnReady && (
            <option value="hybrid">Hybrid Dual-CNN Ensemble</option>
          )}
        </select>

        <input
          ref={inputRef}
          data-testid="pdf-upload-input"
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={handleFileChange}
        />
        <button
          type="button"
          disabled={isUploading}
          onClick={() => inputRef.current?.click()}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-60 text-white text-xs font-semibold whitespace-nowrap shrink-0 transition cursor-pointer"
        >
          {isUploading ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Indexing PDF...
            </>
          ) : (
            <>
              <FileUp className="w-3.5 h-3.5" />
              Upload PDF
            </>
          )}
        </button>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        {activeDoc && (
          <div className="hidden 2xl:flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-medium whitespace-nowrap shrink-0">
            <Cpu className="w-3.5 h-3.5 shrink-0" />
            <span>
              {activeDoc.ms_per_page.toFixed(1)} ms/p · {device.toUpperCase()}
            </span>
          </div>
        )}

        <div className="flex items-center gap-2 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1">
          <SlidersHorizontal className="w-3.5 h-3.5 text-slate-400" />
          <label htmlFor="conf-slider" className="text-xs text-slate-400">
            Conf
          </label>
          <input
            id="conf-slider"
            type="range"
            min={0.2}
            max={0.9}
            step={0.05}
            value={minConf}
            onChange={(e) => onChangeMinConf(parseFloat(e.target.value))}
            className="w-22 accent-indigo-500 cursor-pointer"
          />
          <span className="text-xs font-mono font-semibold text-indigo-300 w-9 text-right">
            {Math.round(minConf * 100)}%
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleBoxes}
          className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs font-medium transition cursor-pointer ${
            showBoxes
              ? "bg-slate-800 border-slate-700 text-slate-100"
              : "bg-slate-950 border-slate-800 text-slate-400"
          }`}
        >
          {showBoxes ? (
            <Eye className="w-3.5 h-3.5 text-indigo-400" />
          ) : (
            <EyeOff className="w-3.5 h-3.5" />
          )}
          Boxes
        </button>

        {activeDoc && (
          <>
            <button
              type="button"
              onClick={onOpenStats}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800 text-xs font-medium text-slate-200 transition cursor-pointer"
            >
              <BarChart3 className="w-3.5 h-3.5 text-indigo-400" />
              Analytics
            </button>
            <a
              href={`/api/documents/${activeDoc.id}/export?format=json&min_conf=${minConf.toFixed(2)}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800 text-xs font-medium text-slate-200 transition"
            >
              <Download className="w-3.5 h-3.5 text-emerald-400" />
              Export JSON
            </a>
          </>
        )}
      </div>
    </header>
  );
};
