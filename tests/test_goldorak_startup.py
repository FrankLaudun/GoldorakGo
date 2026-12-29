
import os
from unittest.mock import patch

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
