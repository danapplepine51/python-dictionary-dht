import hashlib
from lib2to3.pytree import Node
import random

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from Chord import Chord
from Chord.ttypes import NodeID


def getHashedKey(data:str) -> str:
    # temp = hashlib.sha1(data.encode('utf8')).hexdigest()
    # temp = int(temp, 16) % 2**num_nodes
    return hashlib.sha1(data.encode('utf8')).hexdigest()

class ChordHandler:
    def __init__(self, mbits=2) -> None:
        self.list_node = []
        self.current_size = 0
        self.mbits = mbits
        self.working = False
        self.temp = [1, 3, 2]

    def getNode(self, id:str) -> NodeID:
        return self.list_node[int(id)]
    
    def getNodeForJoin(self, incomming_node: NodeID) -> NodeID:
        # print("Start to join from ip:{}, port:{}".format(incomming_node.ip, incomming_node.port))
        # id = str(self.current_size * 2**self.m_bits // self.num_nodes)

        if not self.list_node:
            # First node. Return its' info
            incomming_node.id = "0"
            self.list_node.append(incomming_node)
            self.current_size += 1
            print("Return node: id:{} ip:{} port:{}".format(incomming_node.id, incomming_node.ip, incomming_node.port))
            return incomming_node
        else:
            # Return random node
            # random_idx = random.randint(0, self.current_size)
            # print("Random node return id:{}".format(self.list_node[random_idx]))
            incomming_node.id = str(self.temp[self.current_size - 1])
            node_to_return = self.list_node[self.current_size - 1]
            self.list_node.append(incomming_node)
            self.current_size += 1
            print("Return node: id:{} ip:{} port:{}".format(incomming_node.id, incomming_node.ip, incomming_node.port))
            return node_to_return

    def postJoin():
        pass

        

def main():
    handler = ChordHandler()
    processor = Chord.Processor(handler)
    transport = TSocket.TServerSocket(host=None, port=9500)
    tfactory = TTransport.TBufferedTransportFactory()
    pfactory = TBinaryProtocol.TBinaryProtocolFactory()

    server = TServer.TSimpleServer(processor, transport, tfactory, pfactory)

    # You could do one of these for a multithreaded server
    # server = TServer.TThreadedServer(
    #     processor, transport, tfactory, pfactory)
    # server = TServer.TThreadPoolServer(
    #     processor, transport, tfactory, pfactory)
    try:
        print('Starting the server...')
        server.serve()
    except:
        print('Exception')

    print('done.')

if __name__ == '__main__':
    main()

