import sys
import time
from typing import DefaultDict

import glob
sys.path.insert(0, glob.glob('./lib/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol

from NodeService import NodeService
from SuperNodeService import SuperNodeService


### Temp
import hashlib
def getHashedKey(data:str) -> str:
        return int(hashlib.sha1(data.encode('utf8')).hexdigest(),16) % (2 ** 6)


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

def main(super_node_ip='localhost', super_node_port=9500):
                
    # Make socket
    sn_transport = TSocket.TSocket(super_node_ip, super_node_port)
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
    terminate = False
    while not terminate:
        option_str = "Choose your option: 1.get 2.put. 3.put_file 4.terminate: "
        option = input(option_str)
        
        if 'get' in option or '1' in option:
            what_to_get = input("Type word to get: ")
            msg = client.get(what_to_get)
            print("Get: ", msg)
        elif 'put' in option or '2' in option:
            put_key = input("Type word to put: ")
            put_val = input("Type meaning to put: ")
            msg = client.put(put_key, put_val)
            print("Put: {}, {}".format(put_key, put_val))
        elif 'input_file' in option or '3' in option:
            # filename = input("Type filename to put: ")
            dictionary = parseFile('Data/dictionary_sample.txt')
            for word in dictionary:
                meaning = dictionary[word]
                print("Trying to put: {}, {}, hashed: {}".format(word, meaning, getHashedKey(word)))
                msg = client.put(word, meaning)
                print("Put: {}, {}".format(word, meaning))
        elif '5' in option:
            # filename = input("Type filename to put: ")
            sn_transport = TSocket.TSocket(super_node_ip, super_node_port)
            # Buffering is critical. Raw sockets are very slow
            sn_transport = TTransport.TBufferedTransport(sn_transport)
            # Wrap in a protocol
            sn_protocol = TBinaryProtocol.TBinaryProtocol(sn_transport)
            # Create a client to use the protocol encoder
            sn_client = SuperNodeService.Client(sn_protocol)

            sn_transport.open()
            node = sn_client.showAllFingerTable()
            sn_transport.close()
        else:
            print("Terminate")
            terminate = True
            transport.close()

    # Close!
    transport.close()
    

if __name__ == '__main__':
    # print(parseFile("Data/dictionary_sample.txt"))
    if len(sys.argv) >= 3:
        main(super_node_ip=sys.argv[1], super_node_port=sys.argv[2])
    else:
        main()