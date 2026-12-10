"""Synthetic on-disk graph for runtime-only checkpoint invariants."""
import json
from pathlib import Path
import shutil


def two_page_catalog(bundle, source):
    bundle = Path(bundle)
    bundle.mkdir(parents=True)
    shutil.copy2(Path(source)/'ctt_workflows.py', bundle/'ctt_workflows.py')
    (bundle/'scripts').mkdir(exist_ok=True)
    shutil.copy2(Path(source)/'scripts/privacy_scan.py', bundle/'scripts/privacy_scan.py')
    values = {
        'workflows/registry.json': {},
        'nodes/contract/node.json': {'node_id':'contract','title':'Contract','source':[]},
        'nodes/build/node.json': {'node_id':'build','title':'Build','source':[]},
        'workflows/gates/root.json': {'gate_id':'root','choices':[
            {'kind':'workflow','id':'general','title':'General'}]},
        'workflows/general/workflow.json': {'workflow_id':'general','title':'General',
            'tiers':['standard','controlled'],'risk':'local','start':'01-contract'},
        'workflows/general/01-contract.json': {'page_id':'01-contract','node_id':'contract','next':['02-build']},
        'workflows/general/02-build.json': {'page_id':'02-build','node_id':'build','next':[]},
    }
    for name,value in values.items():
        p = bundle/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value),encoding='utf-8')
    for node in ('contract','build'):
        (bundle/'nodes'/node/'guide.md').write_text('Perform this local work.\n',encoding='utf-8')
    return bundle


def real_choice(registry, mission_id, catalog, gate_id, choice_id, request_id):
    state = registry.get(mission_id)
    tier = state['workflow'].get('tier','standard')
    menu = catalog.menu(gate_id,tier)
    choice = catalog.choose(gate_id,choice_id,tier)
    registry.append_decision(mission_id, {
        'request_id':request_id,'step':'workflow_gate','status':'succeeded',
        'actual_model':'fixture-live-shaped','inference_succeeded':True,'decision_valid':True,
        'test_mode':False,'input_fingerprint':'a'*64,
        **menu_fields(catalog.choice_options(menu)),
        'feature_contract': {'intake_revision':state['workflow'].get('intake_revision',0),
            'revision':menu['revision'],'menu_revision':menu['fingerprint']},
        'result':{'decision':choice_id,'needs_review':False}})
    return registry.checkpoint(mission_id,'workflow_choice',{
        'gate_id':gate_id,'choice_id':choice_id,'kind':choice['kind'],'tier':tier,
        'intake_revision':state['workflow'].get('intake_revision',0),
        'menu_fingerprint':'a'*64,'catalog_menu_fingerprint':menu['fingerprint'],
        'revision':choice['revision'],'first_page':choice.get('page_id',''),
        'workflow_id':choice.get('workflow_id',''),'content_hash':choice.get('content_hash',''),
        'request_id':request_id})


def finish_graph(registry, mission_id, catalog, session_id):
    state = registry.get(mission_id)
    while state['pyramid']['current_page'] is not None:
        page = catalog.page(state['pyramid']['selection']['workflow_id'],state['pyramid']['current_page'])
        registry.checkpoint(mission_id,'workflow_page_read',{'page_id':page['page_id'],'node_id':page['node_id']})
        source = 'finish-' + page['page_id']
        registry.record_tool(session_id,'','terminal',{}, {'exit_code':0},source)
        state = registry.checkpoint(mission_id,'workflow_advance',{
            'page_id':page['page_id'],'node_id':page['node_id'],
            'next_page':page['next'][0] if page['next'] else None,
            'source_tool_call_ids':[source]})
    return state


def fit_features(registry, mission_id):
    state = registry.get(mission_id)
    selection = state['pyramid']['selection']
    return {'intake_revision':state['workflow'].get('intake_revision',0),
            'workflow_id':selection['workflow_id'], 'revision':selection['revision'],
            'verification_fingerprint':registry.verification_fingerprint(state),
            'workflow_completion_fingerprint':registry.workflow_completion_fingerprint(state)}



def menu_fields(options):
    """Synthetic receipt's exact public criteria; never a live inference."""
    import hashlib
    return {'option_ids':sorted(options), 'option_criteria':options,
            'criteria_fingerprint':hashlib.sha256(json.dumps(options,
                sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest()}


def fit_menu(registry):
    return menu_fields(registry._catalog().fit_options())
