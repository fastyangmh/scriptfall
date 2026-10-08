"""Frozen integrated Set/economy acceptance from an isolated foreign cwd."""
import argparse
from pathlib import Path
from tools.set_economy_cocoa import run_acceptance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy/frozen-set-economy'))
    args = parser.parse_args()
    run_acceptance(args.output, args.executable)


if __name__ == '__main__':
    main()
