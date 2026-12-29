# Prints the save list for one design folder: python -I files.py <root-name>
import os, sys, json
root = sys.argv[1]
base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), root, 'project')
print(json.dumps([{'as': 'project/' + f, 'path': os.path.join(base, f)} for f in sorted(os.listdir(base))]))
