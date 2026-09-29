"""Complete Phase 4 pytest collection, preserving prior phase evidence."""
import argparse
from pathlib import Path
from tools.phase2_tests import main

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    main(Path('build/validation/phase4-final-suite'), Path('build/validation/phase4-pytest-final.json'), workers=args.workers)
