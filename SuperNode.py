import hashlib
from lib2to3.pytree import Node
from ntpath import join
import random
import time
import sys
import glob
from typing import List

#sys.path.insert(0, glob.glob('./lib/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from SuperNodeService import SuperNodeService
from SuperNodeService.ttypes import NodeID, NodeToJoin, AllFingerTable
from NodeService import NodeService

MAX_NODE_NUM = 2

class FingerTableStructure:
    def __init__(self, id_start=None, id_end=None, node=None) -> None:
        self.id_start = id_start
        self.id_end = id_end
        self.node: NodeID = node

class SuperNodeServiceHandler:
    def __init__(self, num_node=5) -> None:
        self.list_node = []
        self.num_node = num_node
        self.mbits = MAX_NODE_NUM
        self.working = False
        self.assigned_id = []
        self.key_space = 2 ** self.mbits
        self.next_node_idx = 0
    
    def showAllFingerTable(self) -> List[FingerTableStructure]:
        all_finger_tabale = []
        for node in self.list_node:
            transport = TSocket.TSocket(node.ip, node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)

            transport.open()
            finger_table = client.showFingerTable()
            all_finger_tabale.append(finger_table)
            print("######################################")
            print("id: {}, ip: {}, port: {}".format(node.id, node.ip, node.port))
            for finger in finger_table:
                print("Range: {} To {}".format(finger.idx_start, finger.idx_end))
                print("id:{} ip:{} port:{}".format(finger.node.id, finger.node.ip, finger.node.port))
                print("----------------------------------------")
            print("######################################")
        transport.close()
        return all_finger_tabale[0]

    def getHashedKey(self, data:str) -> str:
        # temp = hashlib.sha1(data.encode('utf8')).hexdigest()
        # temp = int(temp, 16) % 2**num_nodes

        # random_idx = -1
        # while True:
        #     random_idx = str(random.randint(0, self.key_space - 1))
        #     if random_idx not in self.assigned_id:
        #         break;
        # return str(random_idx)
        node_id = str(self.next_node_idx * self.key_space // (MAX_NODE_NUM + 1))
        self.next_node_idx += 1
        return node_id
        # return str(int(hashlib.sha1(data.encode('utf8')).hexdigest(),16) % (2 ** self.mbits))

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
            ip = str(incomming_node.ip)
            port = str(incomming_node.port)
            hashed_key = self.getHashedKey("{}:{}".format(ip, port))
            incomming_node.id = hashed_key

            print("Return node: assigned:{} id:{} ip:{} port:{}".format(hashed_key, hashed_key, ip, port))
            return NodeToJoin(assigned_id=hashed_key, neighbor_node=incomming_node)
        else:
            # Return random node
            # print("Random node return id:{}".format(self.list_node[random_idx]))
            # neighbor_node = self.list_node[len(self.list_node) - 1]

            ip = str(incomming_node.ip)
            port = str(incomming_node.port)
            hashed_key = self.getHashedKey("{}:{}".format(ip, port))

            if hashed_key in self.assigned_id:
                print("Hashed ID exist. Please scale up your number of bits to increase key space")

            random_idx = random.randint(0, len(self.list_node) - 1)
            neighbor_node = self.list_node[random_idx]
            node_to_return = NodeToJoin(assigned_id=hashed_key, neighbor_node=neighbor_node)
            print("Return node: assigned:{} id:{} ip:{} port:{}".format(node_to_return.assigned_id, neighbor_node.id, neighbor_node.ip, neighbor_node.port))
            return node_to_return

    def postJoin(self, joined_node:NodeID):
        print("Node joined: id:{} ip:{} port:{}".format(joined_node.id, joined_node.ip, joined_node.port))
        
        self.list_node.append(joined_node)
        self.working = False
        self.assigned_id.append(joined_node.id)
        ## Temporary
        print("Joined node list")
        print(self.list_node)


def main(num_node:int = 5):
    handler = SuperNodeServiceHandler(num_node=num_node)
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
    if len(sys.argv) >= 2:
        main(int(sys.argv[1]))
    else:
        
        main()

