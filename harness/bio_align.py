import sys

from Bio import Align
from Bio.Align import substitution_matrices

a = open(sys.argv[1]).read().split("\n",1)[1].replace("\n","")
b = open(sys.argv[2]).read().split("\n",1)[1].replace("\n","")
al = Align.PairwiseAligner()
al.mode = "local"
al.substitution_matrix = substitution_matrices.load(sys.argv[3])
al.open_gap_score  = -float(sys.argv[4])
al.extend_gap_score = -float(sys.argv[5])
print(f"SCORE={al.score(a,b)}")
