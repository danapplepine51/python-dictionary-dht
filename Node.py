import glob
from lib2to3.pytree import Node
from platform import node
from re import I, finditer
import sys
import os
import time
from typing import DefaultDict

# sys.path.insert(0, glob.glob('/project/song0254/csci5105/lib/thrift-0.15.0/lib/py/build/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from os import listdir
from os.path import isfile, join
import hashlib
from typing import List

from NodeService import NodeService
from SuperNodeService import SuperNodeService
from SuperNodeService.ttypes import NodeID, AllFingerTable

class FingerTableStructure:
    def __init__(self, id_start=None, end=None, node=None) -> None:
        self.id_start = id_start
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
        self.mbits = 3
        self.key_space = 2**self.mbits
        self.cache = {}
    
    def getHashedKey(self, data:str) -> str:
        return int(hashlib.sha1(data.encode('utf8')).hexdigest(),16) % self.key_space

    ####################################################
    # Functions for put and get
    ####################################################
    def put(self, key:str, value:str):

        hashed_key = self.getHashedKey(key)
        test_node = self.findSuccessor(hashed_key)
        
        if int(test_node.id) == int(self.id) and test_node.ip == self.ip and test_node.port == self.port:
            print("Put key:{} value:{}".format(key, value))
            self.dictionary[key] = value
        else:
            self.cache[key] = value
            transport = TSocket.TSocket(test_node.ip, test_node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.put(key, value)
            transport.close()

    def get(self, key):

        if key in self.cache:
            print("Get value of key:{} from cache".format(key))
            return self.cache[key]

        hashed_key = self.getHashedKey(key)
        test_node = self.findSuccessor(hashed_key)
        
        if int(test_node.id) == int(self.id) and test_node.ip == self.ip and test_node.port == self.port:
            if key not in self.dictionary:
                return "NOT FOUND"
            else:
                print("Get value of key:{}".format(key))
                return self.dictionary[key]
        else:
            transport = TSocket.TSocket(test_node.ip, test_node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            msg = client.get(key)
            transport.close()
            return msg
    
    def getSuccessor(self) -> NodeID:
        return self.succ

    def getPredecessor(self) -> NodeID:
        return self.pred


    def showFingerTable(self) -> List[FingerTableStructure]:
        lst = []
        for finger in self.finger_table:
            lst.append(AllFingerTable(idx_start=finger.id_start, idx_end=finger.end, node=finger.node))
        return lst


    ####################################################
    # Functions for joining and managing table
    ####################################################
    def inRange(self, id:int, idx_start:int, idx_end:int) -> bool:
        if (idx_end - idx_start + self.key_space) % self.key_space == 1:
            return True

        if idx_start < idx_end:
            return (id >= idx_start and id < idx_end)
        elif idx_start > idx_end:
            return (id > idx_start or id < idx_end)
        elif idx_start == idx_end:
            return (id != idx_start)
        else:
            return False
    
    def findPredecessor(self, key:str) -> NodeID:
        print("Try to find predecessor key: {} current_id:{}".format(key, self.id))
        key = int(key)

        if self.id == key:
            return self.getPredecessor()

        if self.id >= int(self.succ.id):
            if not (key <= self.id and key > int(self.succ.id)):
                return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))
        else:
            if self.id < key and key <= int(self.succ.id):
                return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))

        if self.id >= key:
            for finger_id in reversed(self.finger_table):
                if not (int(finger_id.node.id) <= self.id and int(finger_id.node.id) > key):
                    transport = TSocket.TSocket(finger_id.node.ip, finger_id.node.port)
                    transport = TTransport.TBufferedTransport(transport)
                    protocol = TBinaryProtocol.TBinaryProtocol(transport)
                    client = NodeService.Client(protocol)
                    transport.open()
                    pred_node = client.findPredecessor(str(key))
                    transport.close()
                    return pred_node
        else:
            for finger_id in reversed(self.finger_table):
                if int(finger_id.node.id) > self.id and int(finger_id.node.id) <= key:
                    transport = TSocket.TSocket(finger_id.node.ip, finger_id.node.port)
                    transport = TTransport.TBufferedTransport(transport)
                    protocol = TBinaryProtocol.TBinaryProtocol(transport)
                    client = NodeService.Client(protocol)
                    transport.open()
                    pred_node = client.findPredecessor(str(key))
                    transport.close()
                    return pred_node

    def findSuccessor(self, key:str) -> NodeID:
        predecessor = self.findPredecessor(key)
        
        # Local call
        if int(predecessor.id) == int(self.id) and predecessor.ip == self.ip and predecessor.port == self.port:
            successor = self.getSuccessor()
            return successor

        # RPC call
        transport = TSocket.TSocket(predecessor.ip, predecessor.port)
        transport = TTransport.TBufferedTransport(transport)
        protocol = TBinaryProtocol.TBinaryProtocol(transport)
        client = NodeService.Client(protocol)
        transport.open()
        successor = client.getSuccessor()
        transport.close()
        return successor;
    
    def updateFingerTable(self, successor:NodeID, idx:int):
        successor_id = int(successor.id)
        finger_id = int(self.finger_table[idx].node.id)
        idx1 = (int(self.id) - 1 + self.key_space) % self.key_space
        
        if self.inRange(successor_id, idx1, finger_id) and successor_id >= self.finger_table[idx].id_start:
            self.finger_table[idx].node = successor

            if idx == 0:
                self.succ = successor
            
            # Catch one circle
            if not (int(self.pred.id) == int(successor.id) and self.pred.port == successor.port):
                transport = TSocket.TSocket(self.pred.ip, self.pred.port)
                transport = TTransport.TBufferedTransport(transport)
                protocol = TBinaryProtocol.TBinaryProtocol(transport)
                client = NodeService.Client(protocol)
                transport.open()
                print("Call pred: {}, update".format(self.pred.id))
                client.updateFingerTable(successor, idx)
                transport.close()

    def updatePredecessor(self, predecessor=NodeID):
        print("Update predecessor of id:{} to {} was {}".format(self.id, predecessor.id, self.pred.id))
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

        self.id = int(retrieved_node.assigned_id)
        neighbor_node_ip = neighbor_node.ip
        neighbor_node_port = neighbor_node.port

        print("Assigned:{} Received Node: id:{} ip:{} port:{}".format(self.id, neighbor_node.id, neighbor_node.ip, neighbor_node.port))

        # Only fill up the finger table with id (Initialization)
        for i in range(0, self.mbits):
            id_start = (int(self.id) + 2**i) % self.key_space
            end = (int(self.id) + 2**(i+1)) % self.key_space
            self.finger_table.append(FingerTableStructure(id_start=id_start, end=end))

        # First node to join
        if self.ip == neighbor_node_ip and self.port == neighbor_node_port:
            # Create finger table with same node information
            for i in range(0, self.mbits):
                self.finger_table[i].node = neighbor_node
                
            self.succ = neighbor_node
            self.pred = neighbor_node
        else:
            # If the node is not the first to join. Need to update table
            # Get successor from neighbor
            transport = TSocket.TSocket(neighbor_node.ip, neighbor_node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)

            transport.open()
            self.finger_table[0].node = client.findSuccessor(str(self.finger_table[0].id_start))
            self.succ = self.finger_table[0].node
            transport.close()

            # Get the predecessor node from neighbor
            transport = TSocket.TSocket(self.succ.ip, self.succ.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)

            transport.open()
            self.pred = client.getPredecessor()
            transport.close()

            # Initialize new node's finger table
            for i in range(0, self.mbits - 1):
                key = self.finger_table[i + 1].id_start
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
                    self.finger_table[i + 1].node = client.findSuccessor(str(self.finger_table[i + 1].id_start))
                    transport.close()

            # Update successor's predecessor
            transport = TSocket.TSocket(self.succ.ip, self.succ.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.updatePredecessor(NodeID(str(self.id), self.ip, self.port))
            transport.close()

            # Update other node's finger table
            for i in range(0, self.mbits):
                key = str((int(self.id) + 1 - 2 ** i + self.key_space) % self.key_space)
                predecessor = self.findPredecessor(key)

                # Check if is the same node to update. Skip if it is the same.
                if not(int(predecessor.id) == int(self.id) and predecessor.ip == self.ip and predecessor.port == self.port):
                    pred_transport = TSocket.TSocket(predecessor.ip, predecessor.port)
                    pred_transport = TTransport.TBufferedTransport(pred_transport)
                    pred_protocol = TBinaryProtocol.TBinaryProtocol(pred_transport)
                    pred_client = NodeService.Client(pred_protocol)
                    pred_transport.open()
                    pred_client.updateFingerTable(NodeID(str(self.id), self.ip, int(self.port)), i)
                    pred_transport.close()
            
        # Complete Join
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
    
    # Finish joining
    print("Start service id:{} ip:{} port:{}".format(node.id, node.ip, node.port))
    handler = node
    processor = NodeService.Processor(handler)
    transport = TSocket.TServerSocket(host=None, port=node.port)
    tfactory = TTransport.TBufferedTransportFactory()
    pfactory = TBinaryProtocol.TBinaryProtocolFactory()

    # server = TServer.TSimpleServer(processor, transport, tfactory, pfactory)

    # You could do one of these for a multithreaded server
    # server = TServer.TThreadedServer(
    #     processor, transport, tfactory, pfactory)
    server = TServer.TThreadPoolServer(
        processor, transport, tfactory, pfactory)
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