import os, glob

for p in glob.glob('**/*Figure*08*', recursive=True):
    print(p)
for p in glob.glob('**/*fig*8*', recursive=True):
    print(p)
