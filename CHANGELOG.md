# Changelog

All notable changes to On the Fly are listed here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow [Semantic Versioning](https://semver.org/).

Pull requests add a file in `changelog.d/` (see its README) instead of editing this one. The `release-manager` skill moves those lines here when a version is released.

## [Unreleased]

## [0.1.0] - 2026-12-27

The first numbered version: everything built so far.

### Added
- A detective chase game in the browser: question witnesses, choose where to go next, and name one of five suspects before time runs out
- Cases written by nod, n8n's open source agent, on a Fly Sprite (#1)
- A story page where players choose the place and what the clues are about, and a Python server that needs no packages (#2, #3)
- A new home page, and cases only their player can see (#4)
- An optional background score that changes with the chase (#6), made warmer and less repetitive (#10, #11)
- A live view of what nod is doing and thinking while it writes (#7)
- A message when nod is out of credit, with a finished case to play instead (#16)
- Three cases written at a time, and up to ten more in a queue (#26)
- Four new cases, with present-day Mumbai first on the home page (#30)
- One command to take a case off the site or bring it back (#36, #38)
- An architecture document with diagrams (#35)

### Changed
- An unfair case now gets two repairs instead of one, and small format slips are fixed in code (#28)
- The queue survives a restart, so a deploy never waits for stories or cuts one off (#29)
- The home page loads 596 KB instead of 1.6 MB (#37)
- The cost check shows the OpenRouter credit that is left (#25)

### Fixed
- Deploys try the new version first, check the public site, and go back if it fails (#14)

### Internal
- Every pull request is tested and played in Chromium and WebKit, and the live site is checked once a day (#3, #23)
- Checks for types, page errors, workflow security and leaked keys (#31)

[Unreleased]: https://github.com/darth-dodo/on-the-fly/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/darth-dodo/on-the-fly/releases/tag/v0.1.0
