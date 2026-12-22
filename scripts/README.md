# Cobalt profile

The checked-in SVGs work immediately. The README uses one responsive picture for the dashboard and a separate link for each project. Light and dark variants follow the browser colour preference. Viewports under 768 pixels use the stacked layout.

The [workflow](https://github.com/EthanShenx/EthanShenx/actions/workflows/dashboard.yml) runs at 05:27 UTC daily and can also be started manually. It retries failed refreshes twice. It needs permission to push changed SVGs to the default branch. For a local refresh, run `python3 scripts/dashboard.py` with Python 3.10 or later. No personal token or pip packages are needed.

## How to read the figures

- [GitHub Profile Summary Cards](https://github.com/vn7n24fzkq/github-profile-summary-cards) supplies the original GitHub icons, rounded total, public repository count, account age, affiliation, contribution curve, languages, GitHub stats and hourly chart. The repository count excludes forks. The two donut charts show percentages among the five languages displayed on each card, rounded independently. Commits by hour uses the original fixed UTC+1 time zone.
- The [public calendar](https://github.com/users/EthanShenx/contributions) supplies the year total and the activity strip. Each bar is one calendar day, oldest to newest. Yellow indicates the highest daily contribution count in those 30 days. The percentage compares their sum with the previous 30 days and includes the current, potentially incomplete day. The percentage is omitted when the earlier period had zero contributions. An active day has at least one contribution. The longest streak counts consecutive active days inside the displayed year. The peak is the largest single-day contribution count.
- The [public repositories API](https://api.github.com/users/EthanShenx/repos) supplies last-push dates in UTC. The featured repositories are manually selected. The miniature illustrations represent each project's subject and do not show experimental data.
- Sources cache independently, so the latest points can update at different times. The script validates the calendar total and renders every variant before saving. If a feed changes format, a failed workflow leaves the previous committed versions in place.

## Customisation

The colours live in scripts/palettes.py. Edit the project descriptions in scripts/activity.py. If you change a fixed title, change it in both its renderer and scripts/outline_titles.py, then run `python3 scripts/outline_titles.py /path/to/Impact.ttf` with HarfBuzz's hb-view installed. Rerun the dashboard script to apply the outlines. The refresh uses pre-rendered title paths and requires no font installation.
