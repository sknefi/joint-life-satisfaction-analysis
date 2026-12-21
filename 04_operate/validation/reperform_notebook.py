"""Execute a submitted analysis notebook's code cells in a separate process.

Run only against a working COPY: the author's cells write their usual outputs.
No source cells are changed. Matplotlib uses its noninteractive backend.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--project', type=Path, required=True, help='Working copy of Zetek-MSK-CHORD')
parser.add_argument('--notebook', required=True)
args = parser.parse_args()
analysis = args.project.resolve() / 'code/analysis'
notebook = analysis / args.notebook
os.environ.setdefault('MPLBACKEND', 'Agg')
os.chdir(analysis)
sys.path.insert(0, str(analysis))
from IPython.display import display

namespace = {'__name__': '__main__', 'display': display}
cells = json.loads(notebook.read_text())['cells']
started = time.perf_counter()
for index, cell in enumerate(cells):
    if cell['cell_type'] != 'code':
        continue
    print(f'Executing {notebook.name}, cell {index}', flush=True)
    source = ''.join(cell.get('source', []))
    exec(compile(source, f'{notebook.name}:cell{index}', 'exec'), namespace)
print(f'Completed {notebook.name} in {time.perf_counter() - started:.1f} seconds.', flush=True)
