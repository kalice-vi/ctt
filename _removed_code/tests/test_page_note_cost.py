"""A page note must not bury the result it is attached to.

The note exists so a run does not mistake "wrote the artifact" for "finished the walk". It has to
be read for that to work, and a run that sees the same paragraph on every artifact call learns to
skip the region - taking whatever the tool actually said with it.

Round 23 failed exactly here. With a page open, the note that reached the model was 2005 bytes and
byte-identical on consecutive calls, so the run never read the 118-byte heredoc syntax error under
it, and reported "the gate blocked terminal" instead of its own bug.

The fixture drives the real tools: gate -> select -> page, so a page is genuinely open. A test that
merely creates a mission gets the no-selection pointer, which is short and would pass vacuously.
"""
import importlib.util, json, os, pathlib, tempfile, unittest
from unittest.mock import patch

tempfile.tempdir = os.environ.get("TMPDIR") or str(pathlib.Path(__file__).resolve().parents[2])
STAGE = pathlib.Path(__file__).resolve().parents[1]

# The note has to be read alongside the payload. Anything near this size, repeated per call,
# pushes the payload out of the region a model attends to.
FIRST_CALL_CEILING = 2600
REPEAT_CEILING = 700


class HostContext:
    def __init__(self): self.hooks={}; self.tools={}; self.sections={}; self.skills={}
    def register_hook(self,name,callback,**kw): self.hooks[name]=callback
    def turn_origin(self): return None
    def register_skill(self,name,path,**kw): self.skills[name]=path
    def register_system_prompt_section(self,name,text,**kw): self.sections[name]=text
    def register_auxiliary_task(self,*a,**kw): pass
    def register_tool(self,name,toolset,schema,handler,**kw): self.tools[name]=handler
    def get_config(self,key,default=None): return default


class PageNoteCost(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.env=patch.dict(os.environ,{'HERMES_HOME':self.tmp.name}); self.env.start()
        spec=importlib.util.spec_from_file_location('ctt_note_cost_fixture',STAGE/'__init__.py')
        self.plugin=importlib.util.module_from_spec(spec); spec.loader.exec_module(self.plugin)
        self.ctx=HostContext(); self.plugin.register(self.ctx)
        self.ctx.hooks['pre_llm_call'](session_id='s',user_message='Draw a village as an SVG',
                                       conversation_history=[],is_first_turn=True,turn_id='t',
                                       task_id='host-s')
        # Walk to a genuinely open page. Without this the note is the short no-selection pointer
        # and every length assertion below would pass for the wrong reason.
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

    def _say(self, call_id, result=None, tool='write_file'):
        payload = result if result is not None else json.dumps(
            {'path': 'village.svg', 'bytes_written': 11393, 'verified': True})
        out = self.ctx.hooks['transform_tool_result'](
            session_id='s', task_id='host-s', tool_name=tool,
            args={'path': 'village.svg'}, result=payload, tool_call_id=call_id)
        return out if isinstance(out, str) else (payload if out is None else json.dumps(out))

    def test_a_page_is_actually_open(self):
        """Guard. A mission with no page selected makes every other test here vacuous."""
        self.assertTrue(self.opened.get('ok'), self.opened)
        self.assertIn('is open at page', self._say('call-0'))

    def test_first_note_is_bounded(self):
        self.assertLess(len(self._say('call-1').encode()), FIRST_CALL_CEILING)

    def test_repeat_note_is_short(self):
        """The same paragraph twice running is the defect."""
        self._say('call-1')
        second = self._say('call-2')
        self.assertLess(len(second.encode()), REPEAT_CEILING,
                        'the repeat note repeats the whole paragraph instead of naming the page')

    def test_short_note_still_names_page_and_advance(self):
        """Shrinking must not lose the one thing the note is for."""
        self._say('call-1')
        short = self._say('call-2')
        self.assertIn('page', short.lower())
        self.assertTrue('ctt_workflow' in short or 'ctt_task' in short,
                        'the shortened note stopped naming the call that advances the walk')

    def test_payload_survives_the_note(self):
        """The tool's own output must remain the last thing in the string, intact."""
        payload = json.dumps({'path': 'a.py', 'verified': True})
        out = self._say('call-3', result=payload)
        self.assertIn('"verified": true', out)
        self.assertTrue(out.rstrip().endswith('}'),
                        'the note was appended after the payload instead of before it')

    def test_reads_carry_no_note(self):
        """A search result is not a decision point; gluing the note on corrupts JSON payloads."""
        raw = json.dumps({'data': {'web': [{'url': 'https://example.test', 'title': 'x'}]}})
        out = self.ctx.hooks['transform_tool_result'](
            session_id='s', task_id='host-s', tool_name='web_search',
            args={'query': 'village'}, result=raw, tool_call_id='call-9')
        self.assertTrue(out is None or 'is open at page' not in str(out))


if __name__ == '__main__':
    unittest.main(verbosity=2)
