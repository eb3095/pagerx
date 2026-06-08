from __future__ import annotations

from pagerx.app.cli import BANNER, build_parser, resolve_config
from pagerx.config_file import UserConfig


def test_banner_contains_name():
    assert "PagerX" in BANNER


def test_cli_defaults_from_user_config():
    parser = build_parser(UserConfig.defaults())
    args = parser.parse_args([])
    assert args.refresh == 2.0


def test_cli_accepts_overrides():
    parser = build_parser(UserConfig.defaults())
    args = parser.parse_args(["--lna", "32", "--vga", "50"])
    cfg = resolve_config(args, UserConfig.defaults())
    assert cfg.radio.lna_gain == 32
    assert cfg.radio.vga_gain == 50


def test_cli_banner_flag():
    parser = build_parser(UserConfig.defaults())
    args = parser.parse_args(["--no-banner"])
    assert args.show_banner is False
