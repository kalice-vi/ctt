"""A run that stops before reading the walk gets one more turn - and a stuck one is told why.

`pre_llm_call` fires once per user turn and a whole run is one turn, so stating the goal at the
start reaches a model that is still working. It does not reach a model that has already stopped
calling tools, which is what four recorded runs did: read one or two pages, write the artifact
by hand, finish. The only moment left is the `pre_verify` gate that runs just before the turn
ends, and it is the one hook this plugin did not register.

The same gate must tell "stopped too early" apart from "cannot advance". Repeating the same
instruction at a model the workflow service has already refused is how a run spins; the refusal
is named instead, and once it has been named the nudge is dropped rather than repeated forever.

The fixture drives the real tools - gate -> select -> page - so a page is genuinely open and the
service, not a stub, decides what a refusal looks like.
"""
import importlib.util, json, os, pathlib, tempfile, unittest
from unittest.mock import patch

tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
STAGE = pathlib.Path(__file__).resolve().parents[1]


class HostContext:
    def __init__(self): self.hooks={}; self.tools={}; self.sections={}; self.skills={}
    def register_hook(self,name,callback,**kw): self.hooks[name]=callback
    def turn_origin(self): return None
    def register_skill(self,name,path,**kw): self.skills[name]=path
    def register_system_prompt_section(self,name,text,**kw): self.sections[name]=text
    def register_auxiliary_task(self,*a,**kw): pass
    def register_tool(self,name,toolset,schema,handler,**kw): self.tools[name]=handler
    def get_config(self,key,default=None): return default


class StopTimeContinuation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name}); self.env.start()
        spec=importlib.util.spec_from_file_location('ctt_stop_fixture',STAGE/'__init__.py')
        self.plugin=importlib.util.module_from_spec(spec); spec.loader.exec_module(self.plugin)
        self.ctx=HostContext(); self.plugin.register(self.ctx)
        self.ctx.hooks['pre_llm_call'](session_id='s',user_message='Draw a village as an SVG',
                                       conversation_history=[],is_first_turn=True,turn_id='t',
                                       task_id='host-s')
        self._call({'action': 'menu'})
        self._call({'action': 'select', 'gate_id': 'root', 'choice_id': 'creative',
                    'rationale': 'A village illustration is creative work'})
        self._call({'action': 'select', 'gate_id': 'creative', 'choice_id': 'creative-asset',
                    'rationale': 'The deliverable is a drawn asset'})
        self.opened = self._call({'action': 'page'})

    def tearDown(self):
        self.env.stop(); self.tmp.cleanup()

    def _call(self, args):
        raw = self.ctx.tools['ctt_workflow'](args, session_id='s', task_id='host-s')
        return json.loads(raw) if isinstance(raw, str) else raw

    def _stop(self):
        """What the host asks just before the turn ends; None means the turn finishes."""
        out = self.ctx.hooks['pre_verify'](session_id='s', platform='cli', model='m', coding=True,
                                          attempt=0, final_response='done',
                                          changed_paths=['village.svg'], task_id='host-s')
        return out

    def test_a_page_is_actually_open(self):
        """Guard. With no page selected the gate has nothing to continue and every test passes
        for the wrong reason."""
        self.assertTrue(self.opened.get('ok'), self.opened)
        self.assertTrue(self._stop(), 'the hook was not registered under pre_verify')

    def test_stopping_with_the_walk_unread_keeps_the_turn_going(self):
        out = self._stop()
        self.assertIsInstance(out, dict)
        self.assertEqual(out.get('action'), 'continue')
        message = out.get('message') or ''
        self.assertIn('not completed this task', message)
        self.assertTrue('page' in message.lower(), message)

    def test_the_message_carries_what_the_goal_says_is_owed(self):
        """It must be the goal's own text, not a second, independently worded instruction.

        `Tier 1 is the floor` is produced by the goal (ctt_runtime.goal_progress) and by nothing
        else on this path, so finding it proves the continuation reuses the goal rather than
        inventing a parallel demand that could drift from what the mission is actually owed.
        """
        message = (self._stop() or {}).get('message') or ''
        self.assertIn('Tier 1 is the floor', message)
        self.assertIn('read them before anything else', message)

    def test_a_stall_is_named_and_then_dropped(self):
        """A model already sent back without progress is asked for the blockage, not told the same
        thing again - and after three sends with nothing moving, the nudge stops.

        What this test used to assert was that the refusal was named back to the run. The refusals
        are deleted, so there is nothing to name: what remains is the rule that made the old test
        worth writing - the continuation must say something different once the run has stalled, and
        must eventually stop instead of spinning.
        """
        advanced = self._call({'action': 'next', 'page_id': 'authority',
                               'source_tool_call_ids': ['call_never_observed']})
        # An id this mission never observed is not evidence for the page, so the advance is not
        # acted on - recorded that way rather than refused.
        self.assertFalse(advanced.get('ok'), advanced)
        self._stop()                       # first nudge: the walk is unfinished
        stalled = self._stop()             # pages_read has not moved since the last send
        message = stalled.get('message') or ''
        self.assertIn('Nothing has moved', message)
        self.assertIn('blocking you', message)
        self.assertNotIn('refused', message)   # the refusal vocabulary went with the refusals
        self._stop()                       # third send
        self.assertIsNone(self._stop(), 'a fourth send with nothing moving is a spin, not a nudge')

    def test_the_nudge_is_dropped_rather_than_repeated_forever(self):
        self._call({'action': 'next', 'page_id': 'authority',
                    'source_tool_call_ids': ['call_never_observed']})
        seen = [self._stop() for _ in range(4)]
        self.assertTrue(all(seen[:3]), 'the gate gave up while the stall was still unnamed')
        self.assertIsNone(seen[3], 'a stalled run was spun past the point of naming the blockage')

    def test_an_unknown_session_is_left_alone(self):
        """No mission is not a mission that owes pages."""
        self.assertIsNone(self.ctx.hooks['pre_verify'](session_id='not-a-session', attempt=0))


if __name__ == '__main__':
    unittest.main(verbosity=2)
