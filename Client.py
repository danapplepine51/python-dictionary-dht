from pickle import NONE
from re import L
import sys
import glob
import time
from typing import DefaultDict

# sys.path.append('gen-py')
# sys.path.insert(0, glob.glob('/project/song0254/csci5105/lib/thrift-0.15.0/lib/py/build/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol

from DictionaryOps import DictionaryOps

def parseFile(file_name:str) -> DefaultDict:
    dictionary = {}
    with open(file_name, 'r') as f:
        lines = f.readlines()
        for i in range(0, len(lines) - 1, 2):
            word = lines[i].rstrip('\n')
            temp = lines[i+1].rstrip('\n')
            meaning = temp.split(": ")[1]
            dictionary[word] = meaning
    return dictionary

def main():
                
    # Make socket
    transport = TSocket.TSocket('localhost', 9400)

    # Buffering is critical. Raw sockets are very slow
    transport = TTransport.TBufferedTransport(transport)

    # Wrap in a protocol
    protocol = TBinaryProtocol.TBinaryProtocol(transport)

    # Create a client to use the protocol encoder
    client = DictionaryOps.Client(protocol)

    # Connect!
    transport.open()

    msg = client.put("Test_key", "Test_value")
    msg = client.get("Test_Key")
    print(msg)

    # Close!
    transport.close()

    ## For autograding script detection
    # if is_test:
    #     return msg
    # else:
    #     time.sleep(180)
    

if __name__ == '__main__':
    print(parseFile("Data/dictionary_sample.txt"))