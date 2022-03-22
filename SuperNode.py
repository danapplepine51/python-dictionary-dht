import hashlib

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from Chord import Chord
from Chord.ttypes import NodeID

num_nodes = 5
current_num_nodes = -1
node_list = {}
working = False

def getHashedKey(data:str) -> str:
    return hashlib.sha1(data.encode('utf8')).hexdigest()

class ChordHandler:
    def __init__(self) -> None:
        self.list_node = []
        self.current_size = 0

    def findProperNodeToJoin(self, id:str) -> NodeID:
        for i in range(1, len(self.list_node)):
            
            if id < self.list_node[i - 1]:
                # In between nodes or last node
                if id > self.list_node[i] or i == len(self.list_node) - 1:
                    return self.list_node[i]
                
        return NodeID(id=None, ip=None, port=None)
    
    def getNodeForJoin(self, nodeId: NodeID) -> NodeID:
        # if working:
        #     # return "NACK"
        #     return NodeID(id=-1, ip=-1, port=-1)
        key = getHashedKey(nodeId.ip + ":" + str(nodeId.port))
        placeToJoin = self.findProperNodeToJoin(key)

        # Able to find the right location
        if placeToJoin.id:
            node_list[key] = NodeID(id=key, ip=nodeId.ip, port=nodeId.port)


        if node_list.keys():
            # At least one node exists
            return node_list[current_num_nodes-1]
        else:
            # No node exists
            return NodeID(id=key,ip=None,port=None)


def main():
    handler = ChordHandler()
    processor = Chord.Processor(handler)
    transport = TSocket.TServerSocket(host=None, port=9200)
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

