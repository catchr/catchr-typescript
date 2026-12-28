"""Stateful checks against the opt-in, disposable AnalyticsGateway fixture only."""
import csv
import io
import json
import os
from pathlib import Path
import secrets
import subprocess


def exercise(command, operations):
    if not __debug__:
        raise RuntimeError('Analytics verification requires Python assertions')
    client = Path.cwd().name
    cli = command[-1] == '--json'
    token = secrets.token_hex(5)
    visited = set()

    def call(name, *, status=200, identity='growth', mode='json', **data):
        key = 'local-analytics-' + identity
        env = dict(os.environ, CATCHR_API_KEY=key, CATCHR_BASE_URL='http://127.0.0.1:8000/v1',
                   CATCHR_SCENARIO=json.dumps(data))
        args = [*command, 'live_' + name]
        stdin = None
        if cli:
            route = 'query' if name == 'runQuery' else operations[name]['x-catchr-cli']['command']
            args = [command[0], *route.split()]
            if 'id' in data:
                args.append(data['id'])
            if 'body' in data:
                args.extend(['--body', '-'])
                stdin = json.dumps(data['body'])
            for header in ['idempotency_key', 'if_match']:
                if header in data:
                    args.extend(['--' + header.replace('_', '-'), data[header]])
            for param, value in data.get('params', {}).items():
                args.extend(['--' + param, str(value)])
            if mode != 'human':
                args.append('--' + mode)
        result = subprocess.run(args, text=True, input=stdin, env=env, capture_output=True, timeout=60)
        if key in result.stdout + result.stderr:
            raise RuntimeError(name + ' exposed the test credential')
        if status >= 400:
            if not result.returncode or str(status) not in result.stderr or result.stdout:
                raise RuntimeError(f'{name} expected HTTP {status}, got {result.stderr[:250]}')
            return
        if result.returncode:
            raise RuntimeError(f'{name} failed: {result.stderr[:250]}')
        visited.add(name)
        if mode == 'quiet':
            if result.stdout:
                raise RuntimeError(name + ' ignored --quiet')
            return
        return json.loads(result.stdout)

    sample = json.loads(Path('analytics.json').read_text())
    expected = json.loads(Path('analytics-response.json').read_text())
    template = sample['create']
    query = sample['query']
    platform = template['platform']
    context = {'platform': platform}
    formula = template['formula']
    ast = {'type': 'binary_op', 'op': 'multiply', 'left': {
        'type': 'aggregate', 'op': 'SUM', 'expression': {'type': 'field_ref', 'field_id': 'views_maps'}},
        'right': {'type': 'number_literal', 'value': 2}}
    values = (80 + 95 + 160 + 175) * 2  # Desktop and mobile Maps values in the two daily provider records.
    external = query['fields'][1]
    assert expected['application/json'] == [{'account/name': 'Test Account', external: values}]
    assert expected['text/csv'] == f'account/name,{external}\n"Test Account",{values}\n'
    base = {k: v for k, v in template.items() if k != 'formula'}
    preview = {**context, 'source_id': query['accounts'][0]['source_id'], 'account_id': query['accounts'][0]['id'],
               'start_date': query['start_date'], 'end_date': query['end_date']}
    for identity, status in [('invalid', 401), ('locked', 403)]:
        call('listCustomFields', params={'limit': 1}, identity=identity, status=status)

    def remove(identifier):
        record = call('getCustomField', id=identifier)
        if not record['is_archived']:
            record = call('archiveCustomField', id=identifier, body={'expected_revision': record['revision']})
        call('deleteCustomField', id=identifier, if_match='"%d"' % record['revision'])

    normalized = []
    # Each creation uses its own ID and key. Never look up or delete unrelated records.
    for index, expression in enumerate([{'formula': formula}, {'ast': ast}, None]):
        suffix = f'_{client}_{token}_{index}'
        field = base['field_id'] + suffix
        body = {**base, 'field_id': field, **expression} if expression else {
            'definition': dict(normalized[0], field_id=field)}
        created = call('createCustomField', body=body, idempotency_key=field)
        identifier = created['id']
        try:
            assert created['revision'] == 1 and created['is_native_data_studio'] is True
            assert created['external_field_id'] == external + suffix
            assert call('createCustomField', body=body, idempotency_key=field) == created
            assert call('getCustomField', id=identifier) == created
            call('getCustomField', id=identifier, identity='other', status=404)
            rows = call('listCustomFields', params={'search': base['name'], 'limit': 10})['items']
            assert any(row['id'] == identifier and row['is_native_data_studio'] for row in rows)
            normalized.append(dict(created['definition'], field_id=base['field_id']))
            assert normalized[-1] == normalized[0] and normalized[-1]['expressions'][0]['ast'] == ast
            assert call('getCustomFieldDependencies', id=identifier)['inputs'] == created['dependencies']
            request = dict(query, fields=[query['fields'][0], created['external_field_id']])
            rows = call('runQuery', body=request)
            assert rows == [{'account/name': 'Test Account', external + suffix: values}]
            assert call('runQuery', body=dict(request, format='csv')) == expected['text/csv'].replace(external, external + suffix)
            day = '_NORMALIZED_DATE_FIELD_DAY'
            column = created['external_field_id']
            daily = dict(request, fields=[day, column])
            days = [{day: '01', column: (80 + 160) * 2}, {day: '02', column: (95 + 175) * 2}]
            assert call('runQuery', body=daily) == days
            text = call('runQuery', body=dict(daily, format='csv'))
            assert list(csv.DictReader(io.StringIO(text))) == [{day: row[day], column: str(row[column])} for row in days]
            if expression:
                result = call('previewExpression', body={**preview, **body})
                assert result['rows'] == [{field: values}] and not result['sampled'] and result['is_native_data_studio']
            else:
                result = call('previewExpression', body={**body, 'context': {**context, 'account_id': preview['account_id'],
                              'source_id': preview['source_id']}, 'sample': {'start_date': preview['start_date'],
                              'end_date': preview['end_date'], 'limit': 5, 'group_by': [{'type': 'field_ref', 'field_id': 'account/name'}]}})
                assert result['rows'] == [{'account/name': 'Test Account', field: values}]
            if index == 0:
                dependent = call('createCustomField', idempotency_key=field+'dep', body={
                    **base, 'name': 'Half', 'field_id': field+'_dep', 'formula': '$custom.' + field + ' / 2'})
                try:
                    deps = call('getCustomFieldDependencies', id=identifier)
                    assert deps['deletion_blocked'] and deps['consumers'][0]['id'] == dependent['id']
                    linked = dependent['external_field_id']
                    assert call('runQuery', body=dict(request, fields=[linked])) == [{linked: values / 2}]
                finally:
                    remove(dependent['id'])
                assert not call('getCustomFieldDependencies', id=identifier)['deletion_blocked']
            update = dict(body, expected_revision=1)
            if expression:
                update['name'] = 'Renamed views'
            else:
                update['definition'] = dict(body['definition'], name='Renamed views')
            call('updateCustomField', id=identifier, body=update, identity='other', status=404)
            edited = call('updateCustomField', id=identifier, body=update)
            assert edited['revision'] == 2 and edited['external_field_id'] == external + suffix
            assert call('runQuery', body=request) == rows
            call('updateCustomField', id=identifier, body=update, status=409)
            archived = call('archiveCustomField', id=identifier, body={'expected_revision': 2})
            assert archived['is_archived']
            call('deleteCustomField', id=identifier, if_match='"2"', status=412)
            restored = call('unarchiveCustomField', id=identifier, body={'expected_revision': 3})
            assert restored['revision'] == 4 and not restored['is_archived']
        finally:
            remove(identifier)
        call('getCustomField', id=identifier, status=404)

    functions = call('listCustomFieldFunctions')
    assert functions['items']
    if cli:
        assert call('listCustomFieldFunctions', mode='human') == functions
        call('listCustomFieldFunctions', mode='quiet')
    parsed = call('parseExpression', body={'context': context, 'formula': formula})
    assert parsed['ast'] == ast
    assert call('formatExpression', body={'context': context, 'ast': ast})['formula'] == formula
    for expression in [template, {**base, 'ast': ast}, {'context': context, 'definition': normalized[0]}]:
        check = call('validateExpression', body=expression)
        assert check['valid'] and check['is_native_data_studio']
    invalid = dict(template, formula='SUM(views_maps)')
    assert not call('validateExpression', body=invalid)['valid']
    call('createCustomField', body=invalid, idempotency_key=token, status=422)
    call('createCustomField', body=dict(template, ast=ast), idempotency_key=token+'both', status=422)
    call('previewExpression', body={**template, **preview}, identity='other', status=404)
    assert visited == set(operations) | {'runQuery'}
    print('PASS', client, 'analytics lifecycle via Kong', flush=True)
