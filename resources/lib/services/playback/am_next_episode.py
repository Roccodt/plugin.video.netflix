# -*- coding: utf-8 -*-
"""
    Copyright (C) 2026 Roccodt (plugin.video.netflix community fork)
    Built-in "Next episode" button shown when the end credits start

    SPDX-License-Identifier: MIT
    See LICENSES/MIT.md for more information.
"""
import xbmc

import resources.lib.common as common
import resources.lib.kodi.ui as ui
from resources.lib.common.exceptions import DBRecordNotExistError
from resources.lib.globals import G
from resources.lib.utils.logging import LOG
from .action_manager import ActionManager
from .am_upnext_notifier import get_next_episode_videoid, get_play_url

DIALOG_TAG = 'next_episode'
LABEL_NEXT_EPISODE = 30761


class AMNextEpisode(ActionManager):
    """
    Show a "Next episode" button from the moment the end credits start
    (the 'creditsOffset' Netflix sends for every episode) until the end of the video.
    Pressing it plays the next episode; optionally it plays automatically after a delay.
    Not used when the Up Next add-on integration is active (Up Next shows its own popup).
    """

    SETTING_ID = 'next_episode_button'

    def __init__(self):
        super().__init__()
        self.credits_start = None
        self.play_url = None
        self.autoplay_delay = 0
        self.dismissed = False
        self.started = False
        self.shown_at = 0

    def __str__(self):
        return (f'enabled={self.enabled}, credits_start={self.credits_start}, '
                f'autoplay_delay={self.autoplay_delay}, next={self.play_url}')

    def initialize(self, data):
        if (G.ADDON.getSettingBool('UpNextNotifier_enabled')
                and xbmc.getCondVisibility('System.AddonIsEnabled(service.upnext)')):
            LOG.debug('Next episode button not used, Up Next add-on integration is enabled')
            self.enabled = False
            return
        credits_start = data['metadata'][0].get('creditsOffset')
        videoid_next_ep = get_next_episode_videoid(data['videoid'], data['metadata'])
        if not credits_start or not videoid_next_ep:
            self.enabled = False
            return
        try:
            self.play_url = get_play_url(videoid_next_ep, data['is_played_from_strm'])
        except DBRecordNotExistError:
            LOG.warn('Next episode button skipped, the STRM of the next episode is not exported')
            self.enabled = False
            return
        self.credits_start = int(credits_start)
        self.autoplay_delay = G.ADDON.getSettingInt('next_episode_autoplay')

    def on_tick(self, player_state):
        if player_state['nf_is_ads_stream']:
            self._close()
            return
        elapsed = player_state['current_pts']
        if elapsed < self.credits_start:
            # Not yet in the credits, or the user seeked back: allow the button again
            self._close()
            self.dismissed = False
            return
        is_open = ui.is_skip_dialog_open(DIALOG_TAG)
        if self.started and not is_open and elapsed - self.shown_at >= 2:
            # The user closed the button (Back): respect it until the credits are re-entered
            self.started = False
            self.dismissed = True
        if self.dismissed:
            return
        label = common.get_local_string(LABEL_NEXT_EPISODE)
        if self.autoplay_delay > 0:
            remaining = self.credits_start + self.autoplay_delay - elapsed
            if remaining <= 0:
                LOG.info('Auto-playing the next episode')
                self._close()
                self.dismissed = True
                self._play_next()
                return
            label = f'{label} ({remaining})'
        if not self.started:
            self.started = True
            self.shown_at = elapsed
            ui.show_skip_dialog(label, on_click=self._play_next, tag=DIALOG_TAG)
        else:
            ui.set_skip_dialog_label(DIALOG_TAG, label)

    def _close(self):
        if self.started:
            self.started = False
            ui.close_skip_dialog(DIALOG_TAG)

    def _play_next(self):
        LOG.info('Playing the next episode: {}', self.play_url)
        xbmc.executebuiltin(f'PlayMedia({self.play_url})')

    def on_playback_stopped(self, player_state):
        self.started = False
        ui.close_skip_dialog(DIALOG_TAG)
