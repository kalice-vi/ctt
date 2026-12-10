"""Standalone runtime task and progressive workflow CLI; no key file reads."""
from pathlib import Path
import argparse, importlib.util, json, os, sys
ROOT = Path(__file__).resolve().parents[3]
_MODULES = {}

def load(name, path):
    if name not in _MODULES:
        spec = importlib.util.spec_from_file_location('ctt_cli_' + name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        _MODULES[name] = module
    return _MODULES[name]

def home():
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except ImportError:
        return Path(os.environ.get('HERMES_HOME', Path.home() / '.hermes'))

def payload(raw):
    if not raw: return {}
    value = json.loads(raw if raw.lstrip().startswith(('{','[')) else Path(raw).read_text(encoding='utf-8'))
    return value if isinstance(value, dict) else {}

def main():
    ap=argparse.ArgumentParser(description='CTT runtime task and progressive workflow CLI')
    ap.add_argument('action',choices=['begin','status','checkpoint','verify','step','close','route','decision','workflow'])
    ap.add_argument('--goal');ap.add_argument('--session',default='');ap.add_argument('--key',default='')
    ap.add_argument('--mission-id',default='');ap.add_argument('--payload');ap.add_argument('--step')
    ap.add_argument('--status',default='partial');ap.add_argument('--force-new',action='store_true')
    ap.add_argument('--signals',default='[]');ap.add_argument('--phase',default='gate')
    ap.add_argument('--options');ap.add_argument('--evidence');ap.add_argument('--question-id')
    ap.add_argument('--workflow-action',default='status',dest='workflow_action',help='menu|rank|inspect|select|compose|page|next|review|reflect|propose|activate')
    ap.add_argument('--gate-id');ap.add_argument('--choice-id');ap.add_argument('--rationale');ap.add_argument('--revision');ap.add_argument('--page-id');ap.add_argument('--next-page')
    ap.add_argument('--source-tool-call-ids',default='[]');ap.add_argument('--node-sequence',default='[]')
    ap.add_argument('--title');ap.add_argument('--target');ap.add_argument('--parent-gate');ap.add_argument('--new-nodes',default='[]')
    args=ap.parse_args()
    try:
        runtime=load('runtime',ROOT/'ctt_runtime.py');reg=runtime.Registry(home()/'plugin-data/ctt')
        helper=load('decision_call',ROOT/'skills/ctt/decisions/decision_call.py')
        if args.action=='begin':
            state=reg.ensure(args.session,args.goal,args.key,force_new=args.force_new)
            state=reg.record_intake(state['mission_id'],args.goal)
            state=reg.enable_pyramid(state['mission_id'])
        else:
            state=reg.resolve(session_id=args.session,mission_id=args.mission_id)
            if not state:raise ValueError('No matching runtime task')
            if args.action in ('checkpoint','verify'):
                kind='verification' if args.action=='verify' else 'state_update'
                state=reg.checkpoint(state['mission_id'],kind,payload(args.payload))
            elif args.action=='route':state=reg.route_task(state['mission_id'],json.loads(args.signals))
            elif args.action=='step':state=reg.mark_step(state['mission_id'],args.step)
            elif args.action=='close':state=reg.close_task(state['mission_id'],args.status)
            elif args.action=='decision':
                if args.phase in helper.PHASE_ORDER:
                    result=helper.decide(helper.phase_packet(args.phase,state),state_path=state['state_path'])
                else:
                    result=helper.choose_options(options=json.loads(args.options) if args.options else {},
                        evidence=json.loads(args.evidence) if args.evidence else {},phase=args.phase,
                        mission_id=state['mission_id'],question_id=args.question_id)
                receipt=result.get('receipt') or {}
                if receipt.get('request_id'):state=reg.append_decision(state['mission_id'],receipt)
                print(json.dumps({'ok':bool(result.get('ok')),'result':result,'state':state},ensure_ascii=False,indent=2))
                return 0 if result.get('ok') else 1
            elif args.action=='workflow':
                # Bundled CLI never reads a credential file; without an injected
                # public secret scope the helper fails cleanly and offline.
                service=load('workflow_service',ROOT/'ctt_workflow_service.py').WorkflowService(
                    ROOT,home()/'plugin-data/ctt',reg,helper)
                proposal_args = payload(args.payload)
                for key, value in {'title': args.title, 'target': args.target,
                                   'parent_gate': args.parent_gate}.items():
                    if value is not None:
                        proposal_args[key] = value
                if args.node_sequence != '[]':
                    proposal_args['node_sequence'] = json.loads(args.node_sequence)
                if args.new_nodes != '[]':
                    proposal_args['new_nodes'] = json.loads(args.new_nodes)
                operation={
                    'menu':lambda:service.menu(state,{}),
                    'rank':lambda:service.rank(state,{k:v for k,v in {'gate_id':args.gate_id}.items() if v}),
                    'inspect':lambda:service.inspect(state,{'choice_id':args.choice_id}),
                    'select':lambda:service.select(state,{k:v for k,v in {'gate_id':args.gate_id,'choice_id':args.choice_id,'rationale':args.rationale,'revision':args.revision}.items() if v}),
                    'compose':lambda:service.compose(state,{**proposal_args,'choice_id':args.choice_id}),
                    'page':lambda:service.page(state,{k:v for k,v in {'page_id':args.page_id}.items() if v}),
                    'next':lambda:service.next(state,{'page_id':args.page_id,'next_page':args.next_page,
                        'source_tool_call_ids':json.loads(args.source_tool_call_ids)}),
                    'review':lambda:service.review(state,payload(args.payload)),
                    'reflect':lambda:service.reflect(state,{}),
                    'propose':lambda:service.propose(state,proposal_args),
                    'activate':lambda:service.activate(state,payload(args.payload)),
                }.get(args.workflow_action)
                if operation is None:raise ValueError('Unknown workflow action: %s'%args.workflow_action)
                out={k:v for k,v in operation().items() if k!='state'}
                state=reg.get(state['mission_id'])
                print(json.dumps({'ok':True,'mission_id':state['mission_id'],**out},ensure_ascii=False,indent=2))
                return 0
        print(json.dumps({'ok':True,'state':state},ensure_ascii=False,indent=2));return 0
    except Exception as e:print(json.dumps({'ok':False,'error':str(e)[:600]},ensure_ascii=False));return 1

if __name__=='__main__':raise SystemExit(main())
