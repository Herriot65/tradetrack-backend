# Chart design guidelines

Use the supplied reference for **equity rendering only**, preserving Nexora's identity and existing page arrangement. Do not add the reference product's monthly bar chart or other neighboring components. Dashboard equity keeps Trade status beside it; individual Analytics keeps Win/loss and Profit/loss beside equity/drawdown. Global performance keeps its existing full-width chart and detail tables. Existing monthly tables and the multi-year heatmap remain unchanged.

## Current equity treatment — supplied component

Use the user's midpoint cubic construction `C(midX,y0,midX,y1,x1,y1)`: horizontal tangents at each observation, exact endpoint positions, monotone movement within each segment and no overshoot/new extrema. At up to 60 finite plotted observations, individual SVG uses the shared geometry helper and Recharts uses its equivalent built-in `bumpX` connector. Above 60 observations use linear segments in both renderers; preserve every endpoint. The existing individual pre-trade zero baseline counts toward this threshold. Missing observations split paths; real zero is preserved. Do not drop observations or derive financial statistics from interpolation. This adaptive density rule supersedes earlier always-rounded guidance; drawdown stays linear.

Use `gradientUnits="userSpaceOnUse"`, anchored to the plot frame rather than the path bounding box. Dark mode adopts the supplied `#2d6a45` → `#121d17` opaque color gradient; light mode uses `#91b89d` → `#f5faf6`. The reference starts at y=139 in a 57..389 plot; preserve that relative placement on responsive charts. Negative regions use theme-aware loss colors and the fill closes at zero, not the minimum y-axis value. Add a visible 1.5 CSS pixel outline above the area. Small markers appear only during inspection, except that a lone global observation needs one marker rather than a fabricated second point. Keep the clear zero baseline and muted labels, without dotted equity interior grids.

Keep Nexora's existing title, unit formatting, responsive dimensions and auto-scaling rather than copying the sample's fixed 980×420 frame or default max=40. All observed trade/bucket values and positions remain intact; only the connector between them changes. Individual equity retains existing 4% presentation padding. Tooltips report recorded values, not interpolated values.

Use the subtitle for total R and maximum drawdown in R. Global values must come from exact backend trade-level scalars, never a drawdown reconstructed from bucketed cumulative data. Individual subtitles reuse the existing R reducer independently of money/percentage chart display. Missing values remain unavailable. Select unique date ticks from actual observation indices and place them at the exact observation x coordinates; keep observation-index spacing and label the existing zero baseline Start. Verify empty, negative, zero and single-observation cases.

## Preserved chart system

Recharts and existing SVG components remain. Shared constants, signed gradients, tooltip surfaces, date/value formatters and existing card/empty/loading/unavailable components are reused. Drawdown remains 1.1px with its prior 6.5%-to-transparent fill, 40px narrow / 48px wide plotting height and aligned dates. Existing trade/distribution bars, asset/setup comparisons, outcome rings, heatmaps and KPI indicators remain as delivered before the unsolicited monthly feature.

No new monthly-performance bar component or API adapter is part of this checkpoint. The mistakenly added component and its wiring were removed following the user's clarification. Monthly data still exists in the existing API tables/heatmap; that is not authorization to add another visualization.

## Financial integrity

`GLOBAL_API.md` remains authoritative. Missing values are not zero. Currencies remain separate; global percentages remain unavailable. Global cumulative R is normalized performance, not financial account equity. Exact global maximum drawdown remains a trade-level scalar, not a curve reconstructed from bucketed data. Keep truncation labels, scope/type/date/sample filters, journal configuration and individual financial semantics unchanged.

## Responsive review and acceptance

Inspect actual rendered equity in light/dark at 320, 390, 768 and 1440px. Preserve touch/keyboard inspection, readable labels and no page overflow. Explicitly verify absence of the added monthly chart and restoration of the original neighboring panels. Compare KPI/status/table values against the previous delivery with identical source trades and filters; run real Django/PostgreSQL integration in addition to visual fixtures.

Technical tests do not constitute product visual approval. Current evidence: [equity-only correction](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_ROUNDED_EQUITY.md). Earlier monthly-bar revision screenshots are historical and superseded. Visual acceptance remains open.
