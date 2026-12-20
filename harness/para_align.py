import sys

import parasail

a = open(sys.argv[1]).read().split("\n",1)[1].replace("\n","")
b = open(sys.argv[2]).read().split("\n",1)[1].replace("\n","")
m = parasail.Matrix(sys.argv[3].lower())
r = parasail.sw_stats(a, b, int(float(sys.argv[4])), int(float(sys.argv[5])), m)
print(f"SCORE={r.score}")
