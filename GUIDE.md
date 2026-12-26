An agent proposes geometry and reviews the result. Python measures and checks each candidate. Commands below use paths relative to this directory. Run in the installed private Python 3.12 environment with the dependencies in requirements.txt.

    python -m unittest discover -s scripts
    python scripts/controller.py measure SOURCE PLAN.json RUN
    python scripts/controller.py release SOURCE RUN REVIEW.json
    python scripts/intake.py INPUT.zip WORK
    python scripts/package.py WORK OUTPUT.zip

For a ZIP, perform both controller commands for each WORK/jobs.json input. Set RUN to WORK/runs/<output stem>. Each directory is single use. For a PDF include page (one-based) and scale (pixels per PDF point). Coordinates use the top left of the rendered image. For individual panels supply an isolated input image and retain its original and crop offset separately.

## Plans

Example of an ordered curve plan with two noncrossing traces on numeric linear axes. Tolerance is an absolute difference in Y units. Choose it before measurement.

    {"mode":"ordered","x":[20,100,180],"labels":[0,1,2],"y":[10,60,110],"values":[10,5,0],"series":["Upper","Lower"],"tolerance":0.1}

For marks use the same axis fields, mode marks, half_width in pixels and groups. Each group specifies type point, bar or levels, RGB foreground color, optional horizontal offset and series in top-to-bottom order. Point and bar take one series each. Bars must rise from the bottom baseline. Example group

    {"type":"levels","series":["High","Center","Low"],"rgb":[10,80,150]}

For cells give numeric OCR regions in a rectangular grid. X positions are column centers and Y positions are row centers. Labels are supplied row identifiers. Use plain numeric values and check decimal signs. Example

    {"mode":"cells","x":[80,170],"y":[30,75],"labels":[1,2],"series":["A","B"],"radius":[30,15],"tolerance":0}

## Review

Provide digest (printed by measure), reviewer, axes, legend, completeness and overlay (all nonempty evidence strings), approve (boolean) and hold (optional list of [X label, series] pairs). Review notes cannot supply replacement values. A fresh execution must reproduce the measurements. Unverified or held values are blank. Missing or invalid reviews, changed files, changed overlays, mismatched hashes and fully empty results block release. The event log is local, not cryptographically signed. Anyone with write access can change it. Keep external copies for reproducibility.

## Limits

Two estimates share their input, calibration and often their segmentation. Agreement is a screening criterion, not a confidence interval. A repeated OCR error can pass. Ordered traces use local fits on two threshold masks, including interior fits near line caps. Alternative thresholds may recover pale traces. Pixel mark verification compares two masks. Simple PDF bars also check rectangle geometry. Green overlays indicate numerical agreement before semantic review. Red indicates disagreement. Missing estimates have no marker. A human or agent must inspect absences.

The planner and reviewer may be the same model. The controller checks evidence fields but cannot establish whether review occurred or whether all panels were planned. The host can ignore instructions. No unattended whole-paper extraction, semantic source classifier or automatic article CSV in this preview. Native decimal and marker helpers are diagnostic only. This generic release excludes prior layout-specific code. Do not use for unattended scientific reporting.

## Curve sampling

Use mode curves with the marks plan schema, one RGB point group per series in series order. Provide at least three calibrated coordinates per linear axis. X specifies sampling sites. Verify observed X positions independently of tick spacing. Crop out insets and legend swatches. Use marks for observed symbols. For fitted lines and arbitrary curve samples keep outputs separate from observations. Distinct saturated colors on a contrasting background are needed. The half_width field is ignored in curves mode.

The local estimator compares a distance-weighted centroid with an inner-band midpoint. Both use the same pixels. A matching monotone PDF polyline restricts sampling to unique vertices and requires raster agreement. Vertices can also come from interpolation. Occlusion, repeated colors, nearby text, strong slopes and inset axes can cause false or missing results. There is no global tracking through occlusions. PyMuPDF is required for PDF curves. Review dependency licenses before redistribution.

For curves release also requires review_type set to AI, model and sampling_evidence in the review JSON. The host agent performs this review. There is no built-in model call or authentication of the reviewer. Record the actual model and how you distinguished observations from samples, checked insets, crossings and missed series. Hold unsupported values. If the source does not establish sampling, only release explicitly requested curve samples and describe them as such.

