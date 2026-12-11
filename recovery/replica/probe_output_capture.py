import os
os.write(1,b'a'*3999)
os.write(1,b'b'*2)
os.write(2,b'c'*1999)
os.write(2,b'd'*2)
