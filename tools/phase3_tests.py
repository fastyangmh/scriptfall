"""Complete unique Phase 3 collection with preserved baseline evidence."""
from pathlib import Path
from tools.phase2_tests import main

if __name__ == '__main__':
    main(Path('build/validation/phase3-final-suite'), Path('build/validation/phase3-pytest-final.json'), workers=4)
