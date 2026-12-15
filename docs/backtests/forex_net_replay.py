"""Compare identical November quotes using pre-specified entry rules."""
import sys

from forex_entry_test import run
from forex_entry_fit import predict


if __name__=='__main__':
    arms=sys.argv[1:] or ['mixed','model','net','prob']
    if 'model' in arms:
        predict('nov')
    run(arms,month='nov')
