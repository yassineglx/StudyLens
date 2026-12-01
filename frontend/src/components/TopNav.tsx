import React, { useRef } from "react";
import {
  BarChart3,
  ChevronDown,
  Download,
  FileText,
  Loader2,
  Plus,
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
    <header className="h-14 border-b border-[#262B38] bg-[#14171F] px-5 flex items-center justify-between gap-4 shrink-0 whitespace-nowrap select-none">
      {/* Left: Minimalist StudyLens Brand, Divider, Document Switcher & Upload */}
      <div className="flex items-center gap-2.5 min-w-0">
        <div className="flex items-center gap-2.5 shrink-0">
          <div className="w-7 h-7 rounded-lg bg-[#4F46E5] border border-white/10 flex items-center justify-center text-[#F4F5F7] shrink-0">
            <svg
              className="w-4 h-4"
              fill="none"
              stroke="currentColor"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="10" />
              <path d="m14.31 8 5.74 9.94" />
              <path d="M9.69 8h11.48" />
              <path d="m7.38 12 5.74-9.94" />
              <path d="M9.69 16 3.95 6.06" />
              <path d="M14.31 16H2.83" />
              <path d="m16.62 12-5.74 9.94" />
            </svg>
          </div>
          <span className="font-semibold tracking-tight text-[#F4F5F7] text-[15px]">
            StudyLens
          </span>
        </div>

        <div className="h-4 w-px bg-[#262B38] mx-1.5 shrink-0" />

        <div className="relative flex items-center min-w-0">
          <FileText className="w-3.5 h-3.5 text-[#8B93A7] pointer-events-none absolute left-3" />
          <select
            aria-label="Select indexed PDF document"
            value={activeDoc?.id ?? ""}
            disabled={documents.length === 0 || isUploading}
            onChange={(e) => onSelectDoc(e.target.value)}
            className="h-8 bg-[#0E1015] hover:bg-[#1B1F2A] border border-[#262B38] focus:border-[#4F46E5] rounded-full pl-8 pr-7 text-xs font-medium text-[#F4F5F7] max-w-60 truncate appearance-none focus:outline-none transition-colors cursor-pointer disabled:opacity-60"
          >
            {documents.length === 0 ? (
              <option value="" className="bg-[#14171F] text-[#8B93A7]">
                No documents indexed
              </option>
            ) : (
              documents.map((doc) => (
                <option
                  key={doc.id}
                  value={doc.id}
                  className="bg-[#14171F] text-[#F4F5F7]"
                >
                  {doc.title} ({doc.page_count}p)
                </option>
              ))
            )}
          </select>
          <ChevronDown className="w-3.5 h-3.5 text-[#8B93A7] pointer-events-none absolute right-2.5" />
        </div>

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
          className="h-8 inline-flex items-center gap-1.5 px-3 rounded-lg border border-[#262B38] bg-transparent hover:bg-[#1B1F2A] hover:border-[#363D4F] disabled:opacity-55 text-[#F4F5F7] text-xs font-medium shrink-0 transition-colors cursor-pointer"
        >
          {isUploading ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin text-[#4F46E5]" />
              <span>Indexing PDF...</span>
            </>
          ) : (
            <>
              <Plus className="w-3.5 h-3.5 text-[#8B93A7]" />
              <span>Upload PDF</span>
            </>
          )}
        </button>
      </div>

      {/* Right: Engine Selector Pill w/ Real Telemetry, Analytics & Export */}
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="h-8 rounded-full bg-[#0E1015] border border-[#262B38] hover:border-[#363D4F] px-3 flex items-center gap-2 transition-colors">
          {isUploading ? (
            <Loader2 className="w-3 h-3 animate-spin text-[#4F46E5] shrink-0" />
          ) : (
            <span
              className="w-1.5 h-1.5 rounded-full bg-[#059669] shrink-0"
              aria-hidden="true"
            />
          )}

          <div className="relative flex items-center">
            <select
              aria-label="Select CNN Vision Engine"
              disabled={isUploading}
              value={engineMode}
              onChange={(e) => onChangeEngineMode(e.target.value as EngineMode)}
              className="bg-transparent pr-4 text-xs font-medium text-[#F4F5F7] appearance-none focus:outline-none cursor-pointer disabled:opacity-60"
            >
              <option value="yolov8m" className="bg-[#14171F] text-[#F4F5F7]">
                YOLOv8m-DocLayNet
              </option>
              {customCnnReady && (
                <option value="custom_cnn" className="bg-[#14171F] text-[#F4F5F7]">
                  Custom CNN
                </option>
              )}
              {customCnnReady && (
                <option value="hybrid" className="bg-[#14171F] text-[#F4F5F7]">
                  Hybrid
                </option>
              )}
            </select>
            <ChevronDown className="w-3 h-3 text-[#8B93A7] pointer-events-none absolute right-0" />
          </div>

          {activeDoc && (
            <>
              <span className="h-3 w-px bg-[#262B38] shrink-0" />
              <span className="hidden md:inline font-mono tabular-nums text-[11px] text-[#8B93A7]">
                {activeDoc.ms_per_page.toFixed(1)} ms/p · {device.toUpperCase()}
              </span>
            </>
          )}
        </div>

        {activeDoc && (
          <>
            <button
              type="button"
              onClick={onOpenStats}
              className="h-8 inline-flex items-center gap-1.5 px-3 rounded-lg border border-[#262B38] bg-transparent hover:bg-[#1B1F2A] text-[#8B93A7] hover:text-[#F4F5F7] text-xs font-medium transition-colors cursor-pointer"
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Analytics</span>
            </button>

            <a
              href={`/api/documents/${activeDoc.id}/export?format=json&min_conf=${minConf.toFixed(2)}`}
              target="_blank"
              rel="noreferrer"
              className="h-8 inline-flex items-center gap-1.5 px-3.5 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] border border-white/10 text-[#F4F5F7] text-xs font-medium transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export</span>
            </a>
          </>
        )}
      </div>
    </header>
  );
};
