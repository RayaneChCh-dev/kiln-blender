# Changelog

## 0.21.1 (2026-12-28)

### Added

- Claude **Opus 5.6** in the model menu, now the default. A model you picked yourself is kept.

### Fixed

- MCP server: a refused request (wrong token) could show as a cut connection on Windows.

## 0.21.0 (2026-12-28)

### Added

- **Connect Claude Desktop**: a button that adds this Blender to the Claude Desktop app, on Windows,
  macOS and Linux. No Claude Code, Node.js or terminal needed.

## 0.20.1 (2026-12-28)

### Fixed

- Windows: *How to install Claude Code* copies the PowerShell command instead of the Linux one.
- Windows: no console window opens when the add-on starts Claude Code or a script.
- Windows: stopping an answer shows "Stopped." instead of "Claude Code failed".
- Windows: backslashes in the *Blender MCP command* preference are kept, and `claude.exe` is
  preferred to npm's `claude.cmd`, which cut the instructions sent to Claude.

### Changed

- The tests also run on Windows.

## 0.20.0 (2026-12-28)

### Added

- **Sketchfab** in the Assets tab (viewport bar and sidebar) and in Claude's `assets` tool: search
  downloadable community models, filter by triangle count (20k is Roblox's limit per mesh) and by
  licenses usable in a game, and import one at the 3D cursor. Searching needs no account; importing
  needs a free Sketchfab API token. The credit is kept on the objects and in `CREDITS.txt`.

### Fixed

- Meshy 7's options were cut short after *Pose Mode*, whose empty default Blender refused
  (`enum "" not found in ('a-pose', 't-pose')`). They are all listed again.

### Changed

- Tested on Blender 5.3 and 5.2 LTS.

## 0.19.1 (2026-11-04)

### Fixed

- Generated files no longer overwrite each other. Two generations that finished in the
  same second with the same prompt opening got the same file name, and the second
  download replaced the first (a paid video was lost, and both tasks pointed at the
  surviving file). Names are now `YYYYMMDD-HHMMSS-mmm-<slug>-<6 hex>.<ext>`
  (milliseconds and a random suffix; date, time and slug still come first, so sorting
  by name still sorts by time), and a download never writes over an existing file: it
  takes `<name>-2`, `-3`… instead, claimed atomically.
- Task ids no longer collide. Two tasks started in the same millisecond shared an id, so
  the MCP `task_status(id)` returned both. Ids are now the millisecond clock plus a
  session counter (e.g. `1a1a3f2742f-7`).
