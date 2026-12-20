# -*- coding: utf-8 -*-
"""
    Copyright (C) 2017 Sebastian Golasch (plugin.video.netflix)
    Copyright (C) 2018 Caphm (original implementation module)
    Skipping of video sections (recap, intro)

    SPDX-License-Identifier: MIT
    See LICENSES/MIT.md for more information.
"""
import xbmc

import resources.lib.common as common
import resources.lib.kodi.ui as ui
from resources.lib.globals import G
from resources.lib.utils.logging import LOG
from .action_manager import ActionManager
from .markers import SKIPPABLE_SECTIONS, get_timeline_markers


class AMSectionSkipper(ActionManager):
    """
    Checks if a skippable section has been reached and takes appropriate action
    """

    SETTING_ID = 'SectionSkipper_enabled'

    def __init__(self):
        super().__init__()
        self.markers = {}
        self.auto_skip = False
        self.pause_on_skip = False
        self.pts_offset = 0
        self.open_section = None  # (start, end) of the section whose skip button is shown

    def __str__(self):
        return f'enabled={self.enabled}, markers={self.markers}, auto_skip={self.auto_skip}, pause_on_skip={self.pause_on_skip}'

    def initialize(self, data):
        self.markers = get_timeline_markers(data['metadata'][0])
        self.auto_skip = G.ADDON.getSettingBool('auto_skip_credits')
        self.pause_on_skip = G.ADDON.getSettingBool('pause_on_skip')

    def on_tick(self, player_state):
        if player_state['nf_is_ads_stream']:
            self._close_skip_button()
            return
        self.pts_offset = player_state['nf_pts_offset']
        elapsed = player_state['current_pts']
        if self.open_section and not self.open_section[0] <= elapsed <= self.open_section[1]:
            # The section is over (or the user seeked out of it): remove the button
            self._close_skip_button()
        for section in SKIPPABLE_SECTIONS:
            self._check_section(section, elapsed)

    def _check_section(self, section, elapsed):
        if self.markers.get(section) and self.markers[section]['start'] <= elapsed <= self.markers[section]['end']:
            self._skip_section(section)
            del self.markers[section]

    def _skip_section(self, section):
        LOG.debug('Entered section {}', section)
        if self.auto_skip:
            self._auto_skip(section)
        else:
            self._ask_to_skip(section)

    def _auto_skip(self, section):
        LOG.info('Auto-skipping {}', section)
        player = xbmc.Player()
        ui.show_notification(
            common.get_local_string(SKIPPABLE_SECTIONS[section]))
        if self.pause_on_skip:
            player.pause()
            xbmc.sleep(1000)  # give kodi the chance to execute
            player.seekTime(self.markers[section]['end'] + self.pts_offset)
            xbmc.sleep(1000)  # give kodi the chance to execute
            player.pause()  # unpause playback at seek position
        else:
            player.seekTime(self.markers[section]['end'] + self.pts_offset)

    def _ask_to_skip(self, section):
        LOG.debug('Asking to skip {}', section)
        self.open_section = (self.markers[section]['start'], self.markers[section]['end'])
        ui.show_skip_dialog(common.get_local_string(SKIPPABLE_SECTIONS[section]),
                            seek_time=self.markers[section]['end'] + self.pts_offset,
                            tag='section')

    def _close_skip_button(self):
        if self.open_section:
            self.open_section = None
            ui.close_skip_dialog('section')

    def on_playback_stopped(self, player_state):
        self.open_section = None
        ui.close_skip_dialog('section')
        # Close any dialog remaining open
        xbmc.executebuiltin('Dialog.Close(all,true)')
