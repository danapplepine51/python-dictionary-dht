import hashlib
from lib2to3.pytree import Node
from ntpath import join
import random
import time

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from SuperNodeService import SuperNodeService
from SuperNodeService.ttypes import NodeID, NodeToJoin

class SuperNodeServiceHandler:
    def __init__(self, mbits=2) -> None:
        self.list_node = []
        self.current_size = 0
        self.mbits = mbits
        self.working = False
        self.temp = [1, 3, 2]
    
    def getHashedKey(self, data:str) -> str:
        # temp = hashlib.sha1(data.encode('utf8')).hexdigest()
        # temp = int(temp, 16) % 2**num_nodes
        return hashlib.sha1(data.encode('utf8')).hexdigest() % (2 ** self.mbits)

    def getRandomNode(self) -> NodeID:
        # Return random node
        random_idx = random.randint(0, len(self.list_node)-1)
        print("Random node return index:{}".format(random_idx))
        return self.list_node[random_idx]
    
    def getNodeForJoin(self, incomming_node: NodeID) -> NodeToJoin:
        # print("Start to join from ip:{}, port:{}".format(incomming_node.ip, incomming_node.port))
        # id = str(self.current_size * 2**self.m_bits // self.num_nodes)
        if self.working:
            print("Working")
            return NodeToJoin(assigned_id='NACK', neighbor_node=incomming_node)

        self.working = True
        if not self.list_node:
            # First node. Return its' info
            print("Join first node")
            print("Return node: assigned:{} id:{} ip:{} port:{}".format('0',incomming_node.id, incomming_node.ip, incomming_node.port))
            incomming_node.id = '0'
            return NodeToJoin(assigned_id='0', neighbor_node=incomming_node)
        else:
            # Return random node
            # random_idx = random.randint(0, self.current_size)
            # print("Random node return id:{}".format(self.list_node[random_idx]))
            neighbor_node = self.list_node[self.current_size - 1]
            node_to_return = NodeToJoin(assigned_id=str(self.temp[len(self.list_node) - 1]), neighbor_node=neighbor_node)
            print("Return node: assigned:{} id:{} ip:{} port:{}".format(node_to_return.assigned_id, neighbor_node.id, neighbor_node.ip, neighbor_node.port))
            return node_to_return

    def postJoin(self, joined_node:NodeID):
        print("Node joined: id:{} ip:{} port:{}".format(joined_node.id, joined_node.ip, joined_node.port))
        
        self.list_node.append(joined_node)
        self.working = False
        
        ## Temporary
        print("Joined node list")
        print(self.list_node)

        

def main():
    handler = SuperNodeServiceHandler()
    processor = SuperNodeService.Processor(handler)
    transport = TSocket.TServerSocket(host=None, port=9500)
    tfactory = TTransport.TBufferedTransportFactory()
    pfactory = TBinaryProtocol.TBinaryProtocolFactory()

    # server = TServer.TSimpleServer(processor, transport, tfactory, pfactory)

    # You could do one of these for a multithreaded server
    server = TServer.TThreadedServer(
        processor, transport, tfactory, pfactory)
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

