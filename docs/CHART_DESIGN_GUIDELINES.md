# Chart design guidelines

Use the supplied reference for **equity rendering only**, preserving Nexora's identity and existing page arrangement. Do not add the reference product's monthly bar chart or other neighboring components. Dashboard equity keeps Trade status beside it; individual Analytics keeps Win/loss and Profit/loss beside equity/drawdown. Global performance keeps its existing full-width chart and detail tables. Existing monthly tables and the multi-year heatmap remain unchanged.

## Current equity treatment

The reference reads as a shaded performance area with a subdued boundary, rather than a bright mint line over a faint tint. Equity uses dedicated semantic tokens in frontend `components/charts/charts.css`: dark emerald `#159868`, muted loss `#bd5264`; light-mode variants `#14845f` and `#bf4058`. Other profit/loss indicators retain Nexora's existing palette.

The boundary is 1 CSS pixel at 40% opacity. Individual gradients use three stops: 70% / 34% / 3.5% in dark mode, 28% / 14% / 3.5% in light mode. Global normalized R uses the same signed colors with its existing zero split. Inspection markers remain small and appear only during interaction. No bright outline, glow or permanent point markers. Equity keeps the zero baseline and muted axis labels; dotted interior grids are removed. Drawdown retains its separate diagnostic grid and prior compact styling.

All trade/bucket coordinates remain linear and unchanged. Do not trace the reference's numerical trajectory, smooth away real outcomes, invent points or introduce artificial extrema. Individual equity keeps 4% presentation padding around actual extents, including negative observations. Styling must not change financial calculations.

## Preserved chart system

Recharts and existing SVG components remain. Shared constants, signed gradients, tooltip surfaces, date/value formatters and existing card/empty/loading/unavailable components are reused. Drawdown remains 1.1px with its prior 6.5%-to-transparent fill, 40px narrow / 48px wide plotting height and aligned dates. Existing trade/distribution bars, asset/setup comparisons, outcome rings, heatmaps and KPI indicators remain as delivered before the unsolicited monthly feature.

No new monthly-performance bar component or API adapter is part of this checkpoint. The mistakenly added component and its wiring were removed following the user's clarification. Monthly data still exists in the existing API tables/heatmap; that is not authorization to add another visualization.

## Financial integrity

`GLOBAL_API.md` remains authoritative. Missing values are not zero. Currencies remain separate; global percentages remain unavailable. Global cumulative R is normalized performance, not financial account equity. Exact global maximum drawdown remains a trade-level scalar, not a curve reconstructed from bucketed data. Keep truncation labels, scope/type/date/sample filters, journal configuration and individual financial semantics unchanged.

## Responsive review and acceptance

Inspect actual rendered equity in light/dark at 320, 390, 768 and 1440px. Preserve touch/keyboard inspection, readable labels and no page overflow. Explicitly verify absence of the added monthly chart and restoration of the original neighboring panels. Compare KPI/status/table values against the previous delivery with identical source trades and filters; run real Django/PostgreSQL integration in addition to visual fixtures.

Technical tests do not constitute product visual approval. Current evidence: [equity-only correction](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_EQUITY_CORRECTION.md). Earlier monthly-bar revision screenshots are historical and superseded. Visual acceptance remains open.
