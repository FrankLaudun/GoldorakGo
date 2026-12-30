
import os
from unittest.mock import patch

from mpf.tests.MpfBcpTestCase import MpfBcpTestCase
from mpf.tests.MpfTestCase import MpfTestCase


class TestGoldorakStartup(MpfTestCase):

    def get_machine_path(self):
        return os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..")
        )

    def get_config_file(self):
        return "config.yaml"

    def get_platform(self):
        return "smart_virtual"

    def prepare_skill_shot_ball(self, random_choice=1):
        self.assertEqual(4, self.machine.ball_devices["bd_trough"].balls)

        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)
        self.assertIsNotNone(self.machine.game)

        with patch("random.randint", return_value=random_choice):
            self.hit_and_release_switch("s_fire_button")
            self.advance_time_and_run(1)

        self.assertModeRunning("skill_shot")
        self.advance_time_and_run(0.1)

    def test_skill_shot_random_selection_resets_all_other_shots(self):
        mapping = (
            (1, "skill_1"),
            (2, "skill_2"),
            (3, "skill_3"),
            (4, "skill_4"),
            (5, "skill_5"),
        )

        self.prepare_skill_shot_ball()

        for random_choice, selected_name in mapping:
            with self.subTest(selected=selected_name):
                with patch("random.randint", return_value=random_choice):
                    self.post_event("skill_shot_reset")
                    self.post_event("skill_shot_select_random")
                    self.advance_time_and_run(0.1)

                selected = self.machine.shots[selected_name]
                self.assertEqual("flashing", selected.state_name)

                for name, shot in self.machine.shots.items():
                    if name.startswith("skill_") and name != selected_name:
                        self.assertEqual("unlit", shot.state_name)

    def test_skill_shot_initial_success_starts_super_without_second_initial_scoring(self):
        self.prepare_skill_shot_ball(random_choice=1)

        timer = self.machine.timers["skill_shot_timeout"]
        super_timer = self.machine.timers["skill_super_shot_timeout"]
        self.assertFalse(timer.running)
        self.assertFalse(super_timer.running)

        self.mock_event("skill_initial_success")
        self.mock_event("skill_shot_clear_slides")
        self.mock_event("skill_initial_success_show")
        self.mock_event("skill_super_success")
        self.mock_event("skill_failed")
        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)

        self.assertTrue(timer.running)

        with patch("random.randint", return_value=1):
            self.hit_and_release_switch("s_right_ramp1")
            self.advance_time_and_run(0.1)

        self.assertModeRunning("skill_shot")
        self.assertFalse(timer.running)
        self.assertEventCalled("skill_initial_success", times=1)
        self.assertEventCalled("skill_shot_clear_slides", times=1)
        self.assertEventCalled("skill_initial_success_show", times=1)
        self.assertEventNotCalled("skill_super_success")
        self.assertEventNotCalled("skill_failed")
        self.assertEqual(15000, self.machine.game.player.score)

        self.assertTrue(super_timer.running)
        self.assertEqual("flashing", self.machine.shots["skill_2"].state_name)
        for name in ("skill_1", "skill_3", "skill_4", "skill_5"):
            self.assertIn(self.machine.shots[name].state_name, (None, "None", "unlit"))

        self.hit_and_release_switch("s_right_ramp1")
        self.advance_time_and_run(0.1)
        self.assertModeNotRunning("skill_shot")
        self.assertEqual(15000, self.machine.game.player.score)

    def test_super_skill_shot_success_scores_30000_and_stops_once(self):
        self.prepare_skill_shot_ball(random_choice=1)

        timer = self.machine.timers["skill_shot_timeout"]
        super_timer = self.machine.timers["skill_super_shot_timeout"]

        self.mock_event("skill_initial_success")
        self.mock_event("skill_shot_clear_slides")
        self.mock_event("skill_super_success_show")
        self.mock_event("skill_super_success")
        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        with patch("random.randint", return_value=1):
            self.hit_and_release_switch("s_right_ramp1")
            self.advance_time_and_run(0.1)

        self.assertFalse(timer.running)
        self.assertTrue(super_timer.running)
        self.hit_and_release_switch("s_right_ramp2")
        self.advance_time_and_run(0.1)

        self.assertModeNotRunning("skill_shot")
        self.assertFalse(super_timer.running)
        self.assertEventCalled("skill_initial_success", times=1)
        self.assertEventCalled("skill_shot_clear_slides", times=2)
        self.assertEventCalled("skill_super_success_show", times=1)
        self.assertEventCalled("skill_super_success", times=1)
        self.assertEqual(45000, self.machine.game.player.score)

        self.hit_and_release_switch("s_right_ramp2")
        self.advance_time_and_run(0.1)
        self.assertEqual(45000, self.machine.game.player.score)

    def test_skill_shot_initial_wrong_ramp_fails_without_score(self):
        self.prepare_skill_shot_ball(random_choice=1)

        self.mock_event("skill_initial_failed")
        self.mock_event("skill_shot_clear_slides")
        self.mock_event("skill_initial_failed_show")
        self.mock_event("skill_failed")
        super_timer = self.machine.timers["skill_super_shot_timeout"]

        self.hit_and_release_switch("s_right_ramp2")
        self.advance_time_and_run(0.1)

        self.assertModeNotRunning("skill_shot")
        self.assertFalse(super_timer.running)
        self.assertEventCalled("skill_initial_failed", times=1)
        self.assertEventCalled("skill_shot_clear_slides", times=1)
        self.assertEventCalled("skill_initial_failed_show", times=1)
        self.assertEventCalled("skill_failed", times=1)
        self.assertEqual(0, self.machine.game.player.score)
        for name, shot in self.machine.shots.items():
            if name.startswith("skill_"):
                self.assertIn(shot.state_name, (None, "None", "unlit"))

    def test_skill_shot_timeout_fails_after_20_seconds(self):
        self.prepare_skill_shot_ball(random_choice=5)

        timer = self.machine.timers["skill_shot_timeout"]
        super_timer = self.machine.timers["skill_super_shot_timeout"]
        self.mock_event("timer_skill_shot_timeout_complete")
        self.mock_event("skill_initial_failed")
        self.mock_event("skill_shot_clear_slides")
        self.mock_event("skill_initial_failed_show")
        self.mock_event("skill_failed")

        self.assertFalse(timer.running)
        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        self.assertTrue(timer.running)

        self.advance_time_and_run(19)
        self.assertModeRunning("skill_shot")
        self.assertFalse(self.machine.switches["s_central_ramp_target"].state)

        self.advance_time_and_run(2)

        self.assertModeNotRunning("skill_shot")
        self.assertFalse(timer.running)
        self.assertFalse(super_timer.running)
        self.assertEventCalled("timer_skill_shot_timeout_complete", times=1)
        self.assertEventCalled("skill_initial_failed", times=1)
        self.assertEventCalled("skill_shot_clear_slides", times=1)
        self.assertEventCalled("skill_initial_failed_show", times=1)
        self.assertEventCalled("skill_failed", times=1)
        self.assertEqual(0, self.machine.game.player.score)
        for name, shot in self.machine.shots.items():
            if name.startswith("skill_"):
                self.assertIn(shot.state_name, (None, "None", "unlit"))

    def test_super_skill_shot_timeout_fails_after_15_seconds(self):
        self.prepare_skill_shot_ball(random_choice=1)

        initial_timer = self.machine.timers["skill_shot_timeout"]
        super_timer = self.machine.timers["skill_super_shot_timeout"]
        self.mock_event("skill_initial_success")
        self.mock_event("skill_super_failed")
        self.mock_event("skill_shot_clear_slides")
        self.mock_event("skill_super_failed_show")
        self.mock_event("timer_skill_super_shot_timeout_complete")
        self.mock_event("skill_failed")

        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        with patch("random.randint", return_value=1):
            self.hit_and_release_switch("s_right_ramp1")
            self.advance_time_and_run(0.1)

        self.assertModeRunning("skill_shot")
        self.assertFalse(initial_timer.running)
        self.assertTrue(super_timer.running)
        self.advance_time_and_run(14)
        self.assertModeRunning("skill_shot")
        self.advance_time_and_run(2)

        self.assertModeNotRunning("skill_shot")
        self.assertFalse(super_timer.running)
        self.assertEventCalled("timer_skill_super_shot_timeout_complete", times=1)
        self.assertEventCalled("skill_super_failed", times=1)
        self.assertEventCalled("skill_shot_clear_slides", times=2)
        self.assertEventCalled("skill_super_failed_show", times=1)
        self.assertEventCalled("skill_failed", times=1)
        self.assertEqual(15000, self.machine.game.player.score)
        for name, shot in self.machine.shots.items():
            if name.startswith("skill_"):
                self.assertIn(shot.state_name, (None, "None", "unlit"))

    def test_skill_shot_selection_restarts_for_extra_ball(self):
        self.prepare_skill_shot_ball(random_choice=1)
        self.assertEqual("flashing", self.machine.shots["skill_1"].state_name)

        self.stop_mode("skill_shot")

        with patch("random.randint", return_value=4):
            self.post_event("ball_started", is_extra_ball=True)
            self.advance_time_and_run(0.1)

        self.assertModeRunning("skill_shot")
        self.assertEqual("flashing", self.machine.shots["skill_4"].state_name)
        for name in ("skill_1", "skill_2", "skill_3", "skill_5"):
            self.assertEqual("unlit", self.machine.shots[name].state_name)

    def test_trough_starts_with_four_balls(self):
        trough = self.machine.ball_devices["bd_trough"]

        self.assertEqual(4, trough.balls)

        for name in (
            "s_trough1",
            "s_trough2",
            "s_trough3",
            "s_trough4",
        ):
            self.assertTrue(
                self.machine.switches[name].state,
                f"{name} devrait être actif au démarrage"
            )

    def test_trough_transfers_one_ball_to_plunger(self):
        trough = self.machine.ball_devices["bd_trough"]
        plunger = self.machine.ball_devices["bd_plunger"]

        self.assertEqual(1, trough.eject(target=plunger))
        self.advance_time_and_run(0.1)

        self.hit_switch_and_run("s_plunger_lane", 0)
        self.advance_time_and_run(0.6)

        self.assertEqual(3, trough.balls)
        self.assertEqual(1, plunger.balls)

    def test_plunger_launches_ball_to_playfield(self):
        trough = self.machine.ball_devices["bd_trough"]
        plunger = self.machine.ball_devices["bd_plunger"]
        playfield = self.machine.playfields["playfield"]
        plunger_coil = self.machine.coils["c_plunger_eject"]

        # Démarrer une partie avec le vrai switch de démarrage.
        self.assertEqual(4, trough.balls)
        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)

        self.assertIsNotNone(self.machine.game)

        # Valider le héros pour laisser MPF démarrer la balle et préparer le lanceur.
        self.hit_and_release_switch("s_fire_button")
        self.advance_time_and_run(1)

        self.assertEqual(1, plunger.balls)
        self.assertTrue(self.machine.switches["s_plunger_lane"].state)

        # Appui sur le bouton de lancement.
        self.mock_event("balldevice_bd_plunger_ball_eject_success")
        with patch.object(
                plunger_coil.hw_driver,
                "pulse",
                wraps=plunger_coil.hw_driver.pulse) as plunger_pulse:
            self.hit_and_release_switch("s_plunger")
            self.advance_time_and_run(0.1)
            self.assertTrue(plunger_pulse.called)

        # La bille quitte le couloir.
        self.release_switch_and_run("s_plunger_lane", 0.1)
        self.advance_time_and_run(3.1)

        # Vérification du transfert vers le plateau.
        self.assertEqual(0, plunger.balls)
        self.assertEqual(1, playfield.balls)
        self.assertEventCalled(
            "balldevice_bd_plunger_ball_eject_success",
            times=1)

    def test_playfield_ball_returns_to_trough(self):
        trough = self.machine.ball_devices["bd_trough"]
        plunger = self.machine.ball_devices["bd_plunger"]
        playfield = self.machine.playfields["playfield"]

        self.assertEqual(4, trough.balls)

        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)
        self.assertIsNotNone(self.machine.game)

        self.hit_and_release_switch("s_fire_button")
        self.advance_time_and_run(1)

        self.assertEqual(1, plunger.balls)
        self.assertTrue(self.machine.switches["s_plunger_lane"].state)

        self.mock_event("balldevice_bd_trough_ball_enter")
        self.mock_event("ball_drain")
        self.mock_event("balldevice_bd_trough_ball_count_changed")

        self.hit_and_release_switch("s_plunger")
        self.advance_time_and_run(0.1)
        self.release_switch_and_run("s_plunger_lane", 0.1)
        self.advance_time_and_run(3.1)

        self.assertEqual(0, plunger.balls)
        self.assertEqual(1, playfield.balls)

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
        self.advance_time_and_run(1.0)
        self.advance_time_and_run(0.6)

        self.assertEqual(0, playfield.balls)
        self.assertEqual(4, trough.balls)

        for name in (
            "s_trough1",
            "s_trough2",
            "s_trough3",
            "s_trough4",
        ):
            self.assertTrue(
                self.machine.switches[name].state,
                f"{name} devrait être actif après le retour"
            )

        self.assertEventCalled(
            "balldevice_bd_trough_ball_enter",
            times=1)
        self.assertEventCalled(
            "ball_drain",
            times=1)


