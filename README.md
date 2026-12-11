# geany

A code editor that lives in your browser tab and writes to your real disk. One Python file, no dependencies, no daemon left running.

`geany` is a single-file local editor: a `ThreadingHTTPServer` serves a hand-written UI and a tiny JSON API that reads and writes files inside one root directory. There is no install step, no npm, no build, no config directory. Start it, edit, close the tab — it exits by itself after it has been idle.

```
./geany                  # root = current directory, random free port
./geany ~/code           # root = a folder
./geany ~/code/main.py   # root = the file's folder, file opened
```

## How it works

```
geany (bash launcher) → geany.py --root DIR --port 0 --idle 600
                          │
                          ├── GET  /            single-page UI (inlined CSS/JS)
                          ├── GET  /api/list    directory listing (files + dirs)
                          ├── GET  /api/read    file contents (8 MB cap)
                          ├── POST /api/write   write file, creating parents
                          └── GET  /api/ping    heartbeat; idle watchdog kills the process
```

Every path is resolved through the root and rejected if it escapes it, so the editor cannot be talked into touching `/etc/shadow`. The server binds `127.0.0.1` by default and only accepts JSON bodies it can parse.

## Features

- Multi-tab editing with dirty indicators and `Ctrl+W` to close.
- Syntax highlighting written by hand for Python, JS/TS, HTML, CSS, JSON, Markdown, C/C++, Java, shell, XML, YAML, diff and Makefile.
- Line-number gutter, cursor position, language and file-size readout.
- File browser with breadcrumbs, size column and type filtering.
- New file, open, save, save-as, unsaved-change guards.
- 8 MB per-file ceiling, UTF-8 in and out, `mkdir -p` on write.
- Idle shutdown: the page pings every 10 s, and the process exits when the pings stop.
- Zero dependencies — Python 3.8+ standard library only.

## Run

```bash
chmod +x geany geany.py
./geany
```

Environment overrides: `GEANY_ROOT`, `GEANY_PORT`, `GEANY_IDLE` (seconds), `GEANY_NOOPEN=1` to skip launching a browser.

### Install as a desktop app

`geany.desktop` registers it in your application menu. Edit the `Exec=` line to point at wherever you cloned this repo, then:

```bash
cp geany.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications 2>/dev/null || true
```

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `--root` | cwd | Directory that may be edited |
| `--host` | `127.0.0.1` | Bind address |
| `--port` | `8765` | `0` picks a free port (the launcher does this) |
| `--idle` | `600` | Seconds without a ping before exit |
| `--open-file` | – | File to open on launch |
| `--no-open` | off | Don't launch a browser |

## Keyboard

| Key | Action |
| --- | --- |
| `Ctrl+N` | New file |
| `Ctrl+O` | Open file |
| `Ctrl+S` | Save |
| `Ctrl+Shift+S` | Save as |
| `Ctrl+W` | Close tab |

## Limits

It is a text editor, not an IDE. No LSP, no autocomplete, no git UI, no search across files, no terminal. Plain text and UTF-8 only — it will happily open a binary as mojibake. That is the trade for "start it in 200 ms and never think about it".

## License

MIT.
