import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const mockDocs = [
  {
    id: "sample-01",
    filename: "DocLayNet_Benchmark_Overview.pdf",
    title: "Multi-Scale Convolutional Layout Analysis on DocLayNet",
    page_count: 2,
    processing_ms: 44.8,
    ms_per_page: 22.4,
    device: "cuda",
    created_at: "2026-12-01T00:00:00Z",
    region_count: 4,
    category_counts: { Title: 1, Paragraph: 1, Table: 1, Figure: 1 },
    thumbnail_url: "/static/pages/sample-01/page_1.png",
  },
];

const mockDocDetail = {
  ...mockDocs[0],
  pages: [
    {
      page_number: 1,
      width: 1240,
      height: 1754,
      image_url: "/static/pages/sample-01/page_1.png",
      region_count: 2,
    },
    {
      page_number: 2,
      width: 1240,
      height: 1754,
      image_url: "/static/pages/sample-01/page_2.png",
      region_count: 2,
    },
  ],
  outline: [
    {
      region_id: "sample-01-p1-r0",
      page_number: 1,
      label_raw: "Title",
      confidence: 0.96,
      text: "Multi-Scale Convolutional Layout Analysis on DocLayNet",
      bbox_norm: [0.08, 0.05, 0.92, 0.12],
    },
    {
      region_id: "sample-01-p1-r1",
      page_number: 1,
      label_raw: "Section-header",
      confidence: 0.91,
      text: "1. Introduction",
      bbox_norm: [0.08, 0.22, 0.45, 0.25],
    },
  ],
  raw_label_counts: { Title: 1, Text: 1, Table: 1, Picture: 1 },
};

const mockPage1 = {
  doc_id: "sample-01",
  page_number: 1,
  width: 1240,
  height: 1754,
  image_url: "/static/pages/sample-01/page_1.png",
  regions: [
    {
      id: "sample-01-p1-r0",
      doc_id: "sample-01",
      page_number: 1,
      reading_order: 0,
      label_raw: "Title",
      category: "Title",
      confidence: 0.96,
      bbox_px: [100, 80, 1140, 190],
      bbox_norm: [0.08, 0.05, 0.92, 0.12],
      text_content: "Multi-Scale Convolutional Layout Analysis on DocLayNet",
      crop_url: "/static/crops/sample-01/p1_r0.png",
      ocr_used: false,
    },
  ],
};

const mockPage2 = {
  doc_id: "sample-01",
  page_number: 2,
  width: 1240,
  height: 1754,
  image_url: "/static/pages/sample-01/page_2.png",
  regions: [
    {
      id: "sample-01-p2-r0",
      doc_id: "sample-01",
      page_number: 2,
      reading_order: 0,
      label_raw: "Table",
      category: "Table",
      confidence: 0.93,
      bbox_px: [100, 180, 1140, 520],
      bbox_norm: [0.08, 0.1, 0.92, 0.3],
      text_content: "YOLOv8m-DocLayNet 85.4% mAP@50 22.4 ms",
      crop_url: "/static/crops/sample-01/p2_r0.png",
      ocr_used: true,
    },
  ],
};

const mockAllRegions = {
  total: 2,
  regions: [mockPage1.regions[0], mockPage2.regions[0]],
};

