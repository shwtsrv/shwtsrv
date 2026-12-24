<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img src="assets/header-light.svg" alt="Shashwat Srivastava" width="100%">
</picture>

<p align="center">
  <b>Hi, I'm Shashwat.</b><br>
  Every picture on this page is made of contribution squares.<br>
  The ones below redraw themselves from my GitHub activity every few hours.
</p>

<!--
  ABOUT YOU: edit these lines, then delete this line and the closing arrow below to show them.

- Working on: your current project
- Learning: something new
- Find me: [LinkedIn](https://www.linkedin.com/in/your-name) or [email](mailto:you@example.com)

-->

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/title-stats-dark.svg">
  <img src="assets/title-stats-light.svg" alt="Stats" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/shwtsrv/shwtsrv/output/stats-dark.svg">
  <img src="https://raw.githubusercontent.com/shwtsrv/shwtsrv/output/stats-light.svg" alt="My GitHub stats: contributions, streaks, commits, pull requests, stars, followers and languages" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/title-snake-dark.svg">
  <img src="assets/title-snake-light.svg" alt="Snake" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/shwtsrv/shwtsrv/output/snake-dark.svg">
  <img src="https://raw.githubusercontent.com/shwtsrv/shwtsrv/output/snake-light.svg" alt="A snake eating the squares of my contribution graph" width="100%">
</picture>

<details>
<summary>How this page works</summary>
<br>

- [`graphics.py`](scripts/graphics.py) draws the header, titles and stats as animated SVGs, using plain Python and no packages.
- [`update.yml`](.github/workflows/update.yml) runs on GitHub Actions every 6 hours, asks GitHub for my latest activity and redraws the stats.
- The snake comes from [Platane/snk](https://github.com/Platane/snk), recoloured to match.

</details>
