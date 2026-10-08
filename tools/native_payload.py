"""Compose explicit, independently runnable native acceptance controller payloads."""
import argparse
from pathlib import Path

HELPER = Path(__file__).with_name('native_events.py')


def controller_source(controller, **bindings):
    """Embed the helper and declared globals; never slice another controller."""
    declared = ''.join(f'{name} = {value!r}\n' for name, value in bindings.items())
    return declared + HELPER.read_text() + '\n' + Path(controller).read_text()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('controller', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    with args.output.open('x') as output:
        output.write(controller_source(args.controller))


if __name__ == '__main__':
    main()
