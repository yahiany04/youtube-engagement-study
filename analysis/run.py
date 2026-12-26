"""Build the Team 28 analysis entirely offline, from any working directory."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
from src.prepare import rebuild
from src.analysis import run_analysis
from src.figures import draw
from src.additional import additional
from src.replication import replication
from src.directory import directory
from src.periods import study_periods
from src.sensitivity import sensitivity
from src.validate import verify


def main():
    data,decisions = rebuild()
    tables = run_analysis(data,decisions)
    spacing = additional(data,decisions,tables[-1])
    draw(*tables[:3],spacing)
    replication(data,decisions)
    study_periods()
    directory()
    sensitivity()
    verify()
    print('Completed offline. See results/summary.json, results/*.csv and figures/.')


if __name__ == '__main__':
    main()
