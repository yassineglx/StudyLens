import React, { useCallback, useEffect, useState } from "react";
import {
  fetchDocumentDetail,
  fetchDocumentPage,
  fetchDocuments,
  fetchHealth,
  searchDocumentRegions,
  seedSampleDocuments,
  uploadPdfDocument,
} from "./api/client";
import { OutlineSidebar } from "./components/OutlineSidebar";
import { PageVisionStage } from "./components/PageVisionStage";
import { StatsModal } from "./components/StatsModal";
import { TopNav } from "./components/TopNav";
import { VisualIndexPane } from "./components/VisualIndexPane";
import {
  DEFAULT_CATEGORY_COLORS,
  type DocumentDetail,
  type DocumentSummary,
  type PageDetail,
  type RegionItem,
} from "./types";

export const App: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [activeDocId, setActiveDocId] = useState<string | null>(null);
  const [activeDoc, setActiveDoc] = useState<DocumentDetail | null>(null);
  const [currentPageNum, setCurrentPageNum] = useState<number>(1);
  const [currentPage, setCurrentPage] = useState<PageDetail | null>(null);
  const [regions, setRegions] = useState<RegionItem[]>([]);

  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [minConf, setMinConf] = useState<number>(0.35);
  const [showBoxes, setShowBoxes] = useState<boolean>(true);
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(null);

  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [statsOpen, setStatsOpen] = useState<boolean>(false);
  const [device, setDevice] = useState<string>("cuda");
  const [categoryColors, setCategoryColors] = useState<Record<string, string>>(
    DEFAULT_CATEGORY_COLORS
  );

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const health = await fetchHealth();
        if (!mounted) return;
        setDevice(health.device);
        if (health.category_colors) setCategoryColors(health.category_colors);

        let docs = await fetchDocuments(0.35);
        if (docs.length === 0) {
          docs = await seedSampleDocuments();
        }
        if (!mounted) return;
        setDocuments(docs);
        if (docs.length > 0) {
          setActiveDocId(docs[0].id);
        }
      } catch (err) {
        if (mounted) {
          setErrorBanner(
            err instanceof Error ? err.message : "Failed to initialize StudyLens."
          );
        }
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!activeDocId) return;
    let mounted = true;
    (async () => {
      try {
        const [detail, docs] = await Promise.all([
          fetchDocumentDetail(activeDocId, minConf),
          fetchDocuments(minConf),
        ]);
        if (!mounted) return;
        setActiveDoc(detail);
        setDocuments(docs);
      } catch (err) {
        if (mounted) {
          setErrorBanner(
            err instanceof Error ? err.message : "Failed to load document."
          );
        }
      }
    })();
    return () => {
      mounted = false;
    };
  }, [activeDocId, minConf]);

  useEffect(() => {
    if (!activeDocId) return;
    let mounted = true;
    (async () => {
      try {
        const page = await fetchDocumentPage(activeDocId, currentPageNum, 0.2);
        if (mounted) setCurrentPage(page);
      } catch (err) {
        if (mounted) {
          setErrorBanner(
            err instanceof Error ? err.message : "Failed to load PDF page."
          );
        }
      }
    })();
    return () => {
      mounted = false;
    };
  }, [activeDocId, currentPageNum]);

  useEffect(() => {
    if (!activeDocId) return;
    let mounted = true;
    (async () => {
      try {
        const res = await searchDocumentRegions({
          docId: activeDocId,
          category: selectedCategory,
          query: searchQuery,
          minConf,
        });
        if (mounted) setRegions(res.regions);
      } catch (err) {
        if (mounted) {
          setErrorBanner(
            err instanceof Error ? err.message : "Region search failed."
          );
        }
      }
    })();
    return () => {
      mounted = false;
    };
  }, [activeDocId, selectedCategory, searchQuery, minConf]);

  const handleSelectDoc = useCallback((docId: string) => {
    setActiveDocId(docId);
    setCurrentPageNum(1);
    setSelectedRegionId(null);
    setSelectedCategory("All");
    setSearchQuery("");
  }, []);

  const handleJumpToPage = useCallback((pageNum: number, regionId?: string) => {
    setCurrentPageNum(pageNum);
    setSelectedRegionId(regionId ?? null);
  }, []);

  const handleJumpToRegion = useCallback((reg: RegionItem) => {
    setCurrentPageNum(reg.page_number);
    setSelectedRegionId(reg.id);
    setShowBoxes(true);
  }, []);

  const handleUploadFile = useCallback(
    async (file: File) => {
      setIsUploading(true);
      setErrorBanner(null);
      try {
        const uploaded = await uploadPdfDocument(file);
        const docs = await fetchDocuments(minConf);
        setDocuments(docs);
        setActiveDocId(uploaded.id);
        setActiveDoc(uploaded);
        setCurrentPageNum(1);
        setSelectedCategory("All");
        setSearchQuery("");
        setSelectedRegionId(null);
      } catch (err) {
        setErrorBanner(err instanceof Error ? err.message : "Upload failed.");
      } finally {
        setIsUploading(false);
      }
    },
    [minConf]
  );

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (
        document.activeElement?.tagName === "INPUT" ||
        document.activeElement?.tagName === "SELECT"
      ) {
        return;
      }
      if (e.key === "ArrowRight" && activeDoc && currentPageNum < activeDoc.page_count) {
        setCurrentPageNum((p) => p + 1);
      } else if (e.key === "ArrowLeft" && currentPageNum > 1) {
        setCurrentPageNum((p) => p - 1);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeDoc, currentPageNum]);

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-slate-950 text-slate-100">
      <TopNav
        documents={documents}
        activeDoc={activeDoc}
        onSelectDoc={handleSelectDoc}
        onUploadFile={handleUploadFile}
        isUploading={isUploading}
        minConf={minConf}
        onChangeMinConf={setMinConf}
        showBoxes={showBoxes}
        onToggleBoxes={() => setShowBoxes((v) => !v)}
        onOpenStats={() => setStatsOpen(true)}
        device={device}
      />

      {errorBanner && (
        <div className="bg-rose-950/90 border-b border-rose-700 px-4 py-2 text-xs text-rose-200 flex items-center justify-between">
          <span>{errorBanner}</span>
          <button
            type="button"
            onClick={() => setErrorBanner(null)}
            className="underline font-semibold cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="flex-1 flex min-h-0">
        <OutlineSidebar
          doc={activeDoc}
          currentPage={currentPageNum}
          onJumpToPage={handleJumpToPage}
        />

        <PageVisionStage
          page={currentPage}
          pageCount={activeDoc?.page_count ?? 1}
          minConf={minConf}
          showBoxes={showBoxes}
          selectedRegionId={selectedRegionId}
          onSelectRegion={handleJumpToRegion}
          onChangePage={(p) => handleJumpToPage(p)}
          categoryColors={categoryColors}
        />

        <VisualIndexPane
          doc={activeDoc}
          regions={regions}
          selectedCategory={selectedCategory}
          onSelectCategory={setSelectedCategory}
          searchQuery={searchQuery}
          onChangeSearch={setSearchQuery}
          selectedRegionId={selectedRegionId}
          onJumpToRegion={handleJumpToRegion}
          categoryColors={categoryColors}
        />
      </div>

      <StatsModal
        doc={activeDoc}
        open={statsOpen}
        onClose={() => setStatsOpen(false)}
      />
    </div>
  );
};

export default App;
