# Autonomous Crawler Publication Implementation Plan

Superseded: organization signup is deferred by the user. See `2026-12-01-v1-engineering.md` for personal-account publication and simulation work.

> **For agentic workers:** Use the executing-plans skill to implement this plan task by task. The user has requested implementation and publication in this session; execute inline.

**Goal:** Publish the planning repository and Pages website in a new `autonomous-crawler` GitHub organization owned by `pwdel`, with a simple logo and polished presentation.

**Architecture:** A standalone static HTML/CSS homepage links to the repository's existing Markdown engineering documents. Publish from the `main` branch using GitHub Pages, with `.nojekyll` and no runtime dependencies. Keep source provenance and verification status explicit.

**Tech stack:** HTML, CSS, Markdown, PNG assets, Git, GitHub CLI, GitHub Pages.

## Global constraints

- Organization slug: `autonomous-crawler`; display name: `Autonomous Crawler`.
- Repository name: `autonomous-crawler.github.io`.
- Preserve the imported research and label technical estimates as unverified.
- Keep generated assets inside the repository.
- Use an isolated repository in the existing `autonomous-crawler` folder.
- User authentication and any required GitHub legal acceptance must be completed through the browser when necessary.

## Task 1: Brand and repository presentation

**Files:** `assets/logo.png`, `assets/brand.md`, `README.md`, `CONTRIBUTING.md`, `.gitignore`, `.github/ISSUE_TEMPLATE/engineering-question.md`.

- [x] Copy the generated image from its returned path into `assets/logo.png`; resize to a web-friendly 512px PNG and make 32px/180px favicon variants.
- [x] Record the generation method and prompt in `assets/brand.md`.
- [x] Replace the draft README with the logo, project overview, website link, documentation map, and a proposed experiment roadmap.
- [x] Add contribution guidance and an engineering-question issue template requiring sources, assumptions, and a proposed experiment.
- [x] Update stale organization-name statements in the existing handoff and requirements.

## Task 2: Static Pages site

**Files:** `index.html`, `assets/site.css`, `.nojekyll`, `404.html`.

- [x] Build a responsive planning homepage with a project brief, research tracks, proposed field experiments, and documentation links.
- [x] Use the generated logo, forest-green brand color, restrained lime accent, system sans typography, and visible keyboard focus.
- [x] Add title, description, canonical URL, social preview metadata, favicon, and a useful 404 page.
- [x] Verify local asset links, section anchors, HTML structure, and Markdown links.
- [x] Preview the homepage at desktop and mobile widths; resolve observed layout problems.

## Task 3: GitHub setup and publication

**Interfaces:** Existing GitHub authentication is `pwdel`; public site is `https://autonomous-crawler.github.io/`.

- [ ] Complete free organization setup with the authenticated user as owner; request manual browser control only for required account steps.
- [ ] Set organization display name, description, website, and logo.
- [ ] Create the public `autonomous-crawler.github.io` repository with a concise description and relevant topics.
- [ ] Initialize and commit the isolated local repository, push `main`, and configure Pages from the root of `main`.
- [ ] Confirm owner membership, repository metadata, completed Pages build, and a successful response from the live site and logo.
- [ ] Return the organization, repository, and live website URLs, with any remaining limitation stated accurately.

## Execution record

- Local website returned HTTP 200 and its PNG assets loaded.
- Desktop appearance reviewed in Chrome; 390px mobile layout has no horizontal overflow.
- Notebook navigation reaches the target section; local asset and Markdown links resolve.
- Browser viewport override reset after mobile QA.
- The GitHub API authenticated as `pwdel`; `autonomous-crawler` returned HTTP 404 during the name check.
- Organization setup is waiting for browser sign-in. No organization or remote repository has been created yet.
