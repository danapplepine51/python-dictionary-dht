import glob
from lib2to3.pytree import Node
from platform import node
from re import I, finditer
import sys
import os
from typing import DefaultDict

# sys.path.insert(0, glob.glob('/project/song0254/csci5105/lib/thrift-0.15.0/lib/py/build/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

import hashlib
from typing import List

from NodeService import NodeService
from SuperNodeService import SuperNodeService
from SuperNodeService.ttypes import NodeID


def getHashedKey(data:str) -> str:
        hash = hashlib.sha1(data.encode('utf8')).hexdigest()
        key = int(hash, 16) % 2**2
        return key

class FingerTableStructure:
    def __init__(self, first=None, end=None, node=None) -> None:
        self.first = first
        self.end = end
        self.node: NodeID = node

class NodeServiceHandler:
    def __init__(self, ip='localhost', port=9197):
        self.dictionary = {'Test_Key': 'Test_Value'}
        self.finger_table : List[FingerTableStructure] = []
        self.info = NodeID(id=0, ip=ip, port=port)
        self.id = 0
        self.ip = ip
        self.port = port
        self.succ = 0
        self.pred = 0
        self.super_node_ip = 'localhost'
        self.super_node_port = 9500
        self.mbits = 2
        self.key_space = 2**self.mbits
    

    ####################################################
    # Functions for put and get
    ####################################################
    def put(self, key:str, value:str):
        print("Setting request from client: {}, value: {}".format(key, value))
        hashed_key = getHashedKey(key)
        # The key belongs to this node
        if self.inRange(int(hashed_key), int(self.pred.id), (int(self.id) + 1) % self.key_space):
            print("Putting value of key:{} into id:{}".format(key, self.id))
            self.dictionary[key] = value
        else:
            # Find the node
            node = None

            for i in range(self.mbits, -1, -1):
                if self.inRange(int(key), int(self.finger_table[i].first - 1 + self.key_space) % self.key_space, self.finger_table[i].end):
                    node = self.finger_table[i].node

            transport = TSocket.TSocket(node.ip, node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.put(key, value)
            transport.close()

    def get(self, key):
        print("Getting request from client: " + key)
        # The key belongs to this node
        hashed_key = getHashedKey(key)
        if self.inRange(int(hashed_key), int(self.pred.id), (int(self.id) + 1) % self.key_space):
            print("Getting value of key:{} from id:{}".format(key, self.id))
            return self.dictionary[key]
        else:
            ### Change to findclosest preceding!!!
            for i in range(self.mbits, -1, -1):
                if self.inRange(int(key), int(self.finger_table[i].first - 1 + self.key_space) % self.key_space, self.finger_table[i].end):
                    node = self.finger_table[i].node

            transport = TSocket.TSocket(node.ip, node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.get(key)
            transport.close()
    
    def getSuccessor(self) -> NodeID:
        return self.succ

    def getPredecessor(self) -> NodeID:
        return self.pred
    
    def showFingerTable(self) -> List[FingerTableStructure]:
        print("######################################")
        for finger in self.finger_table:
            print("Range: {} To {}".format(finger.first, finger.end))
            print("id:{} ip:{} port:{}".format(finger.node.id, finger.node.ip, finger.node.port))
        print("######################################")
        return self.finger_table

    ####################################################
    # Functions for joining and managing table
    ####################################################
    def inRange(self, id:int, idx_start:int, idx_end:int) -> bool:
        if (idx_end - idx_start + self.key_space) % self.key_space == 1:
            return True

        if idx_start < idx_end:
            return id > idx_start and id < idx_end
        elif idx_start > idx_end:
            return id > idx_start or id < idx_end
        else:
            return False

    #### Fix name!!
    # def findClosestPrecedingFinger(self, id:str) -> str:
    #     for i in range(self.mbits, -1, -1):
    #         succ = self.finger_table[i]
    #         idx_start = int(self.id)
    #         idx_end = int(id)
    #         if self.inRange(succ, idx_start, idx_end):
    #             return succ
    #     return self.pred
    
    def findPredecessor(self, key:str) -> NodeID:
        # print("Find Predecessor id:{}".format(key))
        # if not len(self.finger_table):
        #     raise SystemException("Find Pred Error - Finger table is missing")
        key = int(key)
        # successor = self.getSuccessor()
        # print("###########################")
        # print("This: id:{}, ip:{}, port:{}".format(self.id, self.ip, self.port))
        # print("Successor: id:{}, ip:{}, port:{}".format(successor.id, successor.ip, successor.port))
        # print("###########################")
        
        if self.id >= int(self.finger_table[0].node.id):
            if not (key <= self.id and key > int(self.finger_table[0].node.id)):
                return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))
        else:
            print("Here")
            if self.id < key and key <= int(self.finger_table[0].node.id):
                return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))

        if self.id >= key:
            for i in reversed(self.finger_table):
                if not (int(i.node.id) <= self.id and int(i.node.id) > key):
                    transport = TSocket.TSocket(i.node.ip, i.node.port)
                    transport = TTransport.TBufferedTransport(transport)
                    protocol = TBinaryProtocol.TBinaryProtocol(transport)
                    client = NodeService.Client(protocol)
                    transport.open()
                    pred_node = client.findPredecessor(str(key))
                    transport.close()
                    return pred_node
            # raise SystemException("Cannot find predecessor. Exception")
        else:
            for i in reversed(self.finger_table):
                if int(i.node.id) > self.id and int(i.node.id) <= key:
                    transport = TSocket.TSocket(i.node.ip, i.node.port)
                    transport = TTransport.TBufferedTransport(transport)
                    protocol = TBinaryProtocol.TBinaryProtocol(transport)
                    client = NodeService.Client(protocol)
                    transport.open()
                    pred_node = client.findPredecessor(str(key))
                    transport.close()
                    return pred_node
            # raise SystemException("Cannot find predecessor. Exception")

    def findSuccessor(self, key:str) -> NodeID:
        # print("Find Sucessor of id:{}".format(key))
        # if not len(self.finger_table):
        #     raise SystemException("Find Succ Error - Finger table is missing")

        predecessor = self.findPredecessor(key)
        
        # Local call
        if predecessor.ip == self.ip and predecessor.port == self.port:
            return self.getPredecessor()

        # RPC call
        transport = TSocket.TSocket(predecessor.ip, predecessor.port)
        transport = TTransport.TBufferedTransport(transport)
        protocol = TBinaryProtocol.TBinaryProtocol(transport)
        client = NodeService.Client(protocol)
        transport.open()
        successor = client.getSuccessor()
        transport.close()

        return successor;

    def initTable(self, neighbor_node: NodeID):

        # Get successor from neighbor
        # print("Get successor from neighbor from id:{} ip:{} port:{}".format(neighbor_node.id, neighbor_node.ip, neighbor_node.port))
        transport = TSocket.TSocket(neighbor_node.ip, neighbor_node.port)
        transport = TTransport.TBufferedTransport(transport)
        protocol = TBinaryProtocol.TBinaryProtocol(transport)
        client = NodeService.Client(protocol)

        transport.open()
        self.finger_table[0].node = client.findSuccessor(str(self.finger_table[0].first))
        self.succ = self.finger_table[0].node
        transport.close()

        # Get the predecessor node from neighbor
        # print("Get predecessor from id:{} ip:{} port:{}".format(self.succ.id, self.succ.ip, self.succ.port))
        transport = TSocket.TSocket(self.succ.ip, self.succ.port)
        transport = TTransport.TBufferedTransport(transport)
        protocol = TBinaryProtocol.TBinaryProtocol(transport)
        client = NodeService.Client(protocol)

        transport.open()
        self.pred = client.getPredecessor()
        transport.close()

        # Rest of Finger Table
        for i in range(0, self.mbits - 1):
            key = self.finger_table[i + 1].first
            idx1 = (self.id - 1 + self.key_space) % self.key_space
            idx2 = int(self.finger_table[i].node.id)

            if self.inRange(key, idx1, idx2):
                self.finger_table[i + 1].node = self.finger_table[i].node
            else:
                transport = TSocket.TSocket(neighbor_node.ip, neighbor_node.port)
                transport = TTransport.TBufferedTransport(transport)
                protocol = TBinaryProtocol.TBinaryProtocol(transport)
                client = NodeService.Client(protocol)
                transport.open()
                self.finger_table[i + 1].node = client.findSuccessor(str(self.finger_table[i + 1].first))
                transport.close()
    
    def updateFingerTable(self, successor:NodeID, idx:int):
        # print("Update Finger Invoked")
        successor_id = int(successor.id)
        idx1 = (int(self.id) - 1 + self.key_space) % self.key_space
        finger_id = int(self.finger_table[idx].node.id)
        
        
        if self.inRange(successor_id, idx1, finger_id) and successor_id >= self.finger_table[idx].first:
            self.finger_table[idx].node = successor

            if idx == 0:
                # Update Successor if need
                self.succ = successor
            
            if not (self.pred.id == successor.id and self.pred.port == successor.port):
                transport = TSocket.TSocket(self.pred.ip, self.pred.port)
                transport = TTransport.TBufferedTransport(transport)
                protocol = TBinaryProtocol.TBinaryProtocol(transport)
                client = NodeService.Client(protocol)
                transport.open()
                client.updateFingerTable(successor, idx)
                transport.close()

        self.showFingerTable()

    def updatePredecessor(self, predecessor=NodeID):
        self.pred = predecessor

    ## Node to SuperNode
    def startJoin(self):
        sn_transport = TSocket.TSocket(self.super_node_ip, self.super_node_port)
        sn_transport = TTransport.TBufferedTransport(sn_transport)
        sn_protocol = TBinaryProtocol.TBinaryProtocol(sn_transport)
        sn_client = SuperNodeService.Client(sn_protocol)

        sn_transport.open()
        msg = 'NACK'
        while(msg == 'NACK'):
            retrieved_node = sn_client.getNodeForJoin(NodeID(id=None, ip=self.ip, port=self.port))
            msg = retrieved_node.assigned_id
        
        neighbor_node = retrieved_node.neighbor_node
        print("Received Node: id:{} ip:{} port:{}".format(neighbor_node.id, neighbor_node.ip, neighbor_node.port))
        
        self.id = int(retrieved_node.assigned_id)
        neighbor_node_ip = neighbor_node.ip
        neighbor_node_port = neighbor_node.port

        # Only fill up the finger table with id (Initialization)
        for i in range(0, self.mbits):
            first = (int(self.id) + 2**i) % self.key_space
            end = (int(self.id) + 2**(i+1)) % self.key_space
            self.finger_table.append(FingerTableStructure(first=first, end=end))

        # This node is the first to join
        if self.ip == neighbor_node_ip and self.port == neighbor_node_port:
            # Create finger table with same node information
            for i in range(0, self.mbits):
                self.finger_table[i].node = neighbor_node
                
            self.succ = neighbor_node
            self.pred = neighbor_node
        else:
            # If the node is not the first to join. Need to update table
            
            # Get successor from neighbor
            # print("Get successor from neighbor from id:{} ip:{} port:{}".format(neighbor_node.id, neighbor_node.ip, neighbor_node.port))
            transport = TSocket.TSocket(neighbor_node.ip, neighbor_node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)

            transport.open()
            self.finger_table[0].node = client.findSuccessor(str(self.finger_table[0].first))
            self.succ = self.finger_table[0].node
            transport.close()

            # Get the predecessor node from neighbor
            # print("Get predecessor from id:{} ip:{} port:{}".format(self.succ.id, self.succ.ip, self.succ.port))
            transport = TSocket.TSocket(self.succ.ip, self.succ.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)

            transport.open()
            self.pred = client.getPredecessor()
            transport.close()

            # Rest of Finger Table
            for i in range(0, self.mbits - 1):
                key = self.finger_table[i + 1].first
                idx1 = (self.id - 1 + self.key_space) % self.key_space
                idx2 = int(self.finger_table[i].node.id)

                if self.inRange(key, idx1, idx2):
                    self.finger_table[i + 1].node = self.finger_table[i].node
                else:
                    transport = TSocket.TSocket(neighbor_node.ip, neighbor_node.port)
                    transport = TTransport.TBufferedTransport(transport)
                    protocol = TBinaryProtocol.TBinaryProtocol(transport)
                    client = NodeService.Client(protocol)
                    transport.open()
                    self.finger_table[i + 1].node = client.findSuccessor(str(self.finger_table[i + 1].first))
                    transport.close()
            

            # Update successor's predecessor
            transport = TSocket.TSocket(self.succ.ip, self.succ.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.updatePredecessor(NodeID(str(self.id), self.ip, self.port))
            transport.close()

            # Update other nodes' finger tables
            for i in range(0, self.mbits):
                # Find the last node pred whose ith finger might be current node
                key = str((self.id - 2 ** i + self.key_space + 1) % self.key_space)
                predecessor = self.findPredecessor(key)

                # No need to update own finger table
                if predecessor.ip == self.ip or predecessor.port == self.port:
                    succ_transport = TSocket.TSocket(self.succ.ip, self.succ.port)
                    succ_transport = TTransport.TBufferedTransport(succ_transport)
                    succ_protocol = TBinaryProtocol.TBinaryProtocol(succ_transport)
                    succ_client = NodeService.Client(succ_protocol)
                    succ_transport.open()
                    succ_client.updateFingerTable(NodeID(str(self.id), self.ip, int(self.port)), i)
                    succ_transport.close()
            
        # Join is complete
        sn_client.postJoin(joined_node=NodeID(id=str(self.id), ip=self.ip, port=self.port))
        sn_transport.close()
        

def main():
    node = None
    port = sys.argv[1]
    if port:
        node = NodeServiceHandler(port=int(port))
    else:
        node = NodeServiceHandler()
    node.startJoin()
    node.showFingerTable()

    # Finish joining
    print("Start service id:{} ip:{} port:{}".format(node.id, node.ip, node.port))
    handler = node
    processor = NodeService.Processor(handler)
    transport = TSocket.TServerSocket(host=None, port=node.port)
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
    except Exception as excp:
        print(type(excp))
        print(excp.args)
        print(excp)
    print('done.')

if __name__ == '__main__':
    main()