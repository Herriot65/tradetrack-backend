# Chart design guidelines

Line first, area second. Preserve Nexora’s identity, layout, existing theme tokens and financial calculations. The ProTradingData and current Nexora screenshots supplied for Checkpoint 4 were inspected: use their contrast in visual weight as the reference, without copying the reference product’s interface. Recharts remains the chart dependency; existing individual-journal SVG components remain reusable.

## Implemented conventions

Frontend `components/charts/chartTheme.js` owns paint constants. Equity uses a 1.35 CSS pixel stroke, a more visible gradient fading from 28% opacity to 1.5% near zero, and separate positive/negative clips. Global normalized performance uses the same thin signed line with a signed fading area and no permanent markers. Both use linear geometry. Inspecting a point shows a 2.5 pixel active marker. Do not add smoothing or fabricate extrema.

Individual drawdown uses a 1.1 pixel stroke and a 6.5%-to-transparent gradient. Its plotting height is 40 pixels on narrow cards and 48 on wider cards, aligned to the equity timeline. A visible zero baseline and negative axis labels remain. The individual equity plot is 164 pixels on narrow cards, 196 in a compact desktop card and 224 in detailed desktop analysis. Global normalized plots are 180 pixels on mobile and 224 on larger screens.

SVG strokes use non-scaling stroke where needed. Thin horizontal gridlines (0.6px) and muted 10px equity axis text keep data primary. Mobile equity has four date labels; desktop has six. Avoid clutter, thick shadows, glows, neon colors and permanent point markers. Recharts tooltips share a compact theme-aware surface and existing value/date formatters; SVG readouts preserve exact formatted point values and keyboard inspection.

Trade-result/distribution columns are capped at 20 pixels and occupy half their slot, with restrained opacity and small corners. Asset comparison bars are 4 pixels high. Setup mean bars and outcome strips are slimmed. Outcome donut strokes are 6 pixels (individual) or a 7 pixel ring (global). Monthly and timing heatmaps retain their original intensity scale but use an 8–28% theme-aware tint. Empty cells stay empty/neutral; zero outcomes remain neutral. Existing calendar tints remain appropriate. KPI outcome strips use actual classified wins/losses/break-even counts; never fabricate trends.

Monthly performance now uses gradient positive/negative bars beside equity on wide screens, stacked on mobile. Bars render existing monthly aggregates directly: individual net values retain the selected unit and entry-month semantics; global R bars use closing-month aggregates. Global Dashboard can use monthly series total_r only when the monthly period is selected; it must not reconstruct months from truncated daily/yearly buckets. Missing values produce no bar, while real zero remains inspectable. Year selection handles multi-year data. Existing global tables and the individual multi-year heatmap remain accessible. No invented monthly series or financial calculations. All scope labels and truncation notices remain available.

## Financial integrity

`GLOBAL_API.md` is authoritative. Missing values are not zero. Keep currencies separate, global percentages unavailable, and global cumulative realized R labelled as normalized performance rather than account equity. Exact global trade-level maximum drawdown is a scalar; bucketed cumulative series cannot supply an exact drawdown curve. No such curve is introduced. Individual journal calculations, chronology, display-unit conversions, scope/date/type/sample filters and eligibility definitions must remain unchanged.

## Responsive and accessibility review

Cards stay compact; retain readable axes and table containment without horizontal page overflow. SVG charts support tap/drag and arrow-key inspection; global Recharts inspection must work on touch. Instructions must not require hover. Localize new static instructions in English and French. Use semantic tokens for light and dark themes, including tooltip surfaces and central donut text.

Capture before/after with identical synthetic data, filters, theme and viewport at 320, 390, 768 and 1440 pixels. Inspect the actual rendered equity/drawdown, monthly, distribution, asset, setup and timing components. Test positive, negative, mixed, empty, missing and truncated data. Passing tests alone does not verify visual quality. See [Checkpoint 4 report and published review evidence](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_REPORT.md).

## Product feedback revision

The initial technically validated delivery was visually rejected as too unlike the supplied reference. The reference-alignment revision adds clearly visible fading equity areas and actual monthly gain/loss columns, rather than treating a heatmap/table as a substitute for the reference’s bar chart. Individual equity axes fit actual extents with 4% presentation padding, retaining small negative values without a large empty negative range. The line remains 1.35px and individual drawdown remains unchanged. This revision supersedes the initial 11% area/no-global-area treatment. Product visual acceptance remains open; see [the current revision and focused screenshots](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_VISUAL_REVISION.md).
