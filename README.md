# PagerX

**PagerX** is a terminal-based pager monitor for the [HackRF One](https://greatscottgadgets.com/hackrf/one/) focused on **POCSAG** and **FLEX** traffic in the US paging bands (929–932 MHz UHF and optional VHF).

```
   ___                    __  __
  / _ \__ _  __ _  ___ _ _\ \/ /
 / /_)/ _` |/ _` |/ _ \ '__\  / 
/ ___/ (_| | (_| |  __/ |  /  \ 
\/    \__,_|\__, |\___|_| /_/\_\
            |___/               
```

## Features

- **Pager dashboard** (`P`) — decoded message table, capcode tracking, and recent feed
- **Scanner dashboard** (`S`) — channel list with preset and discovered carriers, braille waveform, squelch
- Pure-Python POCSAG decode (512/1200/2400 with BCH/parity checks) and basic FLEX parsing
- UHF spectrum discovery (`R` in scanner or `pagerx discover`) with live progress and cancel
- Preset channels in `pager_channels`; local hits saved to `discovered_channels`
- Config auto-created at `~/.config/pagerx/config.json`
- Logs at `~/.pagerx/logs/pocsag.log` and `~/.pagerx/logs/flex.log`

## Screenshots

Examples from a live HackRF session (macOS terminal, Rich UI):

### Pager dashboard

Message table with protocol, capcode, and text, plus a scrolling recent feed. Press **`P`** to return here from scanner mode.

![Pager dashboard — message table and recent feed](screenshots/pager.png)

### Scanner dashboard

Channel list with **Disc** column (preset vs discovered), braille signal scope, squelch, inline name/desc editing, and UHF discovery. Press **`S`** from pager to enter.

![Scanner dashboard — channels, waveform, and discovered carriers](screenshots/scanner.png)

## Requirements

- macOS
- Python 3.11+
- HackRF tools

```bash
brew install hackrf
```

## Quick Start

```bash
cd pagerx
make dev-install
./start.sh
```

Entry points:

- `python -m pagerx`
- `./start.sh`
- `pagerx` (after `make install` or `make dev-install`)

## Configuration

PagerX stores config in `~/.config/pagerx/config.json` and creates defaults on first run.

| Key | Type | Default | Description |
|---|---|---|---|
| `lna` | int | `24` | HackRF LNA gain |
| `vga` | int | `40` | HackRF VGA gain |
| `amp_enable` | bool | `true` | Enable HackRF RF amp |
| `sound_enabled` | bool | `true` | Play ping on first new capcode |
| `refresh_hz` | float | `2.0` | UI refresh frequency |
| `show_banner` | bool | `true` | Show startup banner |
| `replay_file` | string/null | `null` | Optional IQ replay file path |
| `pager_channels` | list | US defaults + VHF | Preset paging frequencies |
| `discovered_channels` | list | `[]` | Local carriers from survey |

Each channel entry:

```json
{
  "id": "us-929-6125",
  "name": "US Paging A",
  "freq_mhz": 929.6125,
  "description": "Common nationwide paging carrier",
  "protocols": ["POCSAG1200", "POCSAG512", "FLEX"]
}
```

Discovered entries may include `score_db` from the survey. Frequencies already in `pager_channels` are not duplicated in `discovered_channels`.

### Discovery

CLI survey (writes to `discovered_channels`):

```bash
pagerx discover --band uhf
pagerx discover --band vhf --seconds 20
pagerx discover --band all --dry-run
```

In-app: press **`R`** on the scanner dashboard. Progress bar and survey waveform update live; **`Esc`** cancels.

## Keyboard Shortcuts

Global:

- `P` — pager dashboard
- `S` — scanner dashboard
- `Ctrl+C` — quit (fast teardown; second press force-exits)

Both dashboards:

- `↑` / `↓` — channel up/down

Scanner:

- `g` / `G` — channel page up/down
- `[` / `]` — squelch tighter/looser
- `n` — edit name (discovered channels only)
- `d` — edit description (discovered channels only)
- `x` — remove entry (discovered only; presets cannot be removed)
- `R` — start UHF discovery survey
- `Esc` — cancel discovery or inline edit

Inline edit: type at the prompt, **Enter** saves, **Esc** cancels.

## Privacy + Legal

Pager traffic can include sensitive emergency, medical, or operational data. Radio monitoring and message interception laws vary by jurisdiction; operate only where lawful.

## Development

```bash
make dev-install
make format
make test
```

CI runs:

- `black --check`
- `pytest`
- Python `3.11`, `3.12`, and `3.13`
