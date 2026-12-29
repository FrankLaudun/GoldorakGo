from mpf.core.custom_code import CustomCode
from mpf.platforms.smart_virtual import (
    AddBallToTargetAction,
    SmartVirtualHardwarePlatform,
)


class GoldorakVirtualTroughAction(AddBallToTargetAction):

    def _perform_action(self):
        if self.machine.is_shutting_down:
            self.log.debug("Not doing anything during shutdown")
            return

        if not self.device.balls:
            return

        trough_switch = self.machine.switches["s_trough4"]
        if self.machine.switch_controller.is_active(trough_switch):
            self.machine.switch_controller.process_switch_obj(
                trough_switch, 0, logical=True)
            self.log.debug("Deactivating s_trough4")

        original_ball_switches = self.ball_switches
        self.ball_switches = []
        try:
            super()._perform_action()
        finally:
            self.ball_switches = original_ball_switches


class GoldorakVirtualTrough(CustomCode):

    def on_load(self):
        self._trough = None
        self._platform = None
        self._old_action = None
        self._custom_action = None
        self._latest_ball_count = None
        self._normalizing = False
        self._normalization_pending = False

        self.machine.events.add_handler("init_done", self._install)
        self.machine.events.add_handler(
            "balldevice_bd_trough_ball_count_changed",
            self._ball_count_changed)
        self.machine.events.add_handler(
            "balldevice_bd_trough_ball_eject_failed",
            self._eject_failed)

        for event in (
                "init_done",
                "machine_reset_phase_1",
                "machine_reset_phase_3",
                "reset_complete"):
            self.machine.events.add_handler(
                event, self._reset_trough_switches)

    def _install(self, **kwargs):
        del kwargs
        platform = self.machine.default_platform
        if not isinstance(platform, SmartVirtualHardwarePlatform):
            return

        trough = self.machine.ball_devices.get("bd_trough")
        if not trough:
            return

        old_action = platform.actions.get(trough)
        if not isinstance(old_action, AddBallToTargetAction):
            return

        custom_action = GoldorakVirtualTroughAction(
            old_action.actions,
            self.machine,
            platform,
            trough)

        eject_event = "balldevice_bd_trough_ejecting_ball"
        self.machine.events.remove_handler_by_event(
            eject_event, old_action.set_target)
        self.machine.events.add_handler(
            eject_event, custom_action.set_target)

        eject_coil = trough.ejector.config.get("eject_coil") if trough.ejector else None
        if eject_coil and getattr(eject_coil, "hw_driver", None):
            eject_coil.hw_driver.action = custom_action

        platform.actions[trough] = custom_action
        self._trough = trough
        self._platform = platform
        self._old_action = old_action
        self._custom_action = custom_action
        self._latest_ball_count = self._get_reliable_count()

        self._reset_trough_switches()

    def _get_reliable_count(self):
        if not self._trough:
            return 0

        count = getattr(self._trough, "counted_balls", None)
        if count is None:
            count = getattr(
                self._trough.ball_count_handler,
                "_ball_count",
                0)
        return max(0, min(4, int(count)))

    def _ball_count_changed(self, balls=None, **kwargs):
        del kwargs
        if balls is None:
            balls = self._get_reliable_count()
        self._latest_ball_count = max(0, min(4, int(balls)))
        self._normalization_pending = True
        self.delay.add(
            ms=550,
            callback=self._normalize_switches,
            name="goldorak_trough_normalize")

    def _normalize_switches(self, **kwargs):
        del kwargs
        if self._normalizing:
            self._normalization_pending = True
            return

        if not self._trough:
            return

        count = self._latest_ball_count
        if count is None:
            count = self._get_reliable_count()

        desired = (
            count >= 4,
            count >= 3,
            count >= 2,
            count >= 1,
        )
        switches = (
            self.machine.switches["s_trough1"],
            self.machine.switches["s_trough2"],
            self.machine.switches["s_trough3"],
            self.machine.switches["s_trough4"],
        )

        self._normalizing = True
        try:
            for switch, active in zip(switches, desired):
                if self.machine.switch_controller.is_state(switch, active):
                    continue
                self.machine.switch_controller.process_switch_obj(
                    switch, 1 if active else 0, logical=True)
        finally:
            self._normalizing = False

        if self._normalization_pending:
            self._normalization_pending = False
            self.delay.add(
                ms=550,
                callback=self._normalize_switches,
                name="goldorak_trough_normalize")

    def _eject_failed(self, **kwargs):
        del kwargs
        if not self._trough:
            return

        self._latest_ball_count = self._get_reliable_count()
        self._normalization_pending = True
        self.delay.add(
            ms=550,
            callback=self._normalize_switches,
            name="goldorak_trough_normalize")

    def _reset_trough_switches(self, **kwargs):
        del kwargs
        switches = (
            self.machine.switches["s_trough1"],
            self.machine.switches["s_trough2"],
            self.machine.switches["s_trough3"],
            self.machine.switches["s_trough4"],
        )
        for switch in switches:
            if self.machine.switch_controller.is_state(switch, True):
                continue
            self.machine.switch_controller.process_switch_obj(
                switch, 1, logical=True)
