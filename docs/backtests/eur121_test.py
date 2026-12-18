"""Full truth table for the six decisions and their risk budgets."""
from itertools import product
from eur120_test import main as previous
from eur121 import sizing

def main():
    previous()
    count=0
    for daily,expand,quality,hold,eff,pos in product((False,True), repeat=6):
        flags=(True,daily,expand,quality,hold,eff,pos)
        assert sizing('0',flags)==.50
        assert sizing('A',flags)==.50*daily*eff
        assert sizing('B',flags)==.50*eff*pos
        assert sizing('C',flags)==.50*daily*pos
        assert sizing('D',flags)==.50*quality*pos
        assert sizing('E',flags)==(.50 if daily else .50*pos)
        assert sizing('F',flags)==.25*(1+pos)
        count+=1
    print(count,'combinações de sinais e 7 orçamentos de risco OK')
if __name__=='__main__':main()
