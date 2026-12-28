"""Stage transition command: records, gates and retries, through both script layouts."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
DEVKIT = ROOT / '.mt-agent-devkit/scripts'
TEMPLATES = ROOT / '.mt-agent-devkit/distribution/phase2/templates/scripts'
RUNTIME = '.claude/agents/working'
STORY = 'ST-000001'
NEXT = 'ST-000002'
COMMAND = runpy.run_path(str(TEMPLATES / 'stage_transition.py'), init_globals={'SIBLING_DIR': str(DEVKIT)},
                         run_name='stage_transition')
MAIN = COMMAND['main']
STATE = """# Sprint Pipeline State
**Story:** {story}
**Stage:** 0
**Sessions:**
- impl_session:
- reviewer_session:
- qa_session:
- po_session:
**Updated:** 2026-01-01T00:00
"""


class Project:
    def __init__(self, test):
        temporary = tempfile.TemporaryDirectory()
        test.addCleanup(temporary.cleanup)
        self.target = Path(temporary.name).resolve() / 'project'
        self.runtime = self.target / RUNTIME
        (self.runtime / 'tmp').mkdir(parents=True)
        (self.target / '.claude/harness').mkdir(parents=True)
        binding = dict(PROVIDER_ROOT='.claude', RUNTIME_ROOT=RUNTIME, COMMAND_ROOT='.claude/agents')
        (self.target / '.claude/harness/state-paths.json').write_text(json.dumps(binding))
        self.config = Path(temporary.name) / 'claude-config'
        self.labels = {STORY: 'ready', NEXT: 'ready'}
        self.new_state(STORY)
        self.test = test

    def new_state(self, story):
        (self.runtime / 'tmp/sprint_pipeline_state.md').write_text(STATE.format(story=story))

    def state(self):
        return (self.runtime / 'tmp/sprint_pipeline_state.md').read_text()

    def run(self, command, *extra, story=STORY):
        arguments = [command, '--target', str(self.target), '--provider', 'claude', '--runtime-root', RUNTIME,
                     '--run', 'run1', *extra]
        if story:
            arguments += ['--story', story]
        out, err = io.StringIO(), io.StringIO()
        status = lambda pipeline, wanted: self.labels[wanted]
        with mock.patch.object(COMMAND['Pipeline'], 'status', status), \
                mock.patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.config)}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = MAIN(arguments)
        return code, out.getvalue() + err.getvalue()

    def ok(self, command, *extra, story=STORY):
        code, output = self.run(command, *extra, story=story)
        self.test.assertEqual(code, 0, output)
        return output

    def stage(self, stage, role, kind, label, end_label, story=STORY, agent=None, run='run1'):
        self.labels[story] = label
        inline = role == 'Orchestrator'
        self.ok('start', '--stage', stage, '--role', role, '--kind', kind, '--run', run, story=story)
        if not inline:
            self.ok('session', '--stage', stage, '--role', role, '--session-id', agent or 'agent-' + stage,
                    '--run', run, story=story)
        self.labels[story] = end_label
        self.ok('end', '--stage', stage, '--role', role, '--status', 'completed', '--model', 'm',
                '--retro', 'clean', '--run', run, story=story)

    def implement(self, story=STORY):
        self.stage('stage-1-implementation', 'Developer', 'implement', 'ready', 'review', story)

    def until_testing(self):
        self.implement()
        self.stage('review', 'Technical_Lead', 'review', 'review', 'testing')

    def rows(self):
        path = self.runtime / 'tmp/token-metrics/run1.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()]

    def drop_rows(self, stage):
        kept = [row for row in self.rows() if row['stage'] != stage]
        text = ''.join(json.dumps(row, sort_keys=True) + '\n' for row in kept)
        (self.runtime / 'tmp/token-metrics/run1.jsonl').write_text(text)

    def record(self, stage, role):
        return self.runtime / 'tmp/retro-completion/run1' / STORY / (stage + '_' + role + '.json')

    def transcript(self, agent, *times):
        folder = self.config / 'projects' / COMMAND['re'].sub(r'[^A-Za-z0-9-]', '-', str(self.target))
        folder = folder / 'parent/subagents'
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / ('agent-' + agent + '.jsonl')
        with path.open('a') as stream:
            stream.write(json.dumps(dict(type='attachment', timestamp='2026-01-01T00:00:00Z')) + '\n')
            for index, moment in enumerate(times):
                usage = dict(input_tokens=1, cache_creation_input_tokens=0, cache_read_input_tokens=0, output_tokens=2)
                message = dict(id=moment + str(index), usage=usage, stop_reason='end_turn', content=[])
                stream.write(json.dumps(dict(type='assistant', timestamp=moment, message=message)) + '\n')


class StageTransitionTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(self)

    def assert_blocked(self, code, text, command, *extra, **options):
        actual, output = self.project.run(command, *extra, **options)
        self.assertEqual(actual, code, output)
        self.assertIn(text, output)

    def closure_start(self):
        return 'start', '--stage', 'stage-4-closure', '--role', 'Orchestrator', '--kind', 'closure'

    def close(self, story=STORY):
        self.project.stage('stage-4-closure', 'Orchestrator', 'closure', 'testing', 'done', story)
        self.project.stage('story_total', 'Orchestrator', 'total', 'done', 'done', story)

    def test_full_story_writes_state_rows_and_records(self):
        self.project.until_testing()
        self.close()
        self.assertEqual([row['role'] for row in self.project.rows()], ['Developer', 'TL', 'Orchestrator', 'Orchestrator'])
        state = self.project.state()
        self.assertIn('**Stage:** 5', state)
        self.assertIn('- impl_session: agent-stage-1-implementation', state)
        self.assertIn('- reviewer_session: agent-review', state)
        self.project.ok('check', '--gate', 'final')

    def test_missing_retro_record_stops_closure(self):
        self.project.until_testing()
        self.project.record('review', 'Technical_Lead').unlink()
        self.assert_blocked(2, 'missing trigger evaluation', *self.closure_start())

    def test_retro_is_unknown_and_blocks_without_a_clean_report(self):
        self.project.ok('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.project.ok('session', '--stage', 'stage-1-implementation', '--role', 'Developer', '--session-id', 'agent-1')
        self.project.labels[STORY] = 'review'
        self.project.ok('end', '--stage', 'stage-1-implementation', '--role', 'Developer', '--status', 'completed',
                        '--model', 'm')
        record = json.loads(self.project.record('stage-1-implementation', 'Developer').read_text())
        self.assertEqual(record['state'], 'unknown')
        self.project.labels[STORY] = 'testing'
        self.assert_blocked(2, 'unknown trigger evaluation', *self.closure_start())

    def test_stage_missing_from_the_expected_list_stops_closure(self):
        self.project.until_testing()
        path = self.project.runtime / 'tmp' / (STORY + '_expected.json')
        path.write_text(json.dumps(json.loads(path.read_text())[:1]))
        self.assert_blocked(2, 'stage missing from the expected list: review', *self.closure_start())

    def test_missing_row_stops_closure_but_unavailable_row_counts(self):
        self.project.until_testing()
        self.assertEqual(self.project.rows()[1]['usage_source'], 'unavailable')
        self.project.drop_rows('review')
        self.assert_blocked(2, 'no telemetry row: review (TL)', *self.closure_start())

    def test_missing_transcript_stores_unavailable_usage(self):
        self.project.implement()
        row = self.project.rows()[0]
        self.assertEqual(row['usage_source'], 'unavailable')
        self.assertIsNone(row['input_tokens'])
        self.assertIsNotNone(row['started_at'])

    def test_times_and_usage_come_from_the_transcript(self):
        self.project.transcript('agent-t', '2026-01-02T10:00:00.400Z', '2026-01-02T10:05:00.000Z')
        self.project.stage('stage-1-implementation', 'Developer', 'implement', 'ready', 'review', agent='agent-t')
        row = self.project.rows()[0]
        self.assertEqual((row['started_at'], row['ended_at'], row['duration_ms']),
                         ('2026-01-02T10:00:00Z', '2026-01-02T10:05:00Z', 300000))
        self.assertEqual((row['usage_source'], row['output_tokens']), ('raw_transcript', 4))

    def test_resumed_stage_counts_only_its_own_interval(self):
        self.project.transcript('agent-t', '2026-01-02T10:00:00Z')
        self.project.stage('stage-1-implementation', 'Developer', 'implement', 'ready', 'review', agent='agent-t')
        self.project.ok('start', '--stage', 'fix-1', '--role', 'Developer', '--kind', 'fix', '--session-id', 'agent-t')
        self.project.transcript('agent-t', '2026-01-02T11:00:00Z', '2026-01-02T11:01:00Z')
        self.project.ok('end', '--stage', 'fix-1', '--role', 'Developer', '--status', 'completed', '--model', 'm')
        row = self.project.rows()[1]
        self.assertEqual((row['session_mode'], row['requests'], row['started_at']),
                         ('same_session_resume', 2, '2026-01-02T11:00:00Z'))

    def test_interrupted_stage_without_evidence_has_no_end_time(self):
        self.project.ok('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.project.ok('session', '--stage', 'stage-1-implementation', '--role', 'Developer', '--no-worker')
        self.project.ok('end', '--stage', 'stage-1-implementation', '--role', 'Developer', '--status', 'interrupted',
                        '--model', 'm')
        row = self.project.rows()[0]
        self.assertEqual((row['ended_at'], row['duration_ms']), (None, None))
        self.assertEqual(row['unavailable_fields'][:2], ['ended_at', 'duration_ms'])

    def test_wrong_label_blocks_start_and_is_reported_after_end_records(self):
        self.project.labels[STORY] = 'in-progress'
        self.assert_blocked(3, "is 'in-progress' at start", 'start', '--stage', 'review', '--role', 'Technical_Lead',
                            '--kind', 'review')
        self.assertFalse((self.project.runtime / 'tmp/stage-ledger').exists())
        self.project.ok('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.project.ok('session', '--stage', 'stage-1-implementation', '--role', 'Developer', '--session-id', 'agent-1')
        self.assert_blocked(3, "is 'in-progress' after the stage", 'end', '--stage', 'stage-1-implementation',
                            '--role', 'Developer', '--status', 'completed', '--model', 'm')
        self.assertEqual(len(self.project.rows()), 1)

    def test_qa_fix_re_review_and_re_check(self):
        self.project.until_testing()
        self.project.stage('stage-3-qa', 'QA', 'qa', 'testing', 'testing')
        self.project.stage('fix-1', 'Developer', 'fix', 'testing', 'testing')
        self.project.stage('review-rr1', 'Technical_Lead', 'review', 'testing', 'testing')
        self.project.stage('consultation-c1', 'Technical_Lead', 'consult', 'testing', 'testing')
        self.project.stage('stage-3-qa-rr1', 'QA', 'qa', 'testing', 'testing')
        self.assertIn('**Stage:** 3', self.project.state())
        self.close()

    def test_stale_stage_is_reported_and_not_rewritten(self):
        self.project.implement()
        self.project.labels[STORY] = 'testing'
        self.assert_blocked(2, 'continue at Stage 3', 'check', '--gate', 'resume')
        self.assertIn('**Stage:** 1', self.project.state())

    def test_pending_session_refuses_a_second_worker_until_resolved(self):
        start = ('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.project.ok(*start)
        self.assertIn('- impl_session: PENDING', self.project.state())
        self.assert_blocked(4, 'a worker may already exist', *start)
        self.project.labels[STORY] = 'in-progress'
        self.assert_blocked(4, 'still has a PENDING session', 'start', '--stage', 'fix-1', '--role', 'Developer',
                            '--kind', 'fix')
        self.assert_blocked(4, 'PENDING session', 'check', '--gate', 'resume')
        self.project.ok('session', '--stage', 'stage-1-implementation', '--role', 'Developer', '--no-worker')
        self.project.ok(*start)
        self.assertIn('- impl_session: PENDING', self.project.state())

    def test_repeated_start_and_end_complete_without_duplicates(self):
        self.project.implement()
        self.project.record('stage-1-implementation', 'Developer').unlink()
        end = ('end', '--stage', 'stage-1-implementation', '--role', 'Developer', '--status', 'completed',
               '--model', 'm', '--retro', 'clean')
        self.project.ok(*end)
        self.assertEqual(len(self.project.rows()), 1)
        self.assertTrue(self.project.record('stage-1-implementation', 'Developer').is_file())
        expected = json.loads((self.project.runtime / 'tmp' / (STORY + '_expected.json')).read_text())
        self.assertEqual(len(expected), 1)
        self.assert_blocked(2, 'already ended', 'start', '--stage', 'stage-1-implementation', '--role', 'Developer',
                            '--kind', 'implement')

    def test_next_story_needs_the_previous_closing_rows(self):
        self.project.until_testing()
        self.project.labels[STORY] = 'done'
        start = ('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.assert_blocked(2, 'no closure row', *start, story=NEXT)
        self.close()
        self.project.new_state(NEXT)
        self.project.ok(*start, story=NEXT)

    def test_refinement_of_the_next_story_keeps_its_gate(self):
        self.project.until_testing()
        self.project.labels[STORY] = 'done'
        self.project.stage('refine-stage4', 'Product_Owner', 'refine', 'ready', 'ready', NEXT)
        self.assert_blocked(2, 'no closure row', 'start', '--stage', 'stage-1-implementation', '--role', 'Developer',
                            '--kind', 'implement', story=NEXT)

    def test_every_started_closing_stage_needs_its_row(self):
        self.project.until_testing()
        self.close()
        self.project.stage('hotfix-1', 'Developer', 'hotfix', 'done', 'review')
        self.project.stage('stage-4-closure-2', 'Orchestrator', 'closure', 'testing', 'done')
        self.project.drop_rows('stage-4-closure-2')
        self.assert_blocked(2, 'no telemetry row: stage-4-closure-2', 'check', '--gate', 'next-story', story=NEXT)

    def test_done_story_without_closure_is_closed_late(self):
        self.project.until_testing()
        self.project.labels[STORY] = 'done'
        next_start = ('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement')
        self.assert_blocked(2, 'no closure row', *next_start, story=NEXT)
        self.close_at_done()
        row = next(row for row in self.project.rows() if row['stage'] == 'stage-4-closure')
        self.assertEqual((row['started_at'], row['ended_at'], row['duration_ms']), (None, None, None))
        self.project.ok(*next_start, story=NEXT)
        self.project.labels[STORY] = 'done'
        self.assert_blocked(3, "is 'done' at start", 'start', '--stage', 'closure-again', '--role', 'Orchestrator',
                            '--kind', 'closure')

    def test_unrecorded_hotfix_closure_in_a_new_run_is_closed_late(self):
        self.hotfix_left_unclosed('run2')

    def test_unrecorded_hotfix_closure_in_the_same_run_blocks_until_closed(self):
        self.hotfix_left_unclosed('run1')

    def hotfix_left_unclosed(self, run):
        self.project.until_testing()
        self.close()
        self.project.stage('hotfix-1', 'Developer', 'hotfix', 'done', 'review', run=run)
        self.project.labels[STORY] = 'done'
        next_start = ('start', '--stage', 'stage-1-implementation', '--role', 'Developer', '--kind', 'implement',
                      '--run', run)
        self.assert_blocked(2, 'no closure row', *next_start, story=NEXT)
        self.project.stage('hotfix-closure', 'Orchestrator', 'closure', 'done', 'done', run=run)
        self.project.stage('hotfix-total', 'Orchestrator', 'total', 'done', 'done', run=run)
        self.project.ok(*next_start, story=NEXT)

    def test_open_stage_of_an_earlier_run_blocks_closure_until_ended(self):
        self.open_stage('stage-1-implementation', 'Developer', 'implement', 'in-progress')
        self.story_in_run2()
        start = self.closure_start() + ('--run', 'run2')
        self.assert_blocked(2, 'run run1, stage stage-1-implementation', *start)
        self.assert_blocked(2, 'run run1', 'check', '--gate', 'final', '--run', 'run2')
        self.end_in_run1('stage-1-implementation', 'Developer')
        self.close_in('run2')

    def test_complete_stage_of_an_earlier_run_does_not_block(self):
        self.project.implement()
        self.project.stage('review', 'Technical_Lead', 'review', 'review', 'testing', run='run2')
        self.close_in('run2')

    def test_open_closure_of_an_earlier_run_blocks_story_total(self):
        self.project.until_testing()
        self.open_stage('stage-4-closure', 'Orchestrator', 'closure', 'testing')
        self.project.stage('stage-4-closure', 'Orchestrator', 'closure', 'testing', 'done', run='run2')
        self.project.ok('start', '--stage', 'story_total', '--role', 'Orchestrator', '--kind', 'total', '--run', 'run2')
        end = ('end', '--stage', 'story_total', '--role', 'Orchestrator', '--status', 'completed', '--model', 'm',
               '--retro', 'clean', '--run', 'run2')
        self.assert_blocked(2, 'run run1, stage stage-4-closure', *end)
        self.assert_blocked(2, 'run run1', 'check', '--gate', 'next-story', story=NEXT)
        self.end_in_run1('stage-4-closure', 'Orchestrator')
        self.project.ok('check', '--gate', 'final', '--run', 'run2')
        self.project.ok('check', '--gate', 'next-story', story=NEXT)

    def test_story_total_counts_the_closure_of_an_earlier_run(self):
        self.project.until_testing()
        self.project.stage('stage-4-closure', 'Orchestrator', 'closure', 'testing', 'done')
        self.project.stage('story_total', 'Orchestrator', 'total', 'done', 'done', run='run2')
        self.project.ok('check', '--gate', 'final', '--run', 'run2')
        self.project.ok('check', '--gate', 'next-story', story=NEXT)

    def test_open_hotfix_of_an_earlier_run_blocks_its_late_closure(self):
        self.project.until_testing()
        self.close()
        self.open_stage('hotfix-1', 'Developer', 'hotfix', 'done')
        self.project.labels[STORY] = 'done'
        start = ('start', '--stage', 'hotfix-closure', '--role', 'Orchestrator', '--kind', 'closure', '--run', 'run2')
        self.assert_blocked(2, 'run run1, stage hotfix-1', *start)
        self.end_in_run1('hotfix-1', 'Developer')
        self.project.ok(*start)

    def test_open_stage_before_a_hotfix_belongs_to_the_old_cycle(self):
        self.open_stage('consult', 'Technical_Lead', 'consult', 'in-progress')
        self.project.stage('hotfix-1', 'Developer', 'hotfix', 'done', 'review', run='run2')
        self.project.stage('hotfix-closure', 'Orchestrator', 'closure', 'testing', 'done', run='run2')
        self.project.stage('hotfix-total', 'Orchestrator', 'total', 'done', 'done', run='run2')

    def open_stage(self, stage, role, kind, label):
        self.project.labels[STORY] = label
        self.project.ok('start', '--stage', stage, '--role', role, '--kind', kind)
        if role != 'Orchestrator':
            self.project.ok('session', '--stage', stage, '--role', role, '--session-id', 'agent-open')

    def end_in_run1(self, stage, role):
        self.project.ok('end', '--stage', stage, '--role', role, '--status', 'interrupted', '--model', 'm',
                        '--retro', 'clean')

    def story_in_run2(self):
        self.project.stage('stage-1-implementation', 'Developer', 'implement', 'in-progress', 'review', run='run2')
        self.project.stage('review', 'Technical_Lead', 'review', 'review', 'testing', run='run2')

    def close_in(self, run):
        self.project.stage('stage-4-closure', 'Orchestrator', 'closure', 'testing', 'done', run=run)
        self.project.stage('story_total', 'Orchestrator', 'total', 'done', 'done', run=run)

    def close_at_done(self):
        self.project.stage('stage-4-closure', 'Orchestrator', 'closure', 'done', 'done')
        self.project.stage('story_total', 'Orchestrator', 'total', 'done', 'done')

    def test_blocked_story_does_not_stop_the_next_one(self):
        self.project.implement()
        self.project.labels[STORY] = 'blocked'
        self.project.new_state(NEXT)
        self.project.implement(NEXT)

    def test_last_story_total_checks_itself(self):
        self.project.until_testing()
        self.project.labels[STORY] = 'done'
        self.project.ok('start', '--stage', 'story_total', '--role', 'Orchestrator', '--kind', 'total')
        self.assert_blocked(2, 'no closure row', 'end', '--stage', 'story_total', '--role', 'Orchestrator',
                            '--status', 'completed', '--model', 'm', '--retro', 'clean')
        self.assert_blocked(2, 'no closure row', 'check', '--gate', 'final', story=None)

    def total_row(self, stage='story_total'):
        row = next(row for row in self.project.rows() if row['stage'] == stage)
        return row['started_at'], row['ended_at'], row['duration_ms']

    def timed_story(self):
        self.project.transcript('agent-a', '2026-01-02T10:00:00Z', '2026-01-02T10:05:00Z')
        self.project.stage('stage-1-implementation', 'Developer', 'implement', 'ready', 'review', agent='agent-a')
        self.project.stage('review', 'Technical_Lead', 'review', 'review', 'testing')

    def test_story_total_spans_the_story_and_a_hotfix_keeps_its_start(self):
        self.timed_story()
        self.close()
        closure = next(row for row in self.project.rows() if row['stage'] == 'stage-4-closure')
        start, end, duration = self.total_row()
        self.assertEqual((start, end), ('2026-01-02T10:00:00Z', closure['ended_at']))
        self.assertGreater(duration, 0)
        self.project.transcript('agent-h', '2026-01-03T10:00:00Z')
        self.project.stage('hotfix-1', 'Developer', 'hotfix', 'done', 'review', agent='agent-h')
        self.project.stage('hotfix-closure', 'Orchestrator', 'closure', 'testing', 'done')
        self.project.stage('story_total-2', 'Orchestrator', 'total', 'done', 'done')
        self.assertEqual(self.total_row('story_total-2')[0], '2026-01-02T10:00:00Z')

    def test_story_total_without_an_end_keeps_the_start(self):
        self.timed_story()
        self.project.labels[STORY] = 'done'
        self.close_at_done()
        self.assertEqual(self.total_row(), ('2026-01-02T10:00:00Z', None, None))

    def test_story_total_without_a_start_keeps_the_end(self):
        self.project.stage('review', 'Technical_Lead', 'review', 'review', 'testing')
        self.close()
        start, end, duration = self.total_row()
        self.assertEqual((start, duration), (None, None))
        self.assertIsNotNone(end)

    def test_story_total_without_a_closure_row_writes_nothing(self):
        self.project.until_testing()
        self.project.labels[STORY] = 'done'
        self.project.ok('start', '--stage', 'story_total', '--role', 'Orchestrator', '--kind', 'total')
        self.assert_blocked(2, 'no closure row', 'end', '--stage', 'story_total', '--role', 'Orchestrator',
                            '--status', 'completed', '--model', 'm', '--retro', 'clean')
        self.assertEqual(len(self.project.rows()), 2)
        self.assertFalse(self.project.record('story_total', 'Orchestrator').exists())

    def test_inline_product_owner_and_sprint_level_rows(self):
        self.project.until_testing()
        self.project.ok('start', '--stage', 'consultation-c1', '--role', 'PO', '--kind', 'consult',
                        '--session-mode', 'orchestrator_inline')
        self.project.ok('end', '--stage', 'consultation-c1', '--role', 'PO', '--status', 'completed', '--model', 'm',
                        '--retro', 'clean')
        self.assertTrue(self.project.record('consultation-c1', 'Orchestrator').is_file())
        self.assertEqual(self.project.rows()[-1]['role'], 'PO')
        self.assertIn('- po_session: inline', self.project.state())
        sprint = ('--stage', 'refine-stage4', '--role', 'PO', '--session-mode', 'orchestrator_inline')
        self.project.ok('start', *sprint, '--kind', 'sprint', story='sprint-1')
        self.project.ok('end', *sprint, '--status', 'completed', '--model', 'm', story='sprint-1')
        self.assertFalse((self.project.runtime / 'tmp/sprint-1_expected.json').exists())
        self.close()

    def test_story_started_before_the_command_only_warns(self):
        path = self.project.runtime / 'tmp' / (STORY + '_expected.json')
        identity = dict(provider='claude', run='run1', story=STORY, stage='stage-1-implementation', role='Developer')
        path.write_text(json.dumps([identity]))
        record = self.project.record('stage-1-implementation', 'Developer')
        record.parent.mkdir(parents=True)
        record.write_text(json.dumps(dict(identity, state='clean', triggers=[], contributions=[], evidence=[])))
        closure = dict(identity, stage='stage-4-closure', role='Orchestrator')
        path.write_text(json.dumps([identity, closure]))
        self.project.labels[STORY] = 'testing'
        self.assertIn('never started by this command', self.project.ok(*self.closure_start()))
        record.write_text(json.dumps(dict(identity, state='unknown', triggers=[], contributions=[], evidence=[])))
        self.assert_blocked(2, 'unknown trigger evaluation', *self.closure_start())


class ScriptLayoutTests(unittest.TestCase):
    """The command line runs from the devkit mirror and from an installed scripts folder."""

    def run_story_stage(self, scripts):
        project = Project(self)
        story_file = project.target / 'docs/stories' / (STORY + '.md')
        story_file.parent.mkdir(parents=True)
        common = [sys.executable, str(scripts / 'stage_transition.py')]
        options = ['--target', str(project.target), '--provider', 'claude', '--runtime-root', RUNTIME, '--run', 'run1',
                   '--story', STORY, '--stage', 'stage-1-implementation', '--role', 'Developer']
        strict = ['--mode', 'strict', '--story-file', 'docs/stories/' + STORY + '.md']
        steps = [('ready', ['start', '--kind', 'implement']), ('ready', ['session', '--session-id', 'agent-1']),
                 ('review', ['end', '--status', 'completed', '--model', 'm', '--retro', 'clean'])]
        environment = dict(os.environ, CLAUDE_CONFIG_DIR=str(project.config))
        for status, step in steps:
            story_file.write_text('**Status:** ' + status + '\n')
            result = subprocess.run(common + step + options + strict, capture_output=True, text=True, env=environment)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(project.rows()), 1)

    def test_devkit_mirror(self):
        self.run_story_stage(DEVKIT)

    def test_installed_layout(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        installed = Path(temporary.name)
        for name in ('stage_transition.py', 'telemetry.py', 'retro_completion.py'):
            shutil.copy(TEMPLATES / name, installed / name)
        shutil.copy(DEVKIT / 'wait_work.py', installed / 'wait_work.py')
        self.run_story_stage(installed)


if __name__ == '__main__':
    unittest.main()
