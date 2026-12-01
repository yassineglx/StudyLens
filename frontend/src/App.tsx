import React, { useCallback, useEffect, useState } from "react";
import {
  fetchDocumentDetail,
  fetchDocumentPage,
  fetchDocuments,
  fetchHealth,
  inspectRegionCustomCnn,
  reanalyzeDocumentWithEngine,
  searchDocumentRegions,
  seedSampleDocuments,
  uploadPdfDocument,
} from "./api/client";
import { CustomCnnModal } from "./components/CustomCnnModal";
import { OutlineSidebar } from "./components/OutlineSidebar";
import { PageVisionStage } from "./components/PageVisionStage";
import { StatsModal } from "./components/StatsModal";
import { TopNav } from "./components/TopNav";
import { VisualIndexPane } from "./components/VisualIndexPane";
import {
  DEFAULT_CATEGORY_COLORS,
  type CustomCnnExplanation,
  type DocumentDetail,
  type DocumentSummary,
  type EngineMode,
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
  const [docRegions, setDocRegions] = useState<RegionItem[]>([]);

  const [selectedCategory, setSelectedCategory] = useState<string>("All");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [minConf, setMinConf] = useState<number>(0.35);
  const [showBoxes, setShowBoxes] = useState<boolean>(true);
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(null);

  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [engineMode, setEngineMode] = useState<EngineMode>("yolov8m");
  const [customCnnReady, setCustomCnnReady] = useState<boolean>(true);
  const [cnnModalOpen, setCnnModalOpen] = useState<boolean>(false);
  const [cnnModalLoading, setCnnModalLoading] = useState<boolean>(false);
  const [cnnModalRegion, setCnnModalRegion] = useState<RegionItem | null>(null);
  const [cnnExplanation, setCnnExplanation] =
    useState<CustomCnnExplanation | null>(null);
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
        setCustomCnnReady(Boolean(health.custom_cnn_ready ?? true));
        if (health.default_engine) setEngineMode(health.default_engine);
        const initConf = health.default_ui_conf ?? 0.35;
        if (health.default_ui_conf !== undefined) setMinConf(initConf);
        if (health.category_colors) setCategoryColors(health.category_colors);

        let docs = await fetchDocuments(initConf);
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
        const [detail, docs, allRegs] = await Promise.all([
          fetchDocumentDetail(activeDocId, minConf),
          fetchDocuments(minConf),
          searchDocumentRegions({
            docId: activeDocId,
            minConf,
            limit: 2000,
          }),
        ]);
        if (!mounted) return;
        setActiveDoc(detail);
        if (detail.engine_used) {
          setEngineMode(detail.engine_used);
        }
        setDocuments(docs);
        setDocRegions(allRegs.regions);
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
        const uploaded = await uploadPdfDocument(file, engineMode);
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
    [minConf, engineMode]
  );

  const handleChangeEngineMode = useCallback(
    async (newMode: EngineMode) => {
      setEngineMode(newMode);
      if (!activeDocId) return;
      setIsUploading(true);
      setErrorBanner(null);
      try {
        const updated = await reanalyzeDocumentWithEngine(activeDocId, newMode);
        const [docs, page, regRes, allRegs] = await Promise.all([
          fetchDocuments(minConf),
          fetchDocumentPage(activeDocId, currentPageNum, 0.2),
          searchDocumentRegions({
            docId: activeDocId,
            category: selectedCategory,
            query: searchQuery,
            minConf,
          }),
          searchDocumentRegions({
            docId: activeDocId,
            minConf,
            limit: 2000,
          }),
        ]);
        setActiveDoc(updated);
        setDocuments(docs);
        setCurrentPage(page);
        setRegions(regRes.regions);
        setDocRegions(allRegs.regions);
        setSelectedRegionId(null);
      } catch (err) {
        setErrorBanner(
          err instanceof Error ? err.message : "Failed to switch CNN model."
        );
      } finally {
        setIsUploading(false);
      }
    },
    [activeDocId, minConf, currentPageNum, selectedCategory, searchQuery]
  );

  const handleInspectCustomCnn = useCallback(async (reg: RegionItem) => {
    setCnnModalRegion(reg);
    setCnnExplanation(null);
    setCnnModalOpen(true);
    setCnnModalLoading(true);
    try {
      const exp = await inspectRegionCustomCnn(reg.doc_id, reg.id);
      setCnnExplanation(exp);
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Custom CNN inspection failed."
      );
      setCnnModalOpen(false);
    } finally {
      setCnnModalLoading(false);
    }
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (
        cnnModalOpen ||
        statsOpen ||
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
  }, [activeDoc, currentPageNum, cnnModalOpen, statsOpen]);

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-[#0E1015] text-[#F4F5F7] font-sans">
      <TopNav
        documents={documents}
        activeDoc={activeDoc}
        onSelectDoc={handleSelectDoc}
        onUploadFile={handleUploadFile}
        isUploading={isUploading}
        engineMode={engineMode}
        onChangeEngineMode={handleChangeEngineMode}
        customCnnReady={customCnnReady}
        minConf={minConf}
        onOpenStats={() => setStatsOpen(true)}
        device={device}
      />

      {errorBanner && (
        <div className="bg-[#E11D48]/15 border-b border-[#E11D48]/40 px-5 py-2 text-xs text-rose-200 flex items-center justify-between shrink-0">
          <span>{errorBanner}</span>
          <button
            type="button"
            onClick={() => setErrorBanner(null)}
            className="underline font-medium hover:text-white cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="flex-1 flex min-h-0">
        <OutlineSidebar
          doc={activeDoc}
          currentPage={currentPageNum}
          selectedRegionId={selectedRegionId}
          minConf={minConf}
          selectedCategory={selectedCategory}
          onSelectCategory={setSelectedCategory}
          engineMode={engineMode}
          categoryColors={categoryColors}
          onJumpToPage={handleJumpToPage}
        />

        <PageVisionStage
          page={currentPage}
          pageCount={activeDoc?.page_count ?? 1}
          minConf={minConf}
          onChangeMinConf={setMinConf}
          showBoxes={showBoxes}
          onToggleBoxes={() => setShowBoxes((v) => !v)}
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
          onInspectCustomCnn={handleInspectCustomCnn}
          customCnnReady={customCnnReady}
          categoryColors={categoryColors}
        />
      </div>

      <StatsModal
        doc={activeDoc}
        regions={docRegions}
        open={statsOpen}
        minConf={minConf}
        categoryColors={categoryColors}
        onClose={() => setStatsOpen(false)}
      />

      <CustomCnnModal
        open={cnnModalOpen}
        loading={cnnModalLoading}
        region={cnnModalRegion}
        explanation={cnnExplanation}
        categoryColors={categoryColors}
        onClose={() => setCnnModalOpen(false)}
      />
    </div>
  );
};

export default App;
