# Chart design guidelines

Line first, area second. Retain Nexora identity, existing tokens, calculations and Recharts. Centralize theme-aware semantic colors, strokes, gradients, axes, number formatting, tooltips, containers and loading/empty states by reusing existing components.

Equity: crisp 1.5–1.75px stroke (at most 2px), gradient 10–18% near line to 0–3% at baseline; no permanent markers, small active marker; linear or shape-preserving interpolation without invented extrema. Negative performance must remain visibly negative.

Drawdown: secondary footprint, 1–1.5px stroke, 5–10% fill, clear zero baseline, negative values and equity-aligned timestamps. Avoid a second oversized performance chart.

Bars: moderate widths/spacing, restrained positive/negative colors, small radii, zero baseline and minimal grid/legends. Apply across asset/setup/day/hour, distributions, heatmaps and monthly/yearly views. KPI miniatures require real relevant data and unchanged metric definitions.

No opaque blocks, heavy gradients, glows, shadows, excessive grids or neon colors. Preserve chronology, equity, drawdown, display units, date/scope filters and missing values; missing is not zero. Tooltip precision must agree with underlying data and unit.

Mobile: compact cards/height, readable unclipped axes, no horizontal page overflow, tap/drag inspection and no hover-only instructions. Validate dark/light themes at desktop, tablet and mobile sizes. Capture before/after screenshots with identical synthetic data and viewport. Passing automated checks alone does not verify chart quality.

The guide mentions reference screenshots, but none were attached to this conversation. Do not claim visual comparison against unseen references.
