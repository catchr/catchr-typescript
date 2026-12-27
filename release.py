"""Build from managed files only. No credentials, uploads or remote tags."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / 'VERSION').read_text().strip()
OUT = ROOT / 'candidate'


def run(*args, cwd=None, **env):
    subprocess.run(args, cwd=cwd, env={**os.environ, **env}, check=True)


def python_sdk(work):
    env = work / 'consumer'
    run(sys.executable, '-m', 'venv', env)
    python = env / 'bin/python'
    run(python, '-m', 'pip', 'install', 'setuptools>=77.0.3')
    run(python, '-c', 'from setuptools.build_meta import build_sdist; build_sdist("sdist")')
    source = OUT / f'catchr-{VERSION}.tar.gz'
    shutil.move(Path('sdist') / source.name, source)
    run(python, '-m', 'pip', 'wheel', '--no-deps', '--wheel-dir', OUT, source)
    wheel = OUT / f'catchr-{VERSION}-py3-none-any.whl'
    run(python, '-m', 'pip', 'install', wheel, cwd=work)
    run(python, '-I', '-c', 'from catchr import Catchr; from importlib.metadata import version; '
        f'assert version("catchr") == "{VERSION}"', cwd=work)


def typescript(work):
    run('npm', 'ci', '--ignore-scripts')
    run('npm', 'run', 'build')
    run('npm', 'pack', '--ignore-scripts', '--pack-destination', OUT)
    package = OUT / f'catchr-sdk-{VERSION}.tgz'
    # Rehearse the tarball even when this version is already on npm.
    # Only the real publish step checks the live registry for version conflicts.
    run('npm', 'publish', package, '--dry-run', '--access', 'public', '--ignore-scripts',
        '--offline', '--cache', work / 'publish-cache')
    run('npm', 'install', '--no-audit', '--ignore-scripts', '--no-fund', package, cwd=work)
    run('node', '-e', 'const sdk = require("@catchr/sdk"); '
        'if (typeof sdk.Catchr !== "function" || require("@catchr/sdk/package.json").version !== "'
        + VERSION + '") process.exit(1)', cwd=work)


def php(work):
    run('composer', 'validate', '--strict', '--no-interaction')
    run('composer', 'archive', '--format=zip', '--dir', OUT, '--file', f'catchr-php-{VERSION}',
        '--no-plugins', '--no-scripts', COMPOSER_ROOT_VERSION=VERSION)
    app = work / 'consumer'
    shutil.unpack_archive(OUT / f'catchr-php-{VERSION}.zip', app)
    run('composer', 'install', '--no-plugins', '--no-scripts', '--no-interaction', cwd=app)
    run('php', '-r', r'''require 'vendor/autoload.php'; exit(class_exists(Catchr\Client::class) ? 0 : 1);''', cwd=app)


def rust(work):
    target = work / 'target'
    run('cargo', 'package', '--locked', CARGO_TARGET_DIR=str(target))
    package = f'catchr-sdk-{VERSION}.crate'
    shutil.copyfile(target / 'package' / package, OUT / package)
    # Cargo has verified the extracted package. Also compile an external consumer.
    app = work / 'consumer'
    app.mkdir()
    (app / 'src').mkdir()
    (app / 'Cargo.toml').write_text(
        '[package]\nname = "consumer"\nversion = "0.0.0"\nedition = "2021"\n'
        '[dependencies]\ncatchr = { package = "catchr-sdk", path = "../target/package/catchr-sdk-'
        + VERSION + '" }\n')
    (app / 'src/main.rs').write_text('fn main() { let _ = catchr::Catchr::new("synthetic"); }\n')
    run('cargo', 'check', '--offline', cwd=app, CARGO_TARGET_DIR=str(target))


def cli(work):
    host = re.search(r'^host: (\S+)', subprocess.check_output(['rustc', '-vV'], text=True), re.M)[1]
    expected = os.getenv('EXPECTED_HOST')
    if expected and host != expected:
        raise ValueError(f'Expected {expected}, got {host}')
    target = work / 'target'
    run('cargo', 'build', '--locked', '--release', CARGO_TARGET_DIR=str(target))
    windows = sys.platform == 'win32'
    binary = 'catchr.exe' if windows else 'catchr'
    stem = f'catchr-{VERSION}-{host}'
    contents = [target / 'release' / binary, Path('LICENSE'), Path('README.md')]
    if windows:
        archive = OUT / (stem + '.zip')
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
            for path in contents:
                bundle.write(path, path.name)
    else:
        archive = OUT / (stem + '.tar.gz')
        with tarfile.open(archive, 'w:gz') as bundle:
            for path in contents:
                bundle.add(path, path.name)
    app = work / 'consumer'
    shutil.unpack_archive(archive, app)
    actual = subprocess.check_output([app / binary, '--version'], text=True, cwd=app).strip()
    if actual != 'catchr-cli ' + VERSION:
        raise ValueError(f'Unexpected CLI version: {actual}')


def build():
    if not re.fullmatch(r'(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}', VERSION):
        raise ValueError('Invalid release version')
    OUT.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        source = work / 'source'
        for item in (ROOT / '.catchr-files').read_text().splitlines():
            path = Path(item)
            if path.is_absolute() or '..' in path.parts or (ROOT / path).resolve() != ROOT / path:
                raise ValueError('Invalid managed file')
            (source / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, source / path)
        os.chdir(source)
        try:
            if Path('pyproject.toml').exists():
                python_sdk(work)
            elif Path('package.json').exists():
                typescript(work)
            elif Path('composer.json').exists():
                php(work)
            elif Path('sdk').exists():
                cli(work)
            else:
                rust(work)
        finally:
            os.chdir(ROOT)
    for artifact in sorted(OUT.iterdir()):
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        (OUT / (artifact.name + '.sha256')).write_text(f'{digest}  {artifact.name}\n')


if __name__ == '__main__':
    build()
