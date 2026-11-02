"""Reconstruct the supplied native source kit on a disposable Apple Silicon runner.

No system cleanup scripts run. Upstream downloads are served from verified kit
archives; unlisted URLs fail. This produces reconstruction evidence, not a manual
source correspondence approval or a release archive.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tarfile
import zipfile

from tools.prepare_release_assets import archive_members


def verified_components(kit):
    manifest = json.loads((kit/'SOURCE_MANIFEST.json').read_text())
    for item in manifest['components']:
        for relative, digest in [('sources/'+item['name'], item['sha256']),
                                  (item['recipe']['path'], item['recipe']['sha256'])]:
            path = (kit/relative).resolve()
            if not path.is_relative_to(kit.resolve()) or not path.is_file():
                raise ValueError('Source kit path escapes or is missing: '+relative)
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError('Source kit checksum mismatch: '+relative)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        parser.error('Requires a disposable Apple Silicon macOS build host')
    kit, output = args.kit.resolve(), args.output.resolve()
    manifest = verified_components(kit)
    output.mkdir(parents=True, exist_ok=False)
    receipt = dict(status='running', input_manifest=manifest, python=sys.version,
                   platform=platform.platform(), system_cleanup=False)
    def run(command, cwd=None, env=None):
        subprocess.run(command, cwd=cwd, env=env, check=True)
    try:
        content = []
        for item in manifest['components']:
            members = archive_members(kit/'sources'/item['name'])
            licenses = [n for n in members if Path(n).name.lower().startswith(('copying', 'license', 'copyright'))]
            sources = [n for n in members if Path(n).suffix in ('.c', '.h', '.cpp', '.hpp', '.py', '.pyx')]
            patches = [n for n in members if Path(n).suffix in ('.patch', '.diff')]
            content.append(dict(component=item['component'], version=item['version'],
                sha256=item['sha256'], files=len(members), source_files=len(sources),
                license_files=licenses, patch_files=patches))
        receipt['source_content'] = content
        import pygame
        original_libraries = sorted(p.name for p in (Path(pygame.__file__).parent/'.dylibs').glob('*.dylib'))
        if not original_libraries: raise ValueError('Original wheel native inventory is empty')
        receipt['original_libraries'] = original_libraries
        material = next(i for i in manifest['components'] if 'build-material' in i['name'])
        with tarfile.open(kit/'sources'/material['name']) as archive:
            archive.extractall(output, filter='data')
        source = next(output.glob('pygame-ce-*'))
        urls = {i['url']: str(kit/'sources'/i['name']) for i in manifest['components']}
        # All upstream curl calls use stdout redirection. No network fallback.
        bin_dir = output/'bin'; bin_dir.mkdir()
        mapping = output/'urls.json'; mapping.write_text(json.dumps(urls))
        wrapper = bin_dir/'curl'
        wrapper.write_text('#!'+sys.executable+'\nimport json,sys\nfrom pathlib import Path\n'
            +'mapping=json.loads(Path('+repr(str(mapping))+').read_text())\n'
            +'urls=[a for a in sys.argv[1:] if a.startswith(("https://", "http://"))]\n'
            +'urls=[u.replace("http://","https://",1) for u in urls]\n'
            +'if len(urls)!=1 or urls[0] not in mapping: raise SystemExit("Unlisted source URL: "+repr(sys.argv[1:]))\n'
            +'sys.stdout.buffer.write(Path(mapping[urls[0]]).read_bytes())\n')
        wrapper.chmod(0o755)
        # GCEM is a transitive header input; prevent CMake's network fallback.
        gcem = next(i for i in manifest['components'] if i['component']=='gcem')
        with zipfile.ZipFile(kit/'sources'/gcem['name']) as archive:
            for name in archive.namelist():
                if not (output/name).resolve().is_relative_to(output):
                    raise ValueError('GCEM archive path escapes')
            archive.extractall(output)
        gcem_include = next(output.glob('gcem-*/include'))
        recipe = source/'buildconfig/macdependencies/build_mac_deps.sh'
        original = recipe.read_text()
        for required in ('bash ./clean_usr_local.sh', 'bash buildtools/install.sh'):
            if original.count(required) != 1: raise ValueError('Unexpected upstream recipe')
        adapted = original.replace('bash ./clean_usr_local.sh', '# No system cleanup in this isolated-prefix build')
        adapted = adapted.replace('bash buildtools/install.sh', '# Build tools installed in workflow venv')
        adapted = adapted.replace('-DCMAKE_PREFIX_PATH=$PG_DEP_PREFIX',
            '-DCMAKE_PREFIX_PATH=$PG_DEP_PREFIX -DCMAKE_IGNORE_PREFIX_PATH=/opt/homebrew;/usr/local '
            '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DGCEM_INCLUDE_DIR='+str(gcem_include))
        recipe.write_text(adapted)
        (output/'recipe-original.sh').write_text(original)
        (output/'recipe-adapted.sh').write_text(adapted)
        prefix = output/'pygame_mac_deps_arm64'
        env = dict(os.environ, GITHUB_WORKSPACE=str(output), MAC_ARCH='arm64',
                   MACOSX_DEPLOYMENT_TARGET='11.0',
                   PATH=str(bin_dir)+':'+str(Path(sys.executable).parent)+':'+os.environ['PATH'],
                   PKG_CONFIG_PATH='', PKG_CONFIG_LIBDIR=str(prefix/'lib/pkgconfig'))
        run(['bash', str(recipe)], cwd=recipe.parent, env=env)
        linkage = {}
        for library in sorted((prefix/'lib').glob('*.dylib')):
            links = subprocess.check_output(['otool','-L',str(library)],text=True)
            dependencies = [line.strip().split(' (')[0] for line in links.splitlines()[1:]]
            unexpected = [d for d in dependencies if not d.startswith((str(prefix)+'/', '/usr/lib/', '/System/Library/', '@'))]
            if unexpected: raise ValueError('Untracked dependency in '+library.name+': '+repr(unexpected))
            linkage[library.name] = dependencies
        receipt['native_linkage'] = linkage
        env.update(PKG_CONFIG_PATH=str(prefix/'lib/pkgconfig'),
                   CMAKE_PREFIX_PATH=str(prefix), LDFLAGS='-L'+str(prefix/'lib'),
                   CPPFLAGS='-I'+str(prefix/'include'))
        run([sys.executable,'-m','build','--wheel','--outdir',str(output/'unrepaired')], cwd=source, env=env)
        wheel = next((output/'unrepaired').glob('*.whl'))
        run([str(Path(sys.executable).parent/'delocate-wheel'), '--require-archs','arm64',
             '-w',str(output/'wheels'),str(wheel)], env=env)
        rebuilt = next((output/'wheels').glob('*.whl'))
        with zipfile.ZipFile(rebuilt) as archive:
            names = [n for n in archive.namelist() if n.endswith('.dylib')]
        family = lambda name: re.split(r'[.-]\d', Path(name).name)[0]
        missing = set(map(family, original_libraries)) - set(map(family, names))
        if missing: raise ValueError('Rebuilt wheel lost native library families: '+repr(sorted(missing)))
        if not names: raise ValueError('Repaired wheel contains no native libraries')
        receipt.update(status='passed', wheel=str(rebuilt),
                       wheel_sha256=hashlib.sha256(rebuilt.read_bytes()).hexdigest(),
                       libraries=names, source_downloads='verified kit only',
                       scope='Native recipes plus pygame wheel reconstruction; candidate smoke is a separate step')
    except BaseException as error:
        receipt.update(status='failed', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        (output/'reconstruction.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    main()