describe("StudyLens Vision Explorer App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(globalThis, "fetch").mockImplementation(
      async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : input.toString();
        if (url.includes("/api/health")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              device: "cuda",
              model: "yolov8m-doclaynet.pt",
              custom_cnn_ready: true,
              engines: ["yolov8m", "custom_cnn", "hybrid"],
              categories: [
                "Title",
                "Paragraph",
                "Table",
                "Figure",
                "List",
                "Formula",
                "Caption",
              ],
              category_colors: {
                Title: "#4F46E5",
                Paragraph: "#2563EB",
                Table: "#059669",
                Figure: "#D97706",
                List: "#7C3AED",
                Formula: "#E11D48",
                Caption: "#0891B2",
              },
            })
          );
        }
        if (url.match(/\/api\/documents(\?.*)?$/)) {
          return new Response(JSON.stringify(mockDocs));
        }
        if (url.includes("/pages/1")) {
          return new Response(JSON.stringify(mockPage1));
        }
        if (url.includes("/pages/2")) {
          return new Response(JSON.stringify(mockPage2));
        }
        if (url.includes("/reanalyze")) {
          const nextEngine = url.includes("engine=custom_cnn")
            ? "custom_cnn"
            : "yolov8m";
          return new Response(
            JSON.stringify({
              ...mockDocDetail,
              engine_used: nextEngine,
            })
          );
        }
        if (url.includes("/custom-cnn")) {
          return new Response(
            JSON.stringify({
              region_id: "sample-01-p2-r0",
              doc_id: "sample-01",
              page_number: 2,
              stored_engine: "custom_cnn",
              stored_category: "Table",
              stored_confidence: 0.93,
              yolo_category: "Table",
              yolo_confidence: 0.93,
              model: "StudyLensRegionCNN (4-Block Custom ConvNet)",
              predicted_category: "Table",
              confidence: 0.87,
              probabilities: {
                Title: 0.02,
                Paragraph: 0.04,
                Table: 0.87,
                Figure: 0.03,
                List: 0.01,
                Formula: 0.01,
                Caption: 0.02,
              },
              gradcam_data_url:
                "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
            })
          );
        }
        if (url.includes("/regions")) {
          if (url.includes("category=Table")) {
            return new Response(
              JSON.stringify({ total: 1, regions: [mockPage2.regions[0]] })
            );
          }
          return new Response(JSON.stringify(mockAllRegions));
        }
        if (url.includes("/api/documents/sample-01")) {
          return new Response(JSON.stringify(mockDocDetail));
        }
        return new Response(JSON.stringify({}));
      }
    );
  });

  it("loads indexed document, filters by Table content type, jumps to Page 2, and opens Grad-CAM & Analytics modals", async () => {
    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(
        screen.getAllByText(/Multi-Scale Convolutional Layout Analysis/i).length
      ).toBeGreaterThan(0);
      expect(screen.getByText(/2 pages · 4 regions/i)).toBeInTheDocument();
    });

    // Click the Table category filter chip
    const tableFilterBtn = screen.getByRole("button", { name: /Filter Table/i });
    await user.click(tableFilterBtn);

    await waitFor(() => {
      expect(screen.getByText(/YOLOv8m-DocLayNet 85.4%/i)).toBeInTheDocument();
    });

    // Click Jump to Page 2 on the Table visual card
    const jumpBtn = screen.getByRole("button", { name: /Jump to Page 2/i });
    await user.click(jumpBtn);

    await waitFor(() => {
      expect(screen.getByText(/Page 2 \/ 2/i)).toBeInTheDocument();
    });

    // Click Custom CNN Grad-CAM inspection button on the Table card
    const cnnBtn = screen.getByRole("button", {
      name: /Inspect sample-01-p2-r0 with Custom CNN/i,
    });
    await user.click(cnnBtn);

    await waitFor(() => {
      expect(
        screen.getByText(/Visual Attention Inspector \(Grad-CAM\)/i)
      ).toBeInTheDocument();
      expect(screen.getByText(/Agreement \(Δ6\.0%\)/i)).toBeInTheDocument();
      expect(
        screen.getByAltText(/Custom CNN Grad-CAM heatmap/i)
      ).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: /Download Heatmap \(PNG\)/i })
      ).toBeEnabled();
    });

    // Close Grad-CAM modal, open Analytics modal and verify real KPIs & export links
    await user.click(
      screen.getByRole("button", { name: /Close Custom CNN Inspector/i })
    );
    await user.click(screen.getByRole("button", { name: /Analytics/i }));

    expect(
      screen.getByText(
        /Document Layout Analytics — DocLayNet_Benchmark_Overview\.pdf/i
      )
    ).toBeInTheDocument();
    expect(screen.getByText("94.5%")).toBeInTheDocument();
    expect(screen.getByText(/50\.0% fallback/i)).toBeInTheDocument();

    const mdLink = screen.getByRole("link", {
      name: /Export Markdown \(\.md\)/i,
    });
    expect(mdLink).toHaveAttribute(
      "href",
      expect.stringContaining("format=markdown&min_conf=0.35")
    );
    const jsonLink = screen.getByRole("link", { name: /^Export JSON$/i });
    expect(jsonLink).toHaveAttribute(
      "href",
      expect.stringContaining("format=json&min_conf=0.35")
    );

    await user.click(screen.getByRole("button", { name: /Close analytics/i }));

    // Switch active CNN model from YOLOv8m to Custom CNN and back
    const engineSelect = screen.getByRole("combobox", {
      name: /Select CNN Vision Engine/i,
    });
    await user.selectOptions(engineSelect, "custom_cnn");
    expect((engineSelect as HTMLSelectElement).value).toBe("custom_cnn");
    await user.selectOptions(engineSelect, "yolov8m");
    expect((engineSelect as HTMLSelectElement).value).toBe("yolov8m");
  });

  it("supports floating toolbar Boxes switch, Pages tab strip, FTS5 search clear, and Escape modal close", async () => {
    const user = userEvent.setup();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId("cnn-svg-overlay")).toBeInTheDocument();
    });

    // Toggle SVG bounding boxes off and back on via floating pill switch
    const boxesSwitch = screen.getByRole("switch", { name: /^Boxes$/i });
    expect(boxesSwitch).toHaveAttribute("aria-checked", "true");
    await user.click(boxesSwitch);
    expect(screen.queryByTestId("cnn-svg-overlay")).not.toBeInTheDocument();
    await user.click(boxesSwitch);
    expect(screen.getByTestId("cnn-svg-overlay")).toBeInTheDocument();

    // Switch OutlineSidebar from Outline to Pages tab and back
    expect(screen.getByText(/Document Outline/i)).toBeInTheDocument();
    expect(screen.getAllByText("p.1").length).toBe(2);

    // Click second outline item on Page 1 and verify single active highlight
    const introBtn = screen.getByRole("button", { name: /1\. Introduction/i });
    await user.click(introBtn);
    expect(introBtn.className).toContain("bg-[#4F46E5]/12");

    // Click Table in the docked Composition micro-legend to filter right panel
    const compTableBtn = screen.getByRole("button", {
      name: /Toggle Table composition filter/i,
    });
    expect(compTableBtn).toHaveAttribute("aria-pressed", "false");
    await user.click(compTableBtn);
    expect(compTableBtn).toHaveAttribute("aria-pressed", "true");
    await user.click(compTableBtn);
    expect(compTableBtn).toHaveAttribute("aria-pressed", "false");

    await user.click(screen.getByRole("button", { name: /^Pages$/i }));
    expect(screen.getAllByText(/2 regions/i).length).toBeGreaterThan(0);

    // Search input and clear button
    const searchInput = screen.getByRole("textbox", {
      name: /Search indexed document regions/i,
    });
    await user.type(searchInput, "YOLOv8m");
    expect(searchInput).toHaveValue("YOLOv8m");
    await user.click(screen.getByRole("button", { name: /Clear search/i }));
    expect(searchInput).toHaveValue("");

    // Open Analytics modal and dismiss via Escape key
    await user.click(screen.getByRole("button", { name: /Analytics/i }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