class TestGoldorakSkillShotSlides(MpfBcpTestCase):

    def get_machine_path(self):
        return os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..")
        )

    def get_config_file(self):
        return "config.yaml"

    def get_platform(self):
        return "smart_virtual"

    def prepare_skill_shot(self, random_choice=1):
        self.hit_and_release_switch("s_start_button")
        self.advance_time_and_run(1)
        self.assertIsNotNone(self.machine.game)

        with patch("random.randint", return_value=random_choice):
            self.hit_and_release_switch("s_fire_button")
            self.advance_time_and_run(1)

        self.assertModeRunning("skill_shot")
        self._bcp_external_client.reset_and_return_queue()

    def assert_slide_result(self, event_name, slide_name):
        self.mock_event("skill_shot_clear_slides")
        self._bcp_external_client.reset_and_return_queue()

        self.post_event(event_name)
        self.advance_time_and_run(0.1)

        queue = self._bcp_external_client.reset_and_return_queue()
        trigger_commands = [
            (command, args)
            for command, args in queue
            if command == "trigger"
        ]
        play_commands = [
            args for _, args in trigger_commands
            if args.get("name") == "slides_play"
        ]

        removal_commands = [
            args for args in play_commands
            if "skill_shot_reussi" in args.get("settings", {})
            and "skill_shot_perdu" in args.get("settings", {})
            and all(
                settings.get("action") == "remove"
                for settings in (
                    args["settings"]["skill_shot_reussi"],
                    args["settings"]["skill_shot_perdu"])
            )
        ]
        self.assertEqual(1, len(removal_commands))

        target_commands = [
            args for args in play_commands
            if slide_name in args.get("settings", {})
            and args["settings"][slide_name].get("action") == "play"
        ]
        self.assertEqual(1, len(target_commands))

        removal_index = play_commands.index(removal_commands[0])
        target_index = play_commands.index(target_commands[0])
        self.assertLess(removal_index, target_index)

        play = target_commands[0]
        settings = play["settings"]
        self.assertIn(slide_name, settings)
        self.assertEqual(500, play.get("priority"))
        self.assertEqual(500, settings[slide_name].get("priority"))
        self.assertIsNone(settings[slide_name].get("expire"))

        self.assertEventCalled("skill_shot_clear_slides", times=1)

    def test_skill_initial_success_plays_reussi_slide(self):
        self.prepare_skill_shot(random_choice=1)
        self.assert_slide_result(
            "skill_initial_success",
            "skill_shot_reussi")

    def test_skill_super_success_plays_reussi_slide(self):
        self.prepare_skill_shot(random_choice=1)
        self.assert_slide_result(
            "skill_super_success",
            "skill_shot_reussi")

    def test_skill_initial_failed_plays_perdu_slide(self):
        self.prepare_skill_shot(random_choice=1)
        self.assert_slide_result(
            "skill_initial_failed",
            "skill_shot_perdu")

    def test_skill_super_failed_plays_perdu_slide(self):
        self.prepare_skill_shot(random_choice=1)
        self.assert_slide_result(
            "skill_super_failed",
            "skill_shot_perdu")