## Observations
See example.json for one linear panel. Coordinates are pixels at the chosen render scale. Panel and exclude rectangles are left, top, right, bottom. Exclude legends and nested charts. The detector flags dark intersecting axis segments and blocks unmasked candidates. It can miss faint or borderless insets. It cannot recover covered points. Use an isolated crop if needed.

For numeric X give ticks and tick_values for calibration, step for an independently justified zero-origin grid, expected_x for known X columns. Irregular X is unsupported. For categorical X replace these with centers and categories in matching order. Use trusted labels only. Colors are RGB alternatives for one group. Specify radius in pixels. Use shape circle for round dots. Optional extent gives the visible Y boundaries beyond labeled ticks. Tolerance is absolute in Y units. For multiple markers per X give enough rank columns. Ranks order detected markers from top to bottom separately at each X. They cannot track individuals. Unsupported shapes, shared colors and occlusions require manual inspection.

Run measure and release as above. Observations require the same review fields as curves. The AI role is performed by the host. The program requires review evidence but cannot authenticate it. Numeric estimates from two masks share the same pixels.

## Local workflow

    python scripts/sources.py DOI_OR_PDF NEW_FOLDER
    python scripts/workflow.py SOURCE PLAN.json NEW_FOLDER
    python scripts/controller.py release SOURCE RUN auto

Source discovery uses a DOI or article identifier for public requests. It checks eLife v1 XML or Europe PMC JATS, downloads directly attached CSV, TSV and XLSX up to 40 MB each and lists repository links. No automatic semantic matching or universal repository search. Check article versions. Workflow can release direct matches or request review. To bypass a known irrelevant supplement use controller.py measure followed by release. Only use trusted local plans. No embedded AI API.

For bars use mode bars with a list of X pixel centers and labels in plot order. Supply baseline and limit pixels along Y and one group per series with width, optional offset, RGB or per-column palette and series as a single-element list. Use outline true for dark borders. See bars.json. Measure both flanks to avoid central whiskers. Auto is limited to complete bars or complete circular marker plans with expected_x, no marker rejects or inset flags, and sufficient pixel margin. The pixel budget is heuristic. It cannot validate a wrong legend or shared calibration. Review other cases with the evidence described above, including review_type AI and sampling_evidence for bars. A workflow without a supplied plan still requires interpretation.

## Matching
    python scripts/matching.py SOURCES PLAN.json NEW_FOLDER

Use a trusted local manifest generated by sources.py. Include the article DOI, labels or expected_x or categories, series and a table object in the plan. Example table object
    {"figure":2,"panel":"A","x_header":"Time","units":["ms"],"headers":{"Group A":"A"}}

Direct export requires a unique matching panel and wide table with matching headings, unit tokens nearby and unique numeric rows for the supplied X labels. Input limited to 5000 rows and 200 XLSX columns per sheet. This is a heuristic, not semantic verification. Inspect provenance before reuse. No automatic averaging, conversions, or individual matching. Panel indicates a section only. Review indicates ambiguity. For unknown units omit the units field. With workflow.py a direct match returns CSV, a panel match pauses for aggregation review and an unresolved match falls back to measurement.
## Calculations

    python scripts/aggregate.py SOURCES PLAN.json NEW_FOLDER

Supply a verified DOI, labels, series and calculation, for example

    {"doi":"10.0000/example","labels":[1,2],"series":["Response"],"calculation":{"evidence":"Methods section 2, participant means at each visit","subject":"participant","x":"visit","value":"score","within":"mean","stat":"mean","where":{"arm":"control"}}}

The host interprets methods. Python applies the design, not a statistical model inferred from the plotted answers. For a wide table replace x and value with columns mapping each label string to its source header. Use file and sheet for explicit source selection, series_field and groups for grouping, levels to map display X to source X, missing for additional missing tokens and scale for final linear conversion. CSV, TSV and XLSX only. Supported stat and within values are mean, median, sd (sample), sem and proportion (binary). Specify subject to weight individuals equally. Without it rows are the analysis units. Repeated rows within participant need an explicit within rule. No automatic trial exclusion, model fitting, imputation or quantile binning. Read aggregation.json for counts, errors, digest and design. Validate other possible sources before use. Only trusted plan labels and headers should be exported. Missing values are omitted per cell. Do not use on unaudited untrusted workbooks.

Extra markers can block a whole panel. This release is experimental.
