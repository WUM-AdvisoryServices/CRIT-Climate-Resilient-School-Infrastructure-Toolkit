# Project visuals

The README can show two Shields.io badges and an SVG with the planned target groups. The badges read public JSON from this repository. The chart and its text table are generated from the same project configuration.

## 🌍 Climate-Resilient School Infrastructure Toolkit (CRIT)

The chart uses the [toolkit overview](README.md). The displayed roles and settings describe the proposed pilot. Counts are planning figures. Confirm calendar dates, priority months and demographic shares with the delivery partner before adding them.

## Planning relevancy score

The calculation uses the current date in the configured IANA timezone. With both dates supplied, the score is the sum of two components.

| Component | Points | Field |
| --- | ---: | --- |
| Today falls inside the implementation window, including both endpoints | 60 | `relevancy.start`, `relevancy.end` |
| The current month is a documented local priority month | 40 | `relevancy.priority_months` |

The four possible scores are **High (100)**, **Moderate (60)** and **Low (40 or 0)**. A priority month outside the implementation window scores 40. Use `null` for both dates to display **Dates pending** and withhold the numerical score. Enter dates as `YYYY-MM-DD` and months as integers from 1 to 12. If year-round priority is documented, list all months. An empty list gives zero seasonal points.

Record the basis for the chosen months in `relevancy.basis`, such as the local school calendar or a documented seasonal pattern. The score measures timing against the plan. An alert or regional need index would require its own data source, observation date and stale-data rule. The SDG badge shows stated alignment and contributes zero points. Use an empty `sdg` list to show **Pending**.

The badge links to the dated assessment and point breakdown. Run a fixed-date preview without replacing production files:

```bash
python3 scripts/update_visuals.py --as-of 2027-01-12 --output /tmp/wum-visual-preview
```

## Target groups and sources

Update `project` and `audience` with the toolkit name, target group and region. Use one entry in `demographics.dimensions` per breakdown, such as age band, grade, gender, region, or household type. For a quantitative breakdown, supply whole percentages totaling 100 across mutually exclusive categories that share a denominator. Each dimension is a separate breakdown. When the plan names groups but gives no shares, use `null` for every percentage in that dimension. The chart and table then list the groups with shares unspecified.

Use `demographics.source` to identify the plan or evidence behind the values, including the date or version and whether they are planning assumptions pending field validation. For example, use “Pilot plan v1.2, February 2027 · planned shares pending field validation.” Publish aggregate planning inputs and a source note suitable for the public repository.

Set the chart’s bar color with `demographics.accent`. Set badge labels and status colors with `relevancy.label` and `relevancy.colors`. Colors use six-digit hex codes such as `#087f72`. The SDG badge label and color are in the script’s `sdg.json` output entry.

## How refresh and publishing work

The workflow runs Mondays at 04:23 UTC (09:23 Pakistan time), after relevant files change on the default branch, or on demand. It reads the committed project JSON, generates the SVG, text table, assessment and two badge payloads, then stages only `visuals/generated/`. A new assessment date changes the assessment file even when the score is stable. Identical reruns exit without a commit. A concurrent branch update can reject the normal push. Rerun from Actions after that change lands.

The default workflow uses the built-in `GITHUB_TOKEN` with job-level `contents: write`. The target branch rules must permit the workflow commit. If your branch requires reviewed pull requests, check the repository’s existing rules and follow its approved publishing process. GitHub can delay scheduled runs and can disable them after 60 days of public-repository inactivity. Shields and GitHub image caches can also delay the display. The linked assessment shows the actual evaluation date.

Python 3.9+ with access to IANA timezone data renders the chart with the standard library and an SVG template. The default setup uses a standard public GitHub Actions runner and public Shields endpoints. It requires no added secret, paid API, package install, or server.

## Optional badge and card patterns

The [Shields endpoint format](https://shields.io/badges/endpoint-badge) is the default. If your team already publishes badge JSON via gists, [Schneegans/dynamic-badges-action](https://github.com/Schneegans/dynamic-badges-action) can publish the same badge fields. Create a public gist, configure the gist token as an Actions secret, and place the following steps after generation. Use the public raw gist file URL as the Shields `url` parameter. Set a distinct filename per toolkit if several toolkits share a gist.

```yaml
- name: Read relevancy badge fields
  id: relevance
  run: |
    python3 - <<'PY' >> "$GITHUB_OUTPUT"
    import json
    from pathlib import Path

    payload = json.loads(Path("visuals/generated/relevancy.json").read_text(encoding="utf-8"))
    for field in ("label", "message", "color"):
        print(f"{field}={payload[field]}")
    PY

- name: Publish optional gist badge
  uses: schneegans/dynamic-badges-action@v1.9.0
  with:
    auth: ${{ secrets.GIST_SECRET }}
    gistID: ${{ vars.VISUALS_GIST_ID }}
    filename: ${{ github.event.repository.name }}-relevancy.json
    label: ${{ steps.relevance.outputs.label }}
    message: ${{ steps.relevance.outputs.message }}
    color: ${{ steps.relevance.outputs.color }}
```

The SVG follows the same README image pattern as [RepoPulse cards](https://repopulse-one.vercel.app/docs/getting-started), [hyperweave](https://github.com/InnerAura/hyperweave) and [AwesomeTime badges](https://awesometime.vercel.app/). A portfolio dashboard could link to each toolkit’s assessment and display its existing badge and SVG assets.
