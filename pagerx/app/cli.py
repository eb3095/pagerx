"""PagerX command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pagerx import __app_name__, __version__
from pagerx.app.channel_store import ChannelStore
from pagerx.discover.survey import DiscoverySurvey
from pagerx.app.sniffer import PagerXSniffer
from pagerx.config import SnifferConfig
from pagerx.config_file import DEFAULT_CONFIG_PATH, ConfigStore, UserConfig
from pagerx.radio.backends import resolve_backend

BANNER = r"""
   ___                    __  __
  / _ \__ _  __ _  ___ _ _\ \/ /
 / /_)/ _` |/ _` |/ _ \ '__\  / 
/ ___/ (_| | (_| |  __/ |  /  \ 
\/    \__,_|\__, |\___|_| /_/\_\
            |___/               
                PagerX
"""


def build_parser(defaults: UserConfig) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=__app_name__.lower(),
        description=f"{__app_name__} v{__version__} — HackRF pager monitor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            f"Config file: {DEFAULT_CONFIG_PATH}\n"
            "CLI options override config values.\n"
            "Setup: brew install hackrf && make dev-install"
        ),
    )
    subparsers = parser.add_subparsers(dest="command")
    discover_parser = subparsers.add_parser(
        "discover",
        help="Survey pager bands and append discovered_channels in config",
    )
    discover_parser.add_argument(
        "--config",
        type=Path,
        help=f"Path to config JSON (default: {DEFAULT_CONFIG_PATH})",
    )
    discover_parser.add_argument(
        "--band",
        choices=("uhf", "vhf", "all"),
        default="uhf",
        help="Band plan to survey (default: uhf)",
    )
    discover_parser.add_argument(
        "--seconds",
        type=float,
        default=12.0,
        help="Dwell time per wideband pass (default: 12)",
    )
    discover_parser.add_argument(
        "--min-score-db",
        type=float,
        default=6.0,
        help="Minimum carrier score above noise floor (default: 6)",
    )
    discover_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print discovered channels without writing config",
    )

    parser.add_argument("--config", type=Path, help=f"Path to config JSON (default: {DEFAULT_CONFIG_PATH})")
    parser.add_argument(
        "--backend",
        choices=["auto", "hackrf", "rtlsdr"],
        default=defaults.backend,
        help="SDR backend preference (falls back to the other device if unavailable)",
    )
    parser.add_argument("--file", default=defaults.replay_file, help="Replay IQ file instead of live RX")
    parser.add_argument("--lna", type=int, default=defaults.lna, help="LNA gain 0-40 dB")
    parser.add_argument("--vga", type=int, default=defaults.vga, help="VGA gain 0-62 dB")
    parser.add_argument("--refresh", type=float, default=defaults.refresh_hz, help="Dashboard refresh rate in Hz")
    parser.add_argument("--banner", dest="show_banner", action="store_true", help="Show ASCII banner")
    parser.add_argument("--no-banner", dest="show_banner", action="store_false", help="Skip ASCII banner")
    parser.set_defaults(show_banner=defaults.show_banner)
    return parser


def resolve_config(args: argparse.Namespace, user: UserConfig) -> SnifferConfig:
    user.lna = args.lna
    user.vga = args.vga
    user.refresh_hz = args.refresh
    user.backend = args.backend
    return user.to_sniffer_config()


def main(argv: list[str] | None = None) -> None:
    pre_parser = argparse.ArgumentParser(add_help=False)
    pre_parser.add_argument("--config", type=Path, default=None)
    pre_args, remaining = pre_parser.parse_known_args(argv)
    store = ConfigStore(pre_args.config)
    defaults = store.ensure()

    parser = build_parser(defaults)
    args = parser.parse_args(remaining)
    if args.config is not None:
        store = ConfigStore(args.config)

    if args.command == "discover":
        discover_store = ConfigStore(args.config or store.path)
        user = discover_store.ensure()
        survey = DiscoverySurvey(
            user.to_sniffer_config().radio,
            min_score_db=args.min_score_db,
            progress=lambda msg: print(msg, file=sys.stderr),
        )
        found = survey.run(band=args.band, dwell_seconds=args.seconds)
        if args.dry_run:
            import json

            print(json.dumps(found, indent=2))
            raise SystemExit(0)
        channel_store = ChannelStore(discover_store)
        added = channel_store.merge_discovery_results(found)
        print(
            f"Discovered {len(found)} candidate(s); added {added} new channel(s).",
            file=sys.stderr,
        )
        if found:
            import json

            print(json.dumps(found, indent=2))
        raise SystemExit(0)

    if args.show_banner:
        print(BANNER)

    cfg = resolve_config(args, store.load())
    sniffer = PagerXSniffer(cfg, config_store=store)
    replay = args.file or defaults.replay_file
    if replay:
        sniffer.run_file(replay)
    else:
        sniffer.run_live()


if __name__ == "__main__":
    main(sys.argv[1:])
