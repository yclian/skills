---
name: rex-extras
description: Operational knowledge agents don't natively have about Superlogical's Rex terminal multiplexer - installing and upgrading clients and servers (Windows GUI client, WinGet server MSI, Linux systemd socket), init.lua and Lua API gotchas, Windows terminal pitfalls (Redirection Guard under sshd, UTF-8 BOM, zero-fork OSC 7), rendering Markdown and Mermaid inside Rex panes (glowm, merman-cli), and exact per-pane auto-resume for Antigravity CLI (agy) via OSC 7577. Use when installing, upgrading, configuring or troubleshooting Rex, editing init.lua, adding ssh:// hosts, previewing documents in a pane, or wiring agy resume. Not for everyday pane and window commands - use Rex's own `rex` skill (`rex skill show`).
metadata:
  version: 1.0.0
  updated: 2026-12-30
  verified_on: Rex 1.1.0-preview (Windows 11 client and server, Linux Mint server)
---

# Rex Extras

Things learned the hard way running **Rex** across Windows and Linux hosts. This complements Rex's
upstream skill (`rex skill show`, auto-installed as `rex`) and never repeats it: read that one for
sessions, panes, `rex split`, `rex capture` and the rest.

| Need | Go to |
|---|---|
| Install or upgrade a client or server | [§1](#1-installing-and-upgrading) |
| Edit `init.lua` / `config.ini` | [§2](#2-lua-api-and-config-gotchas) |
| Something odd on Windows | [§3](#3-windows-terminal-pitfalls) |
| Render Markdown or Mermaid in a pane | [§4](#4-rendering-documents-in-rex) |
| Auto-resume `agy` panes after a restart | [references/agy-resume.md](references/agy-resume.md) |

---

## 1. Installing and upgrading

### Install shapes

| Host kind | Package | Autostart |
|---|---|---|
| Windows workstation (GUI) | **Rex for Windows** GUI client (`%LocalAppData%\Superlogical\Rex\rexapp.exe`, bundles `bin\rex.exe`) | `rex server install --user` (an `HKCU\...\Run\Rex Server` entry), or none if it only connects out to other servers |
| Windows 24/7 server | WinGet MSI **`Superlogical.RexServer.Preview`** (`--source rex --installer-type msi`, installs `C:\Program Files\Rex Server\rex.exe`) | Boot Windows service `RexServer-<SID>`, registered with `rex server install` from an **interactive** session (§3.1) |
| Linux 24/7 server | Remote install from a client: `rex server install --channel preview --label <name> ssh://<user>@<host>` | `systemd --user` `rex.socket` + **`loginctl enable-linger`**, or it stops when you log out |

### Rules

1. **Never install the server MSI on a GUI workstation.** `C:\Program Files\Rex Server\rex.exe`
   sits ahead of `%LocalAppData%\Superlogical\Rex\bin\rex.exe` on `PATH`, so the CLI silently talks
   a different API revision from the client (e.g. stable `1.0.1` rev 31 shadowing preview
   `1.1.0-preview.3` rev 65). Symptom: odd `method_not_found` or schema errors. Check with
   `where rex`.
2. **The `rex` WinGet source is `--explicit`.** Always pass `--source rex` to `install`, `upgrade`,
   `search` and `uninstall`. Run `rex server stop` before upgrading the MSI, or it fails with
   `Access is denied` while `rex.exe` is running.
3. **A Rex server keeps state at rest:** about 64 MiB of scrollback plus session metadata per pane,
   on disk (`%LocalAppData%\rex`, `~/.local/share/rex`). Treat a server host as holding everything
   ever printed in its panes. If you keep work and personal data apart, keep them on different
   servers.
4. **Transport:** connect with `ssh://` (over a VPN or tailnet if you have one). **Don't** set
   `tailscale_enabled = true` (Rex's embedded `tsnet` adds a second tailnet node per host), and
   **never** set `dangerously_allow_anonymous_connections = true` (unauthenticated remote code
   execution on `:7297`).
5. Adding a host with `rex hosts add <label> ssh://<user>@<host>` makes running GUI clients attach
   live. Over SSH, Rex probes `%LocalAppData%\Superlogical\Rex\bin\rex.exe` even with Git Bash's
   minimal `PATH`.

### Health and upgrade snippets

```sh
rex config check                 # must exit 0 with zero errors
rex hosts check
rex -S <host> server status; rex -S <host> client ls

# Windows server MSI upgrade (elevated, or over ssh)
rex server stop
winget upgrade --id Superlogical.RexServer.Preview --source rex --accept-package-agreements --accept-source-agreements
# then: Start-Service RexServer-*

# Linux server upgrade, from a client
rex server install --channel preview --label <name> ssh://<user>@<host>
```

---

## 2. Lua API and config gotchas

Verified against Rex 1.1.0. Before editing `init.lua` or `%LocalAppData%\Superlogical\Rex\config.ini`:

- **`rex.action({...})` takes one table:** `{ name = "...", title = "...", run = function() ... end }`,
  not `(name, fn, opts)`.
- **No dots in custom action names.** Dotted names are reserved for clients and block creators: use
  `my_open_file`, never `my.open_file`.
- **Short method names on `block:call(...)`:** `"pwd"`, `"process"`, `"format"`, not
  `"com.superlogical.terminal.pwd"` (HTTP 404 `method_not_found`).
- **`rex.ui.pick` items** support `{ id, title, subtitle }` (and optional `detail`). `label`,
  `value` and `description` are ignored.
- **Never bind `ctrl+c` to `pane.copy`.** There's no copy-if-selected-else-SIGINT action, so you
  lose the ability to interrupt programs.
- **Validate before reload:** `REX_CONFIG=<path> rex config check` must exit `0`, then
  `rex config reload`.
- **`config.ini` worth knowing:**
  - `default_shell = powershell` (Rex picks PowerShell 7 when installed)
  - `[dev] editor_command = "<path to editor launcher>" -r -g` (what `rex open` and editor actions use)
  - `[client] remote_control = true`, required for `rex -C <client-id> do ...` automation
- **Backslashes in Lua pattern sets:** Rex's Lua 5.1 mis-parses `"\\"` inside a character class
  (`"[/\]"` never matches `\`; `"[/%\]"` raises *malformed pattern*). Build it at runtime:
  `"[/%" .. string.char(92) .. "]"`. Test snippets with `rex do <file.lua>`, which returns the
  chunk's value.
- **OSC 7 path shapes differ by emitter:** a hand-rolled prompt wrapper usually sends
  `file://HOST/C:/x/y`; oh-my-posh (`"pwd": "osc7"`) sends `file://HOST/C:\x\y`. Any `uri_to_path`
  in `init.lua` must accept both separators.
- **Never wrap oh-my-posh's `prompt` function.** The wrapper resets `$?` before oh-my-posh reads
  it, so the status segment never shows failures. Let oh-my-posh emit OSC 7 and keep your own
  emitter as a fallback only.
- **Asserting on terminal output:** `rex capture -b <block> --format vt` keeps SGR colours (check a
  prompt's status segment by its `38;2;R;G;B` / `48;2;...` codes; plain capture drops Nerd Font
  private-use glyphs). Read a pane's reported cwd with
  `rex api call com.superlogical.terminal.pwd '{"session_id":"<session:...>","block_id":"<block:...>"}'`
  (both ids required; `rex whoami --json` gives the session).

---

## 3. Windows terminal pitfalls

These bite in Rex, Windows Terminal, MSYS2/Git Bash and IDE terminals alike.

### 3.1 Redirection Guard under OpenSSH

A long-lived server started from an `sshd` session inherits Windows **Redirection Guard**, which
stops its child terminals from traversing non-admin symlinks and junctions (Scoop, WinGet links,
dotfile links): *"The path cannot be traversed because it contains an untrusted mount point."*

**Fix:** register the boot service from an **interactive TTY**, so the Windows password is typed
by a person, never piped in by an agent:

```powershell
ssh -t <host> '"/c/Program Files/Rex Server/rex.exe" server stop && "/c/Program Files/Rex Server/rex.exe" server install'
```

If sessions exist when `rex server install` runs without `stop`, the service stays `Stopped` and
takes over on the next restart.

### 3.2 UTF-8 BOM poisoning

PowerShell 5.1 `Set-Content -Encoding UTF8` writes a 3-byte BOM (`\ufeff`) that breaks Go and Rust
parsers: `rex skill setup` fails on `~/.claude/settings.json` with `invalid character '\ufeff'`.
Write config files with `[System.Text.UTF8Encoding]::new($false)`, or Python `encoding="utf-8"`.

### 3.3 Zero-fork OSC 7 from the prompt

PowerShell 5.1, `pwsh` 7 and Git Bash don't emit OSC 7 by default, so Rex doesn't know a pane's
directory: new panes and relative paths resolve against the wrong folder (e.g. the main checkout
instead of `.worktrees/<branch>`).

Emit `\e]7;file://<HOST>/<drive-forward-slash-path>\e\\` from the prompt using **in-shell string
operations only, no subprocesses** (no `hostname`, `cygpath`, `pwd -W`). On machines with endpoint
security that inspects every process start, each fork can cost hundreds of milliseconds, on every
prompt.

### 3.4 Link dotfiles one by one

Link each dotfile in `$HOME` directly to its file in your dotfiles repo. Don't link a whole folder
(`~/.dots -> repo/`) and point dotfiles through it: folder symlinks fail over SSH and under
Redirection Guard (§3.1).

### 3.5 What survives what

- Closing the GUI client or your editor kills **no** sessions; another client can attach and carry on.
- Rebooting the **server host** stops its processes. On boot, Rex restores tabs and each pane's
  working directory, and resumes programs that have resume rules: `claude` built in, `agy` with
  [references/agy-resume.md](references/agy-resume.md).

---

## 4. Rendering documents in Rex

The built-in file viewer (`com.superlogical.viewer.file`) is a raw text, hex and archive inspector.
It doesn't render Markdown or Mermaid.

| Want | Use |
|---|---|
| Formatted Markdown, Mermaid drawn as images, in a pane | **`glowm`** (a glow fork with Mermaid), presented as Ghostty (below) |
| Mermaid diagrams as plain text, any terminal | **`merman-cli render -f ascii`** |
| A full editor or IDE view of the file | **`rex open <file>`** (uses `[dev] editor_command`; streams files from remote hosts too) |

### glowm needs to think it's in Ghostty

Rex identifies itself as `TERM_PROGRAM=rex`, `TERM=xterm-256color`. glowm doesn't recognise that,
so it assumes the terminal can't draw images and skips Mermaid. Rex's terminal is Ghostty-based, so
present it as Ghostty **for glowm only**:

```sh
env TERM_PROGRAM=ghostty TERM=xterm-ghostty glowm <file.md>
```

Observed on Windows (Rex 1.1.0-preview, 2026-12): this draws the images; forcing
`GLOW_IMAGE_PROTOCOL=sixel` does not. Whether `GLOW_IMAGE_PROTOCOL=kitty` alone is enough is
unverified. A standalone Windows Terminal works without any of this (glowm recognises it and uses
sixel).

**Don't set `TERM=xterm-ghostty` globally:** Windows has no terminfo entry for it, which can upset
`less`, `vim` and ssh. Wrap glowm instead. The wrappers also pass the pane's width as `-w`, because
glowm's own default is a fixed 80 columns; an explicit `-w` wins, and piped output is left alone:

```powershell
# PowerShell profile
function glowm {
    $a = @($args)
    if (-not ($a -match '^--?w(=|$)') -and -not [Console]::IsOutputRedirected) {
        $w = 0; try { $w = $Host.UI.RawUI.WindowSize.Width } catch {}
        if ($w -gt 0) { $a = @('-w', $w) + $a }
    }
    if ($env:TERM_PROGRAM -eq 'rex') {
        $t, $p = $env:TERM, $env:TERM_PROGRAM
        $env:TERM_PROGRAM = 'ghostty'; $env:TERM = 'xterm-ghostty'
        try { glowm.exe @a } finally { $env:TERM_PROGRAM = $p; $env:TERM = $t }
    } else { glowm.exe @a }
}
```

```bash
# ~/.bashrc
glowm() {
  local a has_w= cols=
  for a in "$@"; do case $a in -w|--w|-w=*|--w=*) has_w=1 ;; esac; done
  if [ -z "$has_w" ] && [ -t 1 ]; then
    cols=$(stty size </dev/tty 2>/dev/null | cut -d' ' -f2)
    [ -n "$cols" ] && [ "$cols" -gt 0 ] 2>/dev/null && set -- -w "$cols" "$@"
  fi
  if [ "$TERM_PROGRAM" = rex ]; then TERM_PROGRAM=ghostty TERM=xterm-ghostty command glowm "$@"; else command glowm "$@"; fi
}
```

**Read the width with `stty size </dev/tty`, not `tput cols`, and before `TERM` changes:** `tput`
looks `TERM` up in terminfo, and under `TERM=xterm-ghostty` it fails with "unknown terminal",
leaving `-w ""`, which glowm rejects. `$COLUMNS` isn't reliable in a function either (unset in
non-interactive shells).

A pane opened with `rex split -- <cmd>` runs the command without your interactive profile, so
profile functions aren't there. Pass the variables yourself:

```sh
rex split -b "$REX_BLOCK" -- env TERM_PROGRAM=ghostty TERM=xterm-ghostty glowm "<absolute path>.md"
```

glowm opens in a pager: space pages down, `q` quits.

### Mermaid as text with merman-cli

`merman-cli` renders one diagram at a time, so pull the blocks out of the Markdown first:

```sh
awk '/^```mermaid/{f=1;next}/^```/{f=0}f' doc.md > diagram.mmd   # first block only if there are several
merman-cli render -f ascii diagram.mmd -o - | less -S             # -S: pan wide diagrams with arrow keys
```

Wide flowcharts come out several hundred columns wide, so use `less -S`, not wrapping.
`merman-cli batch -f svg|png doc.md -o <dir>` renders every block to image files, if you'd rather
open them elsewhere.

### Give agents absolute paths

When an agent names a file it wrote, ask for the **absolute path**. A pane's working directory is
often not the repository root (worktrees make that the norm), so relative paths fail in
`rex split -- glowm ...` and in `rex open`.
