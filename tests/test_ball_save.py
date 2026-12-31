import os

from mpf.tests.MpfBcpTestCase import MpfBcpTestCase
from mpf.tests.MpfTestCase import MpfTestCase


class TestGoldorakBallSave(MpfTestCase):

    def get_machine_path(self):
        return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    def get_config_file(self):
        return "config.yaml"

    def get_platform(self):
        return "smart_virtual"

    def prepare_ball_save(self):
        trough = self.machine.ball_devices["bd_trough"]
        plunger = self.machine.ball_devices["bd_plunger"]

        self.assertEqual(4, trough.balls)
        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)
        self.assertIsNotNone(self.machine.game)

        self.hit_and_release_switch("s_fire_button")
        self.advance_time_and_run(1)

        self.assertEqual(1, plunger.balls)
        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        self.release_switch_and_run("s_plunger_lane", 0.1)
        self.advance_time_and_run(3.1)

        self.assertModeRunning("ball_save")
        self.assertTrue(self.machine.ball_saves["ball_save"].enabled)
        self.assertTrue(self.machine.ball_saves["ball_save"].timer_started)

    def drain_playfield_ball(self):
        trough = self.machine.ball_devices["bd_trough"]
        playfield = self.machine.playfields["playfield"]

        def isolate_trough_return(balls, **kwargs):
            del kwargs
            if balls:
                return {"balls": 0}
            return {"balls": balls}

        self.machine.events.add_handler(
            "ball_drain",
            isolate_trough_return,
            priority=1001)

        self.machine.default_platform.add_ball_to_device(trough)
        self.advance_time_and_run(1)
        self.advance_time_and_run(0.6)

        return playfield.balls

    def test_loss_within_15_seconds_grants_free_ball(self):
        self.prepare_ball_save()
        self.mock_event("ball_save_ball_save_saving_ball")

        self.assertModeRunning("skill_shot")
        trough = self.machine.ball_devices["bd_trough"]
        trough_balls_before = trough.balls
        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(1)

        ball_save = self.machine.ball_saves["ball_save"]
        self.assertFalse(ball_save.enabled)
        self.assertFalse(ball_save.timer_started)
        self.assertEventCalled("ball_save_ball_save_saving_ball", times=1)
        self.assertModeNotRunning("skill_shot")
        self.assertLess(trough.balls, trough_balls_before)

    def test_free_ball_has_no_second_protection(self):
        self.prepare_ball_save()
        self.mock_event("ball_save_ball_save_saving_ball")

        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(1)
        self.assertEventCalled("ball_save_ball_save_saving_ball", times=1)

        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(1)
        self.assertEventCalled("ball_save_ball_save_saving_ball", times=1)

    def test_protection_expires_after_15_seconds(self):
        self.prepare_ball_save()
        ball_save = self.machine.ball_saves["ball_save"]

        self.advance_time_and_run(10)
        self.assertTrue(ball_save.enabled)
        self.advance_time_and_run(2)
        self.assertFalse(ball_save.enabled)

        self.mock_event("ball_save_ball_save_saving_ball")
        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(1)
        self.assertEventNotCalled("ball_save_ball_save_saving_ball")

    def test_new_ball_and_extra_ball_rearm_save(self):
        self.prepare_ball_save()
        ball_save = self.machine.ball_saves["ball_save"]

        self.stop_mode("ball_save")
        self.post_event("ball_started", is_extra_ball=False)
        self.advance_time_and_run(0.1)
        self.assertTrue(ball_save.enabled)
        self.assertFalse(ball_save.timer_started)

        self.stop_mode("ball_save")
        self.post_event("ball_started", is_extra_ball=True)
        self.advance_time_and_run(0.1)
        self.assertTrue(ball_save.enabled)
        self.assertFalse(ball_save.timer_started)


class TestGoldorakBallSaveSlide(MpfBcpTestCase):

    def get_machine_path(self):
        return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    def get_config_file(self):
        return "config.yaml"

    def get_platform(self):
        return "smart_virtual"

    def prepare_ball_save(self):
        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)
        self.assertIsNotNone(self.machine.game)

        self.hit_and_release_switch("s_fire_button")
        self.advance_time_and_run(1)
        self.assertModeRunning("ball_save")
        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        self.release_switch_and_run("s_plunger_lane", 0.1)
        self.advance_time_and_run(3.1)

    def test_ball_save_slide_displays_for_exactly_3_seconds(self):
        self.prepare_ball_save()
        self._bcp_external_client.reset_and_return_queue()

        self.post_event("ball_save_ball_save_saving_ball", balls=1, early_save=False)
        self.advance_time_and_run(0.1)

        queue = self._bcp_external_client.reset_and_return_queue()
        play_commands = [
            args
            for command, args in queue
            if command == "trigger"
            and args.get("name") == "slides_play"
        ]
        ball_save_play = [
            play for play in play_commands
            if "ball_save" in play.get("settings", {})
        ]
        self.assertEqual(1, len(ball_save_play))
        self.assertEqual(
            1500,
            ball_save_play[0]["settings"]["ball_save"].get("priority"))
        self.assertEqual(
            3.0,
            ball_save_play[0]["settings"]["ball_save"].get("expire"))

    def test_free_ball_eject_starts_during_ball_save_slide(self):
        self.prepare_ball_save()
        self._bcp_external_client.reset_and_return_queue()
        trough = self.machine.ball_devices["bd_trough"]
        trough_balls_before = trough.balls

        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(1)

        queue = self._bcp_external_client.reset_and_return_queue()
        ball_save_play = [
            args for command, args in queue
            if command == "trigger"
            and args.get("name") == "slides_play"
            and "ball_save" in args.get("settings", {})
        ]
        self.assertEqual(1, len(ball_save_play))
        self.assertLess(trough.balls, trough_balls_before)

    def test_expired_save_shows_no_ball_save_slide(self):
        self.prepare_ball_save()
        self.advance_time_and_run(16)
        self._bcp_external_client.reset_and_return_queue()

        self.post_event("ball_drain", balls=1)
        self.advance_time_and_run(0.1)

        queue = self._bcp_external_client.reset_and_return_queue()
        ball_save_play = [
            args for command, args in queue
            if command == "trigger"
            and args.get("name") == "slides_play"
            and "ball_save" in args.get("settings", {})
        ]
        self.assertEqual(0, len(ball_save_play))
