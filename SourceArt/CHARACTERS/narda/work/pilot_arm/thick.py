from weights1 import *
from body import *
Q=pickle.load(open('qf.pkl','rb'))
if __name__=='__main__':
    tell('OLD',V,FO,W);tell('NEW',V,FN,Q)
