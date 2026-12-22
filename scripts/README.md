# Cobalt profile

The checked-in SVGs work immediately. The profile highlights the public contribution calendar, one language breakdown and three selected projects. [Full stats](../STATS.md) contains the additional charts. Light and dark variants follow the browser colour preference. Viewports under 768 pixels use the stacked layout.

The [workflow](https://github.com/EthanShenx/EthanShenx/actions/workflows/dashboard.yml) runs at 05:27 UTC daily and can also be started manually. It retries failed refreshes twice. It needs permission to push changed SVGs to the default branch. For a local refresh, run `python3 scripts/dashboard.py` with Python 3.10 or later. No personal token or pip packages are needed. The history renderer runs separately with the built-in GitHub Actions token.

## Profile summary

Each tile in the 3D chart represents one day of the public GitHub contribution calendar. Earlier weeks are on the left. Height increases with the number of contributions, and yellow marks the busiest day or days. The count, active days and longest streak refer to the same period.

The bar shows each language’s share of estimated bytes of source code added across all available public, non-fork history. The count includes languages grouped into Other. Select a project to visit its repository.

## How to read the detailed figures

- [GitHub Profile Summary Cards](https://github.com/vn7n24fzkq/github-profile-summary-cards) supplies the original GitHub icons, rounded total, public repository count, account age, affiliation, contribution curve, languages, GitHub stats and hourly chart. The repository count excludes forks. The two donut charts show percentages among the five languages displayed on each card, rounded independently. Commits by hour uses the original fixed UTC+1 time zone.
- The [public calendar](https://github.com/users/EthanShenx/contributions) supplies the year total and the activity strip. Each bar is one calendar day, oldest to newest. Yellow indicates the highest daily contribution count in those 30 days. The percentage compares their sum with the previous 30 days and includes the current, potentially incomplete day. The percentage is omitted when the earlier period had zero contributions. An active day has at least one contribution. The longest streak counts consecutive active days inside the displayed year. The peak is the largest single-day contribution count.
- The [public repositories API](https://api.github.com/users/EthanShenx/repos) supplies last-push dates in UTC. The featured repositories are manually selected. The miniature illustrations represent each project's subject and do not show experimental data.
- Sources cache independently, so the latest points can update at different times. The script validates the calendar total and renders every variant before saving. If a feed changes format, a failed workflow leaves the previous committed versions in place.

## Commit activity and language estimates

- The isometric chart covers the last 182 UTC days. Each tile is one day. Taller tiles represent more commits and yellow highlights the peak. The streaks, total, peak and daily average cover 365 UTC days through the latest refresh, including today. The current streak ends today. Days with no commits count towards the average.
- These are public non-merge commits GitHub attributes to EthanShenx on the default branches of owned, non-fork repositories. The upper contribution chart includes other types of activity and has a different scope.
- The language tables compare available history with the latest 30 UTC days. They measure estimated bytes of nonblank added source lines, grouped by file extension. They do not measure time spent coding. File edits count file versions with additions. Reformatting, renamed files and repeated changes can contribute more than once.
- The renderer compares line counts in successive versions of a file. Notebook analysis covers code cells only. Unrecognised formats, binary files, files over 4 MB, lines of 4,000 bytes or more, minified scripts and common dependency and build directories are skipped. Each table groups the smaller languages under Other when more than six qualify.
- Run `python3 scripts/insights.py` to generate these panels. The script reads the public GitHub API and uses Git to inspect temporary, filtered bare clones. It caches daily aggregates for unchanged repositories. No source files are retained in the cache. If history analysis fails, the previous charts remain visible, other panels can still update and the workflow reports the failure.

## Customisation

The colours live in scripts/palettes.py. Edit the project descriptions in scripts/projects.py and the profile layout in scripts/summary.py. All graphics use the same type scale from scripts/typography.py. The SVGs use Helvetica Neue where available and fall back to Arial, Liberation Sans or the system sans serif. Each heading and label is editable text in its renderer. The refresh requires no local font files.
