"""Build the package, then check successful authentication and rejection."""
from http.server import BaseHTTPRequestHandler, HTTPServer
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


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in RESPONSES:
            self.send_error(404)
            return
        authorized = self.headers.get('Authorization') == 'Bearer ' + KEY
        self.send_response(200 if authorized else 401)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(RESPONSES[self.path] if authorized else {'message': 'Invalid company credentials.'}).encode())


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
    def call(args, key=KEY):
        result = subprocess.run(args, capture_output=True, text=True, timeout=120,
                                env=dict(os.environ, CATCHR_API_KEY=key, CATCHR_BASE_URL=url))
        if key in result.stdout + result.stderr:
            raise RuntimeError('Client exposed its API key')
        return result

    ok = call(command)
    if ok.returncode or json.loads(ok.stdout) != EXPECTED:
        raise RuntimeError(ok.stderr or 'Unexpected response')
    denied = call(command, 'invalid-test-key')
    if not denied.returncode or '401' not in denied.stderr or denied.stdout:
        raise RuntimeError(f'Expected 401 on stderr, got {denied.stderr}')
    cli = command[-1] == '--json'
    if cli:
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
    print('PASS', ROOT.name, url, flush=True)


if __name__ == '__main__':
    command = build()
    with HTTPServer(('127.0.0.1', 0), Fixture) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        test(command, f'http://127.0.0.1:{server.server_port}/v1', fixture=True)
        server.shutdown()
    if '--kong' in sys.argv:
        test(command, 'http://127.0.0.1:8000/v1')
