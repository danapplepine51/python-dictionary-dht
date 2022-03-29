from pickle import NONE
from re import L
import sys
import glob
import time
import hashlib
from typing import DefaultDict
from webbrowser import Chrome

# sys.path.append('gen-py')
# sys.path.insert(0, glob.glob('/project/song0254/csci5105/lib/thrift-0.15.0/lib/py/build/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol

from NodeService import NodeService
from SuperNodeService import SuperNodeService

from SuperNodeService.ttypes import NodeID, NodeToJoin, SystemException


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
    sn_transport = TSocket.TSocket('localhost', 9500)
    # Buffering is critical. Raw sockets are very slow
    sn_transport = TTransport.TBufferedTransport(sn_transport)
    # Wrap in a protocol
    sn_protocol = TBinaryProtocol.TBinaryProtocol(sn_transport)
    # Create a client to use the protocol encoder
    sn_client = SuperNodeService.Client(sn_protocol)

    sn_transport.open()
    node = sn_client.getRandomNode()
    sn_transport.close()

    # Make socket
    transport = TSocket.TSocket(node.ip, node.port)
    # Buffering is critical. Raw sockets are very slow
    transport = TTransport.TBufferedTransport(transport)
    # Wrap in a protocol
    protocol = TBinaryProtocol.TBinaryProtocol(transport)
    # Create a client to use the protocol encoder
    client = NodeService.Client(protocol)

    # Connect!
    transport.open()
    msg = client.put("Test_key1", "Test_value1")
    msg = client.put("Test_key2", "Test_value2")
    msg = client.get("Test_key1")
    print(msg)

    # Close!
    transport.close()
    

if __name__ == '__main__':
    # print(parseFile("Data/dictionary_sample.txt"))
    main()