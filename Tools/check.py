"""Run the complete saved-project check suite without requiring Unity."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CHECKS = [
    ('check_repository.py', 'repository-check.txt'),
    ('validate_project.py', 'validation.json'),
    ('validate_city.py', 'city-validation.json'),
    ('validate_details.py', 'detail-validation.json'),
    ('validate_market_arcades.py', 'market-arcade-validation.json'),
    ('validate_landmarks.py', 'landmark-validation.json'),
    ('validate_tori.py', 'tori-validation.json'),
    ('validate_student_character.py', 'student-validation.json'),
    ('validate_streets.py', 'street-validation.json'),
    ('validate_nightlife.py', 'nightlife-validation.json'),
    ('validate_building_details.py', 'building-details-validation.json'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / '.artifacts',
                        help='Folder for this run. Defaults to project/.artifacts.')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    syntax_errors = []
    sources = sorted((ROOT / 'Tools').rglob('*.py'))
    for source in sources:
        try:
            ast.parse(source.read_text(encoding='utf-8'), filename=str(source))
        except (SyntaxError, UnicodeError) as error:
            syntax_errors.append(str(error))
    print(f"{'FAIL' if syntax_errors else 'PASS'} Python syntax ({len(sources)} tools)", flush=True)
    results = []
    for script, filename in CHECKS:
        report = output / filename
        # Keep tracked TXT reports present while the repository check runs.
        # They are always replaced from this subprocess's output below.
        if report.suffix == '.json':
            report.unlink(missing_ok=True)
        command = [sys.executable, str(ROOT / 'Tools/Checks' / script)]
        if report.suffix == '.json':
            command += ['--output', str(report)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        passed = result.returncode == 0 and (report.is_file() or report.suffix == '.txt')
        if report.suffix == '.txt':
            report.write_text(result.stdout + result.stderr, encoding='utf-8')
        if report.suffix == '.json' and report.is_file():
            try:
                passed = passed and json.loads(report.read_text()).get('status') == 'PASS'
            except (ValueError, OSError):
                passed = False
        results.append(dict(check=script, status='PASS' if passed else 'FAIL', report=filename))
        print(f"{'PASS' if passed else 'FAIL'} {script}", flush=True)
        if not passed:
            print(result.stdout + result.stderr, flush=True)
    passed = not syntax_errors and all(r['status'] == 'PASS' for r in results)
    summary = dict(version=(ROOT / 'VERSION').read_text().strip(),
                   status='PASS' if passed else 'FAIL', python_files=len(sources),
                   syntax_errors=syntax_errors, results=results,
                   not_run=['Unity import, C# and shader compilation, Play Mode and application build'])
    (output / 'checks.json').write_text(json.dumps(summary, indent=2) + '\n')
    passed_count = sum(r['status'] == 'PASS' for r in results)
    lines = [f'# Project checks: {summary["status"]}', '',
             f'Version {summary["version"]} — {passed_count}/{len(results)} checks passed.', '',
             f'Python syntax: {"FAIL" if syntax_errors else "PASS"} ({len(sources)} tools).', '',
             '| Check | Result |', '| --- | --- |']
    lines += [f'| {r["check"]} | {r["status"]} |' for r in results]
    lines += ['', 'Unity import, C# and shader compilation, Play Mode and builds were not run.',
              'Detailed results are in the JSON/TXT files next to this summary.', '']
    (output / 'checks.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f"{'PASS' if passed else 'FAIL'} {sum(r['status'] == 'PASS' for r in results)}/{len(results)} checks; reports: {output}")
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
