"""Cross-provider application fixture. Software actions only write test records."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

spec=importlib.util.spec_from_file_location('backend',Path(__file__).parents[1]/'backend/app_store_backend.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
r=json.loads(sys.stdin.readline());root=Path(os.environ['APP_STORE_SEARCH_FIXTURE_DIR'])
base=dict(name='Example Browser',summary='Browse the web',desktop_app=True,icon='application-x-executable',installed=False)
records=[dict(base,source='flatpak',id='org.example.Browser',scope=scope,remote='flathub',branch='stable',arch='x86_64') for scope in ('system','user')]
records += [dict(base,source='deb',id='example-browser',app_id='org.example.Browser.desktop',scope='system'),
            dict(base,source='snap',id='example-browser',scope='system',channel='stable',installed=True),
            dict(base,source='appimage',id='a'*64,name='Example_Browser',scope='catalog',catalog=True),
            dict(base,source='flatpak',id='org.example.Other',scope='system',remote='flathub',branch='stable',arch='x86_64',name='Other App')]
removal = os.environ.get('APP_STORE_REMOVAL_FIXTURE')
if removal:
    records = [dict(records[1], installed=True)]
if os.environ.get('APP_STORE_SETTINGS_FIXTURE'):
    for item in records:item['installed']=False
indexed = os.environ.get('APP_STORE_INDEX_FIXTURE')

def wait_for(name):
    for _ in range(200):
        if (root / name).exists():
            return
        time.sleep(.025)
    raise RuntimeError('Timeout waiting for ' + name)

if r['op']=='discover':
    result = dict(items=[], warnings=[])
    if indexed:
        assert r.get('progressive')
        card = dict(feature_name='Example Browser', query='example', source='deb',
                    summary='Cached summary', icon='application-x-executable')
        print(json.dumps(dict(event='discover_progress', items=[card])), flush=True)
        wait_for('refresh-card')
        result['items'] = [dict(card, summary='Fresh summary')]
elif r['op']=='list':
    if indexed:
        assert r.get('progressive')
        items, _ = b.group_search_results(records)
        previews = b.pending_previews(records, {'deb', 'flatpak'}, [])
        print(json.dumps(dict(event='search_progress', completed=0, providers=4,
                              result=dict(items=[], previews=previews, warnings=[]))), flush=True)
        wait_for('refresh-search')
    if os.environ.get('APP_STORE_DUPLICATE_FIXTURE') and r.get('progressive'):
        items,total=b.group_search_results(records)
        snapshot=dict(items=items,warnings=[],total=total)
        for completed in (1,2):
            print(json.dumps(dict(
                event='search_progress',
                completed=completed,
                providers=4,
                result=snapshot,
            )),flush=True)
            time.sleep(.5)
        (root/'duplicate-complete').write_text('complete')
    if os.environ.get('APP_STORE_PROGRESSIVE_FIXTURE') and r.get('progressive'):
        items,total=b.group_search_results(records[:1]+records[-1:])
        print(json.dumps(dict(
            event='search_progress',
            completed=1,
            providers=4,
            result=dict(items=items,warnings=[],total=total)
        )),flush=True)
        time.sleep(3)
    items,total=b.group_search_results(records);result=dict(items=items,warnings=[],total=total)
elif r['op']=='details':
    if indexed:
        (root / 'detail-called').write_text(r['target']['id'])
    if os.environ.get('APP_STORE_DUPLICATE_FIXTURE'):
        with (root/'detail-requests.log').open('a') as log:
            print(r['target']['id'],file=log,flush=True)
        time.sleep(2)
    item=dict(r['target'])
    if item['source']=='flatpak':time.sleep(.25)
    item.update(details_loaded=True,publisher=item['source']+' Publisher',description='Source-specific details',version='2.0',can_open=item['installed'],screenshots=[])
    result=dict(item=item,warnings=[])
elif r['op']=='launch':
    assert r['target']['source']=='snap' and r['target']['id']=='example-browser'
    (root/'launch.json').write_text(json.dumps(r['target']));result=dict(message='Launch requested.')
elif removal and r['op'] == 'plan':
    assert r['action'] == 'remove' and r['target']['source'] == 'flatpak'
    user_data_shared = (root / 'removed.json').exists()
    unused = [dict(id='runtime/org.example.Platform/x86_64/1', size=100*1024**2)]
    options = dict(data_blocked='Another branch uses your data.' if user_data_shared else '',
                   data_size=2*1024**2, unused=[] if user_data_shared else unused)
    result = dict(plan=dict(target=r['target'], action='remove', note='Remove this installation from your account.',
                            changes=[dict(id='app/org.example.Browser/x86_64/stable', size=1024**2)],
                            flatpak_removal=options, fingerprint='a'*64))
elif removal and r['op'] == 'apply':
    assert r['flatpak_options'] == dict(delete_data=True, remove_unused=False)
    (root / 'removed.json').write_text(json.dumps(r))
    result = dict(message='Application removed.')
elif r['op']=='plan':
    assert r['target']['source']=='deb' and r['target']['id']=='example-browser' and r['action']=='install'
    (root/'plan.json').write_text(json.dumps(r['target']))
    result=dict(plan=dict(target=r['target'],action='install',fingerprint='a'*64,changes=[dict(info='install',id='example-browser;2;amd64;repo',summary='Example')],note='Private fixture review'))
elif r['op']=='apply':raise RuntimeError('Fixture packages must never be installed.')
else:raise RuntimeError('Unsupported private fixture operation')
print(json.dumps(dict(event='result',ok=True,**result)))
