"""Build the package, then verify native and Unified calls and authentication."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, parse_qs, unquote
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
KEY = 'local-smoke-identity'
EXPECTED = {'organization': {'id': '1', 'name': 'Acme Agency'}}


USAGE = json.loads((ROOT / 'usage.json').read_text())
RESPONSES = {'/v1/me': EXPECTED, '/v1/usage': USAGE}


INVENTORY = json.loads((ROOT / 'inventory.json').read_text())
RESPONSES.update({'/v1' + path: body for path, body in INVENTORY.items()})

FB = {'platform': 'facebook-ads', 'name': 'Facebook Ads', 'category': 'ads',
      'description': 'Campaign performance', 'logo_url': None, 'capabilities': ['source', 'actions']}
OPTION = {'id': 'attribution_window', 'name': 'Attribution', 'type': 'string', 'multiple': True,
          'default': ['1d_click'], 'required': False, 'description': None,
          'values': [{'value': '1d_click', 'label': '1 day click', 'exclusive': False}]}
FLAG = {**OPTION, 'id': 'use_account_attribution_setting', 'type': 'boolean', 'default': False, 'multiple': False, 'values': None}
LIMIT = {**OPTION, 'id': 'result_limit', 'type': 'integer', 'default': 1000, 'multiple': False,
         'values': [{'value': n, 'label': str(n), 'exclusive': False} for n in (100, 1000)]}
FIELD = {'id': 'clicks', 'name': 'Clicks', 'description': None, 'kind': 'metric',
         'type': 'number', 'group': None, 'unit': None, 'origin': 'native'}
ACTION_PARAMETER = {**OPTION, 'id': 'campaign_id', 'name': 'Campaign ID', 'multiple': False,
                    'default': None, 'required': True, 'values': None}
ACTION_SCHEMA = {
    'type': 'object',
    'properties': {'parameters': {
        'type': 'object', 'properties': {'campaign_id': {'type': 'string'}},
        'required': ['campaign_id'], 'additionalProperties': False,
    }},
    'required': ['parameters'], 'additionalProperties': False,
}
ACTION = {
    'id': 'ads.campaign.pause', 'name': 'Pause campaign',
    'description': 'Pause one campaign.', 'parameters': [ACTION_PARAMETER],
    'platform': 'facebook-ads', 'version': 1, 'kind': 'common',
    'path': '/v1/actions/ads/campaign/pause', 'command': 'ads campaign pause',
    'capabilities': {'writes': True, 'preview': True},
    'input_schema': ACTION_SCHEMA,
    'result_schema': {'type': 'object', 'additionalProperties': True},
}
BASE = '/v1/connectors'
FB_PATH = BASE + '/facebook-ads'
REPORT = BASE + '/amazon-ads/source/fields'
SOURCE = BASE + '/shopify/source/fields'
CONTEXT = {'source_id': ['123'], 'account_id': ['456']}
RESPONSES.update({
    SOURCE: {'platform': 'shopify', 'fields': [FIELD], 'options': [],
             'pagination': {'limit': 25, 'total': 1, 'next_cursor': None}},
    SOURCE+'/clicks': {'platform': 'shopify', 'field': FIELD},
    BASE: {'connectors': [FB]},
    FB_PATH: {**FB, 'capabilities': {'source': {'authentication': 'oauth2', 'supports_unified': True,
              'supports_dynamic_fields': True, 'options': [OPTION, FLAG]}, 'destination': None,
              'actions': {'authentication': 'oauth2', 'operations': [ACTION]}}},
    FB_PATH+'/actions': {'platform': 'facebook-ads', 'operations': [ACTION]},
    BASE+'/ahrefs/source/fields': {'platform': 'ahrefs', 'fields': [FIELD], 'options': [LIMIT],
                                   'pagination': {'limit': 25, 'total': 1, 'next_cursor': None}},
    REPORT: {'platform': 'amazon-ads', 'fields': [FIELD], 'options': [{**OPTION, 'id': 'report', 'multiple': False, 'default': 'SPONSORED_PRODUCTS', 'values': None}],
                               'pagination': {'limit': 2, 'total': 1, 'next_cursor': None}},
    BASE+'/shopify/source/fields/customer/city': {'platform': 'shopify', 'field': {
        **FIELD, 'id': 'customer/city', 'name': 'Customer city', 'kind': 'dimension', 'type': 'text'}},
    BASE+'/big-query/destination': {'platform': 'big-query', 'destination': {'authentication': 'service_account', 'options': []}},
    FB_PATH+'/source/fields': {'platform': 'facebook-ads', 'fields': [FIELD], 'options': [OPTION, FLAG],
                               'pagination': {'limit': 25, 'total': 1, 'next_cursor': None}},
})


QUERY = json.loads((ROOT / 'query.json').read_text())
QUERY_ROWS = [{'campaign_name': 'Paris, France', 'clicks': 12}]
QUERY_CSV = 'campaign_name,clicks\n"Paris, France",12\n'
UNIFIED_QUERY = json.loads((ROOT / 'unified-query.json').read_text())
UNIFIED_SELECTION = json.loads((ROOT / 'unified-fields.json').read_text())
UNIFIED_ROWS = [{'cost_per_click': 1.5}]
UNIFIED_CSV = 'cost_per_click\n1.5\n'
UNIFIED_FIELDS = {
    'category': 'ads',
    'fields': [
        {'id': 'platform', 'kind': 'dimension', 'type': 'text', 'aggregation': None},
        {'id': 'clicks', 'kind': 'metric', 'type': 'number', 'aggregation': 'sum'},
        {'id': 'cost_per_click', 'kind': 'metric', 'type': 'number', 'aggregation': 'ratio_of_sums'},
    ],
}
ACTIONS = json.loads((ROOT / 'actions.json').read_text())
ACTIONS_BY_PATH = {item['path']: item for item in ACTIONS}
ACTIONS_BY_OPERATION = {item['operation_id']: item for item in ACTIONS}


FIELDS = {}
for path, operations in json.loads((ROOT / 'openapi.json').read_text())['paths'].items():
    if path.startswith('/analytics/custom-fields'):
        for method, operation in operations.items():
            FIELDS[method.upper(), '/v1' + path.replace('{id}', 'cf_123')] = operation
FIELD_CASES = {op['operationId']: op for op in FIELDS.values()}


def success(op):
    return next((int(code), response.get('content', {}).get('application/json', {}).get('example'))
                for code, response in op['responses'].items() if code.startswith('2'))


class Fixture(BaseHTTPRequestHandler):
    requests = 0

    def field(self):
        path = urlsplit(self.path)
        op = FIELDS.get((self.command, path.path))
        if not op:
            return self.send_error(404)
        if self.headers.get('Authorization') != 'Bearer ' + KEY:
            return self.send_error(401)
        query = {}
        for param in op.get('parameters', []):
            if param['in'] == 'header' and self.headers.get(param['name']) != param['example']:
                return self.send_error(400)
            if param['in'] == 'query' and 'example' in param:
                query[param['name']] = [str(param['example'])]
        if query != parse_qs(path.query):
            return self.send_error(400)
        if 'requestBody' in op:
            media = op['requestBody']['content']['application/json']
            expected = [media['example']] if 'example' in media else [e['value'] for e in media['examples'].values()]
            if self.headers.get_content_type() != 'application/json' or json.loads(self.rfile.read(int(self.headers['Content-Length']))) not in expected:
                return self.send_error(422)
        status, example = success(op)
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        if status != 204:
            self.wfile.write(json.dumps(example).encode())

    do_PUT = do_DELETE = field

    def do_POST(self):
        Fixture.requests += 1
        if self.path.startswith('/v1/analytics/custom-fields'):
            return self.field()
        path = urlsplit(self.path)
        if self.headers.get_content_type() != 'application/json':
            return self.send_error(400)
        if self.headers.get('Authorization') != 'Bearer ' + KEY:
            return self.send_error(401)
        try:
            body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        except (json.JSONDecodeError, KeyError, ValueError):
            return self.send_error(400)
        if not isinstance(body, dict):
            return self.send_error(400)
        action = ACTIONS_BY_PATH.get(path.path)
        if action is not None:
            if body != action['request'] or parse_qs(path.query) != action['query']:
                return self.send_error(400)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(action['response']).encode())
            return
        if path.path not in ('/v1/analytics/query', '/v1/unified/query', '/v1/unified/fields'):
            return self.send_error(400)
        if path.path == '/v1/unified/fields':
            if body != UNIFIED_SELECTION:
                return self.send_error(400)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'private, no-store')
            self.end_headers()
            self.wfile.write(json.dumps(UNIFIED_FIELDS).encode())
            return
        fmt = body.get('format', 'json')
        for name, default in [('offset_time', 1), ('include_current_date', False)]:
            if name in body and body[name] == default:
                del body[name]
        unified = self.path == '/v1/unified/query'
        if unified and body.get('filters') == []:
            del body['filters']
        expected = UNIFIED_QUERY if unified else QUERY
        if fmt not in ('json', 'csv') or {**body, 'format': fmt} != {**expected, 'format': fmt}:
            return self.send_error(400)
        self.send_response(200)
        self.send_header('Content-Type', 'text/csv; charset=UTF-8' if fmt == 'csv' else 'application/json')
        self.send_header('Cache-Control', 'private, no-store')
        self.end_headers()
        rows, csv = (UNIFIED_ROWS, UNIFIED_CSV) if unified else (QUERY_ROWS, QUERY_CSV)
        self.wfile.write((csv if fmt == 'csv' else json.dumps(rows)).encode())

    def do_GET(self):
        Fixture.requests += 1
        if self.path.startswith('/v1/analytics/custom-fields'):
            return self.field()
        # Match the gateway: a problem-only Accept header cannot serve a JSON list.
        accepts = {part.split(';')[0].strip() for part in self.headers.get('Accept', '*/*').split(',')}
        if not accepts.intersection({'*/*', 'application/*', 'application/json'}):
            return self.send_error(406)
        path = urlsplit(self.path)
        route = unquote(path.path)
        if route not in RESPONSES:
            self.send_error(404)
            return
        expected = {'/v1/accounts': {'platform': ['facebook-ads'], 'scope': ['available']},
                    '/v1/sources': {'include': ['accounts']}, '/v1/sources/1': {'include': ['accounts']},
                    '/v1/sources/1/accounts': {'scope': ['inactive']},
                    '/v1/destinations': {'platform': ['big-query']},
                    SOURCE: CONTEXT, SOURCE+'/clicks': CONTEXT,
                    BASE: {'category': ['ads'], 'capability': ['source']},
                    BASE+'/ahrefs/source/fields': {'options[result_limit]': ['100']},
                    REPORT: {'kind': ['metric'], 'limit': ['2'], 'options[report]': ['SPONSORED_PRODUCTS']},
                    FB_PATH+'/source/fields': {'options[attribution_window][0]': ['1d_click'],
                                               'options[attribution_window][1]': ['1d_view'],
                                               'options[use_account_attribution_setting]': ['false']}}
        params = parse_qs(path.query)
        if params.get('options[use_account_attribution_setting]') == ['0']:
            params['options[use_account_attribution_setting]'] = ['false']
        if params != expected.get(route, {}):
            self.send_error(400)
            return
        self.respond(route)

    def respond(self, path):
        authorized = self.headers.get('Authorization') == 'Bearer ' + KEY
        self.send_response(200 if authorized else 401)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(RESPONSES[path] if authorized else {'message': 'Invalid company credentials.'}).encode())


def run(*args):
    subprocess.run(args, check=True)


def build():
    if Path('package.json').exists():
        run('npm', 'ci', '--ignore-scripts')
        run('npm', 'run', 'build')
        return ['node', 'me.cjs']
    if Path('composer.json').exists():
        run('composer', 'install', '--no-plugins', '--no-scripts', '--no-interaction')
        return ['php', 'me.php']
    if Path('pyproject.toml').exists():
        run(sys.executable, '-m', 'venv', '.venv')
        run('.venv/bin/python', '-m', 'pip', 'install', '.')
        return ['.venv/bin/python', '-I', 'me.py']
    run('cargo', 'fmt', '--check')
    run('cargo', 'clippy', '--locked', '--all-targets', '--all-features', '--', '-D', 'warnings')
    run('cargo', 'test', '--locked')
    run('cargo', 'doc', '--locked', '--no-deps')
    if Path('sdk').exists():
        run('cargo', 'build', '--locked')
        return [str(Path(os.getenv('CARGO_TARGET_DIR', 'target')).resolve()/'debug/catchr'), 'me', '--json']
    return ['cargo', 'run', '--quiet', '--locked', '--example', 'me']


def test(command, url, *, fixture=False):
    def call(args, key=KEY, *, body=None, stdin=None):
        if body is not None and stdin is not None:
            raise ValueError('Pass either body or stdin, not both')
        result = subprocess.run(args, input=stdin if stdin is not None else body,
                                capture_output=True, text=True, timeout=120,
                                env=dict(os.environ, CATCHR_API_KEY=key, CATCHR_BASE_URL=url))
        if key in result.stdout + result.stderr:
            raise RuntimeError('Client exposed its API key')
        return result

    if fixture:
        # Use the installed package and the freshly built CLI, never a global binary.
        example = ['node', 'examples/campaigns.cjs']
        if example[0] == 'python':
            example[0] = command[0]
        env = dict(os.environ, CATCHR_API_KEY=KEY, CATCHR_BASE_URL=url)
        if example[0] == 'sh':
            env['PATH'] = str(Path(command[0]).parent) + os.pathsep + env['PATH']
        result = subprocess.run(example, capture_output=True, text=True, timeout=120, env=env)
        if result.returncode or KEY in result.stdout + result.stderr or json.loads(result.stdout) != QUERY_ROWS:
            raise RuntimeError('Campaign example failed or exposed the fixture key')

    ok = call(command)
    if ok.returncode or json.loads(ok.stdout) != EXPECTED:
        raise RuntimeError(ok.stderr or 'Unexpected response')
    denied = call(command, 'invalid-test-key')
    if not denied.returncode or '401' not in denied.stderr or denied.stdout:
        raise RuntimeError(f'Expected 401 on stderr, got {denied.stderr}')
    cli = command[-1] == '--json'
    if cli:
        requests = Fixture.requests
        platform_help = call([command[0], 'ads', 'ad', 'create', '--platform', 'google-ads', '--help'])
        required = [
            'Required keys: name, campaign, ad_group, budget, creative.',
            'Required keys: advertising_channel_type, contains_eu_political_advertising, ad_format, '
            'keywords, additional_headlines, additional_descriptions.',
            '--advertising-channel-type', '--contains-eu-political-advertising', '--ad-format',
        ]
        forbidden = ['--budget-level', '--billing-event', '--page-id', '--image-hash']
        if (platform_help.returncode or platform_help.stderr or Fixture.requests != requests
                or not all(item in platform_help.stdout for item in required)
                or any(item in platform_help.stdout for item in forbidden)):
            raise RuntimeError('Invalid or online platform-specific action help')
        if fixture:
            pause = ACTIONS_BY_OPERATION['pauseAdsCampaign']
            path = pause['path']
            targets = [
                {'platform': 'google-ads', 'source_id': '1', 'account_id': '456789'},
                {'platform': 'facebook-ads', 'source_id': '2', 'account_id': 'act_111',
                 'parameters': {'campaign_id': '987'}},
            ]
            body = {'parameters': {'campaign_id': '42'}, 'targets': targets}
            response = {**pause['response'], 'targets': [
                {**{k: t[k] for k in ('platform', 'source_id', 'account_id')}, 'status': 'pending'}
                for t in targets
            ]}
            argv = [command[0], 'ads', 'campaign', 'pause', '--stage', '--body', '-', '--json']
            ACTIONS_BY_PATH[path] = {**pause, 'request': body, 'response': response}
            try:
                preview = call(argv, stdin=json.dumps(body))
                if preview.returncode or json.loads(preview.stdout) != response:
                    raise RuntimeError('Invalid multi-account CLI preview')
                requests = Fixture.requests
                targets[1]['platform_options'] = {'invalid': True}
                if not call(argv, stdin=json.dumps(body)).returncode or Fixture.requests != requests:
                    raise RuntimeError('CLI silently dropped a target option')
            finally:
                ACTIONS_BY_PATH[path] = pause
        human = call(command[:-1])
        quiet = call(command[:-1]+['--quiet'])
        if human.returncode or 'Acme Agency' not in human.stdout or quiet.returncode or quiet.stdout:
            raise RuntimeError('Invalid CLI display')
    usage = [command[0], 'usage', '--json'] if cli else [*command, 'usage']
    result = call(usage)
    if result.returncode:
        raise RuntimeError(result.stderr)
    data = json.loads(result.stdout)
    if not {'period_start', 'as_of', 'summary', 'accounts', 'platforms'} <= data.keys():
        raise RuntimeError('Missing usage fields')
    if fixture and data != USAGE:
        raise RuntimeError('Unexpected usage fixture response')
    for dimension in ('platforms', 'accounts'):
        quota = data['summary'][dimension]
        if 'limit' not in quota or quota['used'] != len(data[dimension]):
            raise RuntimeError('Invalid usage summary')
    denied = call(usage, 'invalid-test-key')
    if not denied.returncode or '401' not in denied.stderr or denied.stdout:
        raise RuntimeError('Expected usage to reject an invalid key')
    if cli:
        human = call(usage[:-1])
        quiet = call(usage[:-1]+['--quiet'])
        if human.returncode or 'Platforms' not in human.stdout or 'Accounts' not in human.stdout or quiet.returncode or quiet.stdout:
            raise RuntimeError('Invalid usage CLI display')
        if fixture and ('Unlimited' not in human.stdout or 'Search' not in human.stdout):
            raise RuntimeError('Missing usage details')
    for name, args in json.loads(Path('examples.json').read_text()).items():
        if not fixture and (name in ('sourceFields', 'sourceField') or name in ACTIONS_BY_OPERATION):
            continue  # Synthetic accounts and stages belong only to the local fixture.
        op_id = name.split('_', 1)[0]
        stdin = None
        if cli and op_id in FIELD_CASES and '--body' in args:
            index = args.index('--body') + 1
            stdin, args[index] = args[index], '-'
        result = call([command[0], *args, '--json'] if cli else [*command, name], body=stdin)
        if op_id in FIELD_CASES:
            if fixture:
                if result.returncode or json.loads(result.stdout) != success(FIELD_CASES[op_id])[1]:
                    raise RuntimeError(name + ' unexpected response ' + result.stderr)
            elif not result.returncode or '403' not in result.stderr:
                raise RuntimeError(name + ' expected a plan denial for the smoke company')
            continue
        if name == 'getConnectorAction':
            if not result.returncode or '404' not in result.stderr:
                raise RuntimeError(f'{name} expected 404, got {result.stderr}')
            continue
        if result.returncode:
            raise RuntimeError(name + ' ' + result.stderr)
        payload = json.loads(result.stdout)
        if name in ACTIONS_BY_OPERATION:
            action = ACTIONS_BY_OPERATION[name]
            if payload != action['response']:
                raise RuntimeError(f'{name} returned unexpected action data')
            denied = call([command[0], *args] if cli else [*command, name], 'invalid-test-key')
            if not denied.returncode or '401' not in denied.stderr or denied.stdout:
                raise RuntimeError(f'{name} expected HTTP 401')
            continue
        if name in ('query_json', 'query_csv', 'unified_query_json', 'unified_query_csv'):
            unified = name.startswith('unified_')
            csv = name.endswith('_csv')
            expected = (UNIFIED_CSV if csv else UNIFIED_ROWS) if unified else (QUERY_CSV if csv else QUERY_ROWS)
            if payload != expected:
                raise RuntimeError(f'{name} returned unexpected data')
            denied = call([command[0], *args] if cli else [*command, name], 'invalid-test-key')
            if not denied.returncode or '401' not in denied.stderr or denied.stdout:
                raise RuntimeError(f'{name} expected HTTP 401')
            if cli:
                raw = call([command[0], *args])
                quiet = call([command[0], *args, '--quiet'])
                if raw.returncode or quiet.returncode or quiet.stdout or (raw.stdout if csv else json.loads(raw.stdout)) != expected:
                    raise RuntimeError(f'{name} invalid CLI output')
                if unified:
                    stdin = list(args)
                    stdin[stdin.index('--body') + 1] = '-'
                    body = {**UNIFIED_QUERY, 'format': 'csv' if csv else 'json'}
                    piped = call([command[0], *stdin, '--json'], body=json.dumps(body))
                    if piped.returncode or json.loads(piped.stdout) != expected:
                        raise RuntimeError(f'{name} invalid CLI standard input')
            continue
        if name == 'unified_fields':
            fields = {field['id']: field for field in payload['fields']}
            if payload['category'] != 'ads':
                raise RuntimeError('Unexpected unified category')
            for expected in UNIFIED_FIELDS['fields']:
                field = fields.get(expected['id'], {})
                if any(field.get(key) != value for key, value in expected.items()):
                    raise RuntimeError('Unexpected unified field metadata for ' + expected['id'])
            denied = call([command[0], *args] if cli else [*command, name], 'invalid-test-key')
            if not denied.returncode or '401' not in denied.stderr or denied.stdout:
                raise RuntimeError('Unified fields expected HTTP 401')
            if cli:
                human = call([command[0], *args])
                quiet = call([command[0], *args, '--quiet'])
                stdin = list(args)
                stdin[stdin.index('--body') + 1] = '-'
                piped = call([command[0], *stdin, '--json'], body=json.dumps(UNIFIED_SELECTION))
                if human.returncode or not human.stdout or quiet.returncode or quiet.stdout or piped.returncode or json.loads(piped.stdout) != payload:
                    raise RuntimeError('Invalid unified fields CLI display or standard input')
            continue
        if name in ('fieldOptions', 'integerOption'):
            options = {o['id']: o for o in payload['options']}
            if name == 'fieldOptions':
                window = options['attribution_window']
                flag = options['use_account_attribution_setting']
                if window['type'] != 'string' or not window['multiple'] or flag['type'] != 'boolean' or flag['default'] is not False:
                    raise RuntimeError('Invalid string list or boolean metadata')
            else:
                limit = options['result_limit']
                if limit['type'] != 'integer' or limit['default'] != 1000 or [c['value'] for c in limit['values']] != [100, 1000]:
                    raise RuntimeError('Invalid integer metadata')
        valid = {
            'listAccounts': lambda d: [a['active'] for a in d['accounts']] == [True, False] and d['pagination']['total'] == 2,
            'getAccount': lambda d: d['id'] == 'act_111' and d['sources'] == [{'id': '1', 'active': True}],
            'listSources': lambda d: d['sources'][0]['accounts_count'] == {'available': 2, 'active': 1},
            'getSource': lambda d: [a['id'] for a in d['accounts']] == ['act_111'],
            'listSourceAccounts': lambda d: d['accounts'][0]['sources'] == [{'id': '1', 'active': False}],
            'listDestinations': lambda d: d['destinations'][0]['platform'] == 'big-query',
            'getDestination': lambda d: d['settings'] == {'project_id': 'example', 'dataset_id': 'ads'},
            'listConnectors': lambda d: all(c['category'] == 'ads' for c in d['connectors']) and any(c['platform'] == 'facebook-ads' for c in d['connectors']),
            'getConnector': lambda d: d['capabilities']['source']['authentication'] == 'oauth2' and len(d['capabilities']['source']['options']) > 0,
            'sourceFields': lambda d: d['fields'][0]['id'] == 'clicks',
            'sourceField': lambda d: d['field']['id'] == 'clicks',
            'getConnectorField': lambda d: d['field']['id'] == 'customer/city',
            'listConnectorFields': lambda d: d['platform'] == 'amazon-ads' and d['options'][0]['id'] == 'report' and d['pagination']['limit'] == 2 and d['fields'][0]['kind'] == 'metric',
            'integerOption': lambda d: d['platform'] == 'ahrefs',
            'fieldOptions': lambda d: d['platform'] == 'facebook-ads' and bool(d['options']),
            'getConnectorDestination': lambda d: d['destination']['authentication'] == 'service_account',
            'listConnectorActions': lambda d: any(
                item['id'] == 'ads.campaign.pause'
                and item['input_schema']['properties']['parameters']['required'] == ['campaign_id']
                and (not fixture or item['input_schema'] == ACTION_SCHEMA)
                for item in d['operations']),
        }
        if cli and args[0] in ('sources', 'accounts', 'destinations'):
            human = call([command[0], *args])
            quiet = call([command[0], *args, '--quiet'])
            if human.returncode or not human.stdout or quiet.returncode or quiet.stdout:
                raise RuntimeError('Invalid CLI display for ' + name)
        if not valid[name](payload):
            raise RuntimeError('Unexpected response for ' + name)
    print('PASS', ROOT.name, url, flush=True)


if __name__ == '__main__':
    command = build()
    with HTTPServer(('127.0.0.1', 0), Fixture) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        test(command, f'http://127.0.0.1:{server.server_port}/v1', fixture=True)
        server.shutdown()
    if '--kong' in sys.argv:
        test(command, os.getenv('CATCHR_KONG_BASE_URL', 'http://127.0.0.1:8000/v1'))
    if '--analytics-kong' in sys.argv:
        from verify_analytics import exercise
        exercise(command, FIELD_CASES)
