import glob
from lib2to3.pytree import Node
from platform import node
from re import I, finditer
import sys
import os
import time
from typing import DefaultDict

sys.path.insert(0, glob.glob('./lib/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

import hashlib
import socket
from typing import List

from NodeService import NodeService
from SuperNodeService import SuperNodeService
from SuperNodeService.ttypes import NodeID, AllFingerTable

MAX_NODE_NUM=2

class FingerTableStructure:
    def __init__(self, id_start=None, id_end=None, node=None) -> None:
        self.id_start = id_start
        self.id_end = id_end
        self.node: NodeID = node

class NodeServiceHandler:
    def __init__(self, ip='localhost', port=9197, super_node_ip='localhost', super_node_port=9500):
        self.dictionary = {}
        self.cache = {}
        
        self.id = 0
        self.ip = ip
        self.port = port
        self.super_node_ip = super_node_ip
        self.super_node_port = super_node_port

        self.finger_table : List[FingerTableStructure] = []
        self.succ = 0
        self.pred = 0
        self.mbits = MAX_NODE_NUM
        self.key_space = 2**self.mbits
    
    def getHashedKey(self, data:str) -> str:
        return int(hashlib.sha1(data.encode('utf8')).hexdigest(),16) % (2 ** self.mbits)

    ####################################################
    # Functions for put and get
    ###################################################@
    def put(self, key:str, value:str):
        # print("Setting request from client: {}, value: {}".format(key, value))
        # Caching key and value
        if key not in self.cache:
            self.cache[key] = value

        hashed_key = self.getHashedKey(key)
        print("id: {}, key:{}, hashed: {}".format(self.id, key, hashed_key))
        # The key belongs to this node
        if self.inRange(int(hashed_key), int(self.pred.id), (int(self.id) + 1) % self.key_space):
            print("Putting value of key:{} into id:{} hashed:{}".format(key, self.id, int(hashed_key)))
            self.dictionary[key] = value
        else:
            # Find the node
            node = None

            # for i in range(self.mbits, -1, -1):
            #     if self.inRange(int(hashed_key), int(self.finger_table[i].id_start - 1 + self.key_space) % self.key_space, self.finger_table[i].id_end):
            #         node = self.finger_table[i].node
            for finger in reversed(self.finger_table):
                idx1 = int(finger.id_start - 1 + self.key_space) % self.key_space
                idx2 = finger.id_end
                print("key:{} from:{} to:{}".format(hashed_key, idx1, idx2))
                if self.inRange(int(hashed_key), idx1, idx2):
                    node = finger.node

            # if not node:
            #     print("shouldn't be printed")
            #     return
            if self.ip == node.ip and self.port == node.port and self.id == node.id:
                print("SOMETHING WRONG")
                return

            transport = TSocket.TSocket(node.ip, node.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            client.put(key, value)
            transport.close()

    def get(self, key):
        # print("Getting request from client: " + key)

        # Check cache first
        if key in self.cache:
            # print("Get from cached key")
            return self.cache[key]

        # The key belongs to this node
        hashed_key = self.getHashedKey(key)
        if self.inRange(int(hashed_key), int(self.pred.id), (int(self.id) + 1) % self.key_space):
            if key not in self.dictionary:
                return "NOT FOUND"
            else:
                # print("Getting value of key:{} from id:{}".format(key, self.id))
                return self.dictionary[key]
        else:
            for i in range(self.mbits, -1, -1):
                if self.inRange(int(hashed_key), int(self.finger_table[i].id_start - 1 + self.key_space) % self.key_space, self.finger_table[i].id_end):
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
        lst = []
    # def showFingerTable(self):
        # print("######################################")
        # for finger in self.finger_table:
        #     print("Range: {} To {}".format(finger.id_start, finger.id_end))
        #     print("id:{} ip:{} port:{}".format(finger.node.id, finger.node.ip, finger.node.port))
        # print("######################################")
        for finger in self.finger_table:
            lst.append(AllFingerTable(idx_start=finger.id_start, idx_end=finger.id_end, node=finger.node))
        return lst

    ####################################################
    # Functions for joining and managing table
    ####################################################
    def inRange(self, id:int, idx_start:int, idx_end:int) -> bool:
        print("Check ID: {} From {} To {}".format(id, idx_start, idx_end))
        if (idx_end - idx_start + self.key_space) % self.key_space == 1:
            return True

        if idx_start < idx_end:
            return (idx_start < id and id < idx_end)
        elif idx_start > idx_end:
            return (id > idx_start or id < idx_end)
        else:
            return False

    def findClosestPrecedingFinger(self, key:str) -> NodeID:
        # print("Find Closest:{}", key)
        # for i in range(self.mbits - 1, -1, -1):
        #     idx = int(self.finger_table[i].node.id)
        #     idx1 = int(self.id)
        #     idx2 = int(key)
        #     if self.inRange(idx, idx1, idx2):
        #         return self.finger_table[i].node;
        # # return self.pred
        # return NodeID(self.id, self.ip, self.port)
        normalInterval = 1;
        id = int(key)
        myID = int(self.id);
        if (myID >= id):
            normalInterval = 0;

        for i in range(self.mbits-1, -1, -1):
            nodeID = int(self.finger_table[i].node.id);
            if (normalInterval == 1):
                if (nodeID > myID and nodeID < id):
                    return self.finger_table[i].node;
            else:
                if (nodeID > myID or nodeID < id):
                    return self.finger_table[i].node;
   
        return NodeID(self.id, self.ip, self.port);

    def findPredecessor(self, key:str) -> NodeID:
        n = NodeID(self.id, self.ip, self.port)
        id = int(key)
        myID = int(self.id)
        succID = int(self.succ.id)
        normalInterval = 1
        if (myID >= succID):
            normalInterval = 0

        while ((normalInterval==1 and (id <= myID or id > succID)) and
                (normalInterval==0 and (id <= myID and id > succID))):

            n = self.findClosestPrecedingFinger(id)
            myID = n.id;

            transport = TSocket.TSocket(n.ip,  n.port)
            transport = TTransport.TBufferedTransport(transport)
            protocol = TBinaryProtocol.TBinaryProtocol(transport)
            client = NodeService.Client(protocol)
            transport.open()
            succID = client.getSuccessor()
            transport.close()

            if (myID >= succID):
                normalInterval = 0;
            else: 
                normalInterval = 1;

        return n;

        # node_info = NodeID(self.id, self.ip, self.port)
        # doesntBelongToRange = not self.inRange(int(key), int(self.id), (int(self.succ.id) + 1) % self.key_space)
        # while (doesntBelongToRange):
        #     # // update nodeInfo_
        #     if node_info.ip == self.ip and node_info.port == self.port:
        #         # // local procedure call
        #         node_info = self.findClosestPrecedingFinger(key);
        #     else:
        #         # // remote procedure call
        #         transport = TSocket.TSocket(node_info.ip, node_info.port)
        #         transport = TTransport.TBufferedTransport(transport)
        #         protocol = TBinaryProtocol.TBinaryProtocol(transport)
        #         client = NodeService.Client(protocol)
        #         transport.open()
        #         node_info = client.findClosestPrecedingFinger(str(key))
        #         transport.close()

        #     # // update doesntBelongToRange
        #     if node_info.ip == self.ip and node_info.port == self.port:
        #         # // local procedure call
        #         successor_id = self.getSuccessor().id
        #         doesntBelongToRange = not self.inRange(int(key), int(node_info.id), (int(successor_id) + 1) % self.key_space)
        #     else:
        #         # // remote procedure call
        #         transport = TSocket.TSocket(node_info.ip, node_info.port)
        #         transport = TTransport.TBufferedTransport(transport)
        #         protocol = TBinaryProtocol.TBinaryProtocol(transport)
        #         client = NodeService.Client(protocol)
        #         transport.open()
        #         successor_id = client.getSuccessor().id
        #         doesntBelongToRange = not self.inRange(int(key), int(node_info.id), (int(successor_id) + 1) % self.key_space)
        #         transport.close()
        # return node_info
        # print("Find Predecessor of {}".format(key))
        # key = int(key)
        # if self.id >= int(self.succ.id):
        #     if not (key <= self.id and key > int(self.succ.id)):
        #         print("{} of Predecessor is {}".format(key, self.id))
        #         return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))
        # else:
        #     if self.id < key and key <= int(self.succ.id):
        #         print("{} of Predecessor is {}".format(key, self.id))
        #         return NodeID(id=str(self.id), ip=self.ip, port=int(self.port))

        # if self.id >= key:
        #     for finger_id in reversed(self.finger_table):
        #         if not (int(finger_id.node.id) <= self.id and int(finger_id.node.id) > key):
        #             transport = TSocket.TSocket(finger_id.node.ip, finger_id.node.port)
        #             transport = TTransport.TBufferedTransport(transport)
        #             protocol = TBinaryProtocol.TBinaryProtocol(transport)
        #             client = NodeService.Client(protocol)
        #             transport.open()
        #             pred_node = client.findPredecessor(str(key))
        #             transport.close()
        #             print("{} of Predecessor is {}".format(key, pred_node.id))
        #             return pred_node
        # else:
        #     for finger_id in reversed(self.finger_table):
        #         if int(finger_id.node.id) > self.id and int(finger_id.node.id) <= key:
        #             transport = TSocket.TSocket(finger_id.node.ip, finger_id.node.port)
        #             transport = TTransport.TBufferedTransport(transport)
        #             protocol = TBinaryProtocol.TBinaryProtocol(transport)
        #             client = NodeService.Client(protocol)
        #             transport.open()
        #             pred_node = client.findPredecessor(str(key))
        #             transport.close()
        #             print("{} of Predecessor is {}".format(key, pred_node.id))
        #             return pred_node

    def findSuccessor(self, key:str) -> NodeID:
        
        predecessor = self.findPredecessor(key)
        # # Local call
        # if predecessor.ip == self.ip and predecessor.port == self.port:
        #     print("{} of Successor is {}".format(key, self.getPredecessor().id))
        #     return self.getPredecessor()

        # RPC call
        transport = TSocket.TSocket(predecessor.ip, predecessor.port)
        transport = TTransport.TBufferedTransport(transport)
        protocol = TBinaryProtocol.TBinaryProtocol(transport)
        client = NodeService.Client(protocol)
        transport.open()
        successor = client.getSuccessor()
        transport.close()

        print("{} of Successor is {}".format(key, successor.id))
        return successor;

    def updateFingerTable(self, successor:NodeID, idx:int):
        print("Update Finger id:{} succ:{}, idx:{}".format(self.id, successor, idx))
        successor_id = int(successor.id)
        idx1 = (int(self.id) - 1 + self.key_space) % self.key_space
        finger_id = int(self.finger_table[idx].node.id)
        
        
        if (self.inRange(successor_id, idx1, finger_id) and successor_id >= self.finger_table[idx].id_start):
            self.finger_table[idx].node = successor

            if idx == 0:
                self.succ = successor
            
            if not (self.pred.id == successor.id and self.pred.port == successor.port):
                transport = TSocket.TSocket(self.pred.ip, self.pred.port)
                transport = TTransport.TBufferedTransport(transport)
                protocol = TBinaryProtocol.TBinaryProtocol(transport)
                client = NodeService.Client(protocol)
                transport.open()
                client.updateFingerTable(successor, idx)
                transport.close()

        # self.showFingerTable()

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
            # time.sleep(1)
        
        neighbor_node = retrieved_node.neighbor_node
        print("Received Node: id:{} ip:{} port:{}".format(neighbor_node.id, neighbor_node.ip, neighbor_node.port))
        
        self.id = int(retrieved_node.assigned_id)
        neighbor_node_ip = neighbor_node.ip
        neighbor_node_port = neighbor_node.port

        # Only fill up the finger table with id (Initialization)
        for i in range(0, self.mbits):
            id_start = (int(self.id) + 2**i) % self.key_space
            id_end = (int(self.id) + 2**(i+1)) % self.key_space
            self.finger_table.append(FingerTableStructure(id_start=id_start, id_end=id_end))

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
            self.finger_table[0].node = client.findSuccessor(str(self.finger_table[0].id_start))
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

            # Get the rest of Finger Table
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

            # Update other nodes' finger tables
            for i in range(0, self.mbits):
                # Find the last node pred whose ith finger might be current node
                key = str((int(self.id) - 2 ** i + self.key_space + 1) % self.key_space)
                predecessor = self.findPredecessor(key)

                # No need to update own finger table
                if predecessor.ip != self.ip or predecessor.port != self.port:
                    succ_transport = TSocket.TSocket(self.succ.ip, self.succ.port)
                    # succ_transport = TSocket.TSocket(predecessor.ip, predecessor.port)
                    succ_transport = TTransport.TBufferedTransport(succ_transport)
                    succ_protocol = TBinaryProtocol.TBinaryProtocol(succ_transport)
                    succ_client = NodeService.Client(succ_protocol)
                    succ_transport.open()
                    succ_client.updateFingerTable(NodeID(str(self.id), self.ip, int(self.port)), i)
                    succ_transport.close()

            # for i in range(0, self.mbits):
            #     # Find the last node pred whose ith finger might be current node
            #     key = str((int(self.id) - 2 ** i + self.key_space + 1) % self.key_space)
            #     predecessor = self.findPredecessor(key)

            #     # No need to update own finger table
            #     if predecessor.ip != self.ip or predecessor.port != self.port:
            #         # succ_transport = TSocket.TSocket(self.succ.ip, self.succ.port)
            #         succ_transport = TSocket.TSocket(predecessor.ip, predecessor.port)
            #         succ_transport = TTransport.TBufferedTransport(succ_transport)
            #         succ_protocol = TBinaryProtocol.TBinaryProtocol(succ_transport)
            #         succ_client = NodeService.Client(succ_protocol)
            #         succ_transport.open()
            #         succ_client.updateFingerTable(NodeID(str(self.id), self.ip, int(self.port)), i)
            #         succ_transport.close()
            
        # Join is complete
        sn_client.postJoin(joined_node=NodeID(id=str(self.id), ip=self.ip, port=self.port))
        sn_transport.close()
        

def main(port=9200, super_node_ip='localhost', super_node_port=9500):
    node = None
    ip = str(socket.gethostbyname(socket.gethostname()))
    node = NodeServiceHandler(ip=ip, port=port, super_node_ip=super_node_ip, super_node_port=super_node_port)

    node.startJoin()
    node.showFingerTable()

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
    
    if len(sys.argv) >= 4:
        main(port=int(sys.argv[1]), super_node_ip=sys.argv[2], super_node_port=int(sys.argv[3]))
    else:
        main()
    