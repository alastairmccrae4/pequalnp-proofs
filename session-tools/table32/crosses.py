from codes180 import CODES, OUT
NI=64
args={NI+k:(a,b) for k,(o,a,b) in enumerate(CODES)}; ops={NI+k:o for k,(o,a,b) in enumerate(CODES)}
def leaves(x):
    return {x} if x<NI else leaves(args[x][0])|leaves(args[x][1])
ANDS=[g for g in ops if ops[g]==0]
CROSS=[]
for g in ANDS:
    for a in args[g]: CROSS.append(sum(1<<i for i in leaves(a)))
