import unittest
from unittest.mock import Mock

import desktop_launcher
from core.update_status import release_status
from core.update_watch import UpdateWatch


class UpdateConsentTests(unittest.TestCase):
    def test_watch_deduplicates_and_does_not_overlap_checks(self):
        watch=UpdateWatch('2.0.12')
        watch.busy=True;watch.next_check=200
        watch.fetch=Mock()
        self.assertIsNone(watch.tick(now=100))
        watch.fetch.assert_not_called()
        watch.results.put({'version':'2.0.13'})
        self.assertEqual(watch.tick(now=100)['version'],'2.0.13')
        watch.results.put({'version':'2.0.13'})
        self.assertIsNone(watch.tick(now=100))

    def test_watch_ignores_failed_checks_and_older_releases(self):
        watch=UpdateWatch('2.0.12');watch.next_check=200
        for release in (None,{'version':'2.0.0'},{'version':'2.0.12'}):
            watch.results.put(release)
            self.assertIsNone(watch.tick(now=100))

    def test_comparison(self):
        for state, latest, expected in [
            ({}, '2.0.13', 'first_install'),
            ({'current':'2.0.12'}, '2.0.12', 'current'),
            ({'current':'2.0.12'}, '2.0.0', 'current'),
            ({'current':'2.0.12'}, '2.0.13', 'available'),
            ({'current':'2.0.12','rejected':'2.0.13'}, '2.0.13', 'rejected'),
        ]:
            with self.subTest(state=state, latest=latest):
                self.assertEqual(release_status(state, {'version':latest})[0], expected)

    def run_plan(self,answer,rejected=False,installs=True):
        """A janela real decide; processos e rede sao simulados."""
        from types import SimpleNamespace
        from core.entry_controller import Plan
        entry=desktop_launcher.Entry.__new__(desktop_launcher.Entry)
        entry.args=SimpleNamespace(prepare_only=False,validate_artifacts=None);entry.surface=Mock();entry.requested=None
        entry.controller=Mock();entry.controller.installation.state.return_value={'current':'2.0.12'}
        entry.events=__import__('queue').Queue();entry.release=None;entry.closed=False;entry.task=0
        entry.download_size=Mock(return_value='1 MB');entry._prepare=Mock();entry.work=lambda body,stage='lookup':body()
        if not installs:entry.controller.update.side_effect=OSError('download failed')
        entry.on_plan(Plan('update','Atualização pronta',release={'version':'2.0.13'},report={'current':'2.0.12'}))
        actions=entry.surface.set_actions.call_args.args[0]
        entry.controller.update.assert_not_called()
        if answer is not None:next(run for label,run,kind in actions if (kind=='primary')==answer)()
        return entry

    def test_nothing_is_installed_before_an_answer(self):
        entry=self.run_plan(None);entry._prepare.assert_not_called()

    def test_decline_opens_current_without_installing(self):
        entry=self.run_plan(False);entry.controller.update.assert_not_called();entry._prepare.assert_called_once()

    def test_accept_installs_then_opens(self):
        entry=self.run_plan(True);entry.controller.update.assert_called_once();entry._prepare.assert_called_once()

    def test_failed_update_is_reported_and_current_version_still_opens(self):
        entry=self.run_plan(True,installs=False);hints=[e for e in list(entry.events.queue) if e[0]=='hint']
        self.assertEqual(hints[0][2],'warning');self.assertIn('não aplicada',hints[0][1]);entry._prepare.assert_called_once()

    def test_crash_during_use_never_changes_version(self):
        from core.entry_controller import EntryController
        controller=EntryController.__new__(EntryController);controller.installation=Mock()
        controller.installation.state.return_value={'current':'2.0.13','previous':'2.0.12','pending':False}
        self.assertEqual(controller.failed_to_open(),'choose');controller.installation.rollback.assert_not_called()


if __name__=='__main__':unittest.main()
