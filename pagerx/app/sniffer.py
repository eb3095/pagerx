"""PagerX live capture and replay orchestrator."""

from __future__ import annotations

import time
from typing import Literal

from rich.live import Live

from pagerx.app.channel_store import ChannelStore
from pagerx.app.shutdown import ShutdownCoordinator
from pagerx.config import SnifferConfig
from pagerx.config_file import ConfigStore
from pagerx.decode.tracker import DecodeTracker
from pagerx.discover.session import DiscoverySession
from pagerx.log_writer import LogWriter
from pagerx.pager.monitor import PagerMonitor
from pagerx.radio.receiver import make_receiver
from pagerx.ui.display import PagerDisplay
from pagerx.ui.inline_editor import InlineEditor
from pagerx.ui.keyboard import drain_edit_events, drain_keys, restore_terminal, terminal_session
from pagerx.ui.scanner_display import ScannerDisplay

DashboardMode = Literal["pager", "scanner"]


class PagerXSniffer:
    def __init__(
        self,
        config: SnifferConfig,
        *,
        config_store: ConfigStore | None = None,
    ) -> None:
        self.config = config
        self.config_store = config_store or ConfigStore()
        self.channel_store = ChannelStore(self.config_store)
        self.monitor = PagerMonitor(
            self.channel_store.merged_channels(),
            backend=config.radio.backend,
        )
        self.display = PagerDisplay(sound_enabled=config.sound_enabled)
        self.scanner_display = ScannerDisplay(self.monitor)
        self.editor = InlineEditor()
        self.log_writer = LogWriter()
        self.tracker = DecodeTracker()
        self.dashboard: DashboardMode = "pager"
        self.discovery: DiscoverySession | None = None
        self.receiver = make_receiver(
            config.radio,
            freq_hz=self.monitor.selected_channel().freq_hz,
        )

    def set_dashboard(self, mode: DashboardMode) -> None:
        self.dashboard = mode
        if mode == "scanner":
            self.scanner_display.ensure_page_for_selection()

    def _sync_scanner_state(self) -> None:
        self.scanner_display.discovery = self.discovery.ui if self.discovery else None
        self.scanner_display.editor = self.editor if self.editor.active else None

    def _render(self):
        self._sync_scanner_state()
        if self.dashboard == "scanner":
            return self.scanner_display.render()
        channel = self.monitor.selected_channel()
        return self.display.render(
            channel,
            channel_index=self.monitor.selected_index,
            channel_count=len(self.monitor.channels),
        )

    def _reload_channels(self) -> None:
        self.channel_store.reload()
        self.monitor.set_channels(self.channel_store.merged_channels())
        self._retune_selected_channel()
        self.scanner_display.ensure_page_for_selection()

    def _retune_selected_channel(self) -> None:
        if not self.monitor.channels:
            return
        self.receiver.set_frequency(self.monitor.selected_channel().freq_hz)
        self.scanner_display.ensure_page_for_selection()

    def _start_discovery(self) -> None:
        if self.discovery is not None:
            return
        self.editor.clear()
        self.receiver.stop()
        self.monitor.waveform.clear()
        self.discovery = DiscoverySession(
            self.config.radio,
            dwell_seconds=12.0,
            waveform=self.monitor.waveform,
        )
        self.discovery.start()
        self.scanner_display.set_status("")

    def _finish_discovery(self, *, cancelled: bool = False, error: str | None = None) -> None:
        session = self.discovery
        self.discovery = None
        self._sync_scanner_state()
        if session is None:
            return
        if cancelled:
            self.scanner_display.set_status("Discovery cancelled")
        elif error:
            self.scanner_display.set_status(error)
        else:
            added = self.channel_store.merge_discovery_results(session.results())
            if added:
                self._reload_channels()
                self.scanner_display.set_status(f"Added {added} discovered channel(s)")
            else:
                self.scanner_display.set_status("No new discovered channels")
        self.receiver.start()
        self._retune_selected_channel()

    def _tick_discovery(self) -> None:
        if self.discovery is None:
            return
        status = self.discovery.tick()
        if status == "running":
            return
        if status == "cancelled":
            self._finish_discovery(cancelled=True)
        elif status == "error":
            message = self.discovery.error_message()
            self._finish_discovery(error=f"Discovery failed: {message}")
        else:
            self._finish_discovery()

    def _begin_edit(self, field: Literal["name", "description"]) -> None:
        channel = self.monitor.selected_channel()
        if not self.editor.start(field, channel):
            self.scanner_display.set_status("Only discovered channels can be edited")

    def _channel_by_id(self, channel_id: str):
        for channel in self.monitor.channels:
            if channel.channel_id == channel_id:
                return channel
        return None

    def _handle_keys(self) -> bool:
        if self.discovery is not None:
            for key in drain_keys():
                if key in ("quit", "cancel"):
                    self.discovery.cancel()
            return True

        if self.editor.active:
            for event in drain_edit_events():
                if event == "quit":
                    self.editor.clear()
                    return False
                action, value, field, channel_id = self.editor.handle(event)
                if action == "cancel":
                    self.scanner_display.set_status("Edit cancelled")
                elif action == "save" and field and channel_id:
                    channel = self._channel_by_id(channel_id)
                    if channel is None:
                        self.scanner_display.set_status("Could not save")
                        continue
                    kwargs = (
                        {"name": value}
                        if field == "name"
                        else {"description": value}
                    )
                    if self.channel_store.update_selected(channel, **kwargs):
                        self._reload_channels()
                        self.scanner_display.set_status("Saved")
                    else:
                        self.scanner_display.set_status("Could not save")
            return True

        for key in drain_keys():
            if key == "quit":
                return False
            if key == "dashboard_pager":
                self.set_dashboard("pager")
            elif key == "dashboard_scanner":
                self.set_dashboard("scanner")
            elif key == "channel_up":
                self.monitor.channel_up()
                self._retune_selected_channel()
            elif key == "channel_down":
                self.monitor.channel_down()
                self._retune_selected_channel()
            elif key == "first" and self.dashboard == "scanner":
                self.scanner_display.page_up()
            elif key == "last" and self.dashboard == "scanner":
                self.scanner_display.page_down()
            elif key == "squelch_up":
                self.monitor.squelch.down()
            elif key == "squelch_down":
                self.monitor.squelch.up()
            elif key == "edit_name" and self.dashboard == "scanner":
                self._begin_edit("name")
            elif key == "edit_description" and self.dashboard == "scanner":
                self._begin_edit("description")
            elif key == "channel_remove" and self.dashboard == "scanner":
                channel = self.monitor.selected_channel()
                if not channel.discovered:
                    self.scanner_display.set_status("Preset channels cannot be removed")
                elif self.channel_store.remove_selected(channel):
                    self._reload_channels()
                    self.scanner_display.set_status("Removed discovered channel")
                else:
                    self.scanner_display.set_status("Could not remove channel")
            elif key == "run_discovery" and self.dashboard == "scanner":
                self._start_discovery()
        return True

    def _ingest_messages(self, now: float, chunk: bytes) -> None:
        for msg in self.monitor.process_iq(chunk, now):
            if self.tracker.ingest(msg):
                self.display.push(msg)
                self.log_writer.log_message(msg)

    def _teardown_live(self) -> None:
        if self.discovery is not None:
            self.discovery.cancel()
            self.discovery.stop()
            self.discovery = None
        self.receiver.stop(fast=True)
        self.log_writer.close()

    def run_live(self) -> None:
        self.receiver.start()
        shutdown = ShutdownCoordinator()
        shutdown.on_exit(self._teardown_live)
        shutdown.install()
        try:
            with terminal_session():
                with Live(
                    self._render(),
                    console=self.display.console,
                    refresh_per_second=self.config.refresh_hz,
                    screen=True,
                    transient=False,
                ) as live:
                    last_render = 0.0
                    while shutdown.running:
                        now = time.time()
                        if not self._handle_keys():
                            shutdown.running = False
                            break
                        if self.discovery is not None:
                            self._tick_discovery()
                        else:
                            chunk = self.receiver.read_chunk(
                                timeout=0.0 if not shutdown.running else 0.05
                            )
                            if chunk:
                                self._ingest_messages(now, chunk)
                            elif self.receiver.exited:
                                raise RuntimeError(self.receiver.exit_message())
                        if now - last_render >= 1.0 / self.config.refresh_hz:
                            live.update(self._render())
                            last_render = now
        finally:
            shutdown.cleanup()
            restore_terminal()

    def run_file(self, path: str) -> None:
        try:
            with open(path, "rb") as fh:
                self._ingest_messages(time.time(), fh.read())
            self.display.console.print(self._render())
        finally:
            self.log_writer.close()
