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
from SuperNodeService.ttypes import NodeID, NodeToJoin, AllFingerTable
from NodeService import NodeService

class SuperNodeServiceHandler:
    def __init__(self, num_node= 5, mbits=3) -> None:
        self.list_node = []
        self.current_size = 0
        self.mbits = mbits
        self.working = False
        self.assigned_id = []
        self.temp = [1, 3, 4, 5, 6]
        self.node_id_list = []

        # Initialize the random node
        while len(self.node_id_list) <= num_node:
            rand_idx = random.randint(0, 2**self.mbits - 1)
            while rand_idx in self.node_id_list:
                rand_idx = random.randint(0, 2**self.mbits - 1)
            self.node_id_list.append(rand_idx)
        self.node_id_list.sort()

    def getID(self) -> str:
        random_idx = random.randint(0, 2**self.mbits - 1)
        while str(random_idx) in self.assigned_id:
            random_idx = random.randint(0, 2**self.mbits - 1)
        return random_idx

    def showAllFingerTable(self):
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
            incomming_node.id = '0'
            node_to_return = NodeToJoin(assigned_id='0', neighbor_node=incomming_node)
            #### Randomize
            # random_id = str(self.getID())
            # incomming_node.id = random_id
            return node_to_return
        else:
            neighbor_node = self.list_node[len(self.list_node) - 1]
            node_to_return = NodeToJoin(assigned_id=str(self.temp[len(self.list_node) - 1]), neighbor_node=neighbor_node)

            #### Randomize
            # random_idx = random.randint(0, len(self.list_node) - 1)
            # neighbor_node = self.list_node[random_idx]
            # random_id = str(self.getID())
            # node_to_return = NodeToJoin(assigned_id=random_id, neighbor_node=neighbor_node)
            # print("Return node: assigned:{} id:{} ip:{} port:{}".format(node_to_return.assigned_id, neighbor_node.id, neighbor_node.ip, neighbor_node.port))
            return node_to_return

    def postJoin(self, joined_node:NodeID):
        print("Node joined: id:{} ip:{} port:{}".format(joined_node.id, joined_node.ip, joined_node.port))
        
        self.list_node.append(joined_node)
        self.working = False
        self.assigned_id.append(joined_node.id)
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

