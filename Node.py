import glob
from platform import node
import sys
import os
from typing import DefaultDict

# sys.path.insert(0, glob.glob('/project/song0254/csci5105/lib/thrift-0.15.0/lib/py/build/lib*')[0])

from thrift.transport import TSocket
from thrift.transport import TTransport
from thrift.protocol import TBinaryProtocol
from thrift.server import TServer

from os import listdir
from os.path import isfile, join
import threading
import time
import random

from DictionaryOps import DictionaryOps
from Chord import Chord
from Chord.ttypes import NodeID

class DictionaryOpsHandler:
    def __init__(self, ip='localhost', port=9197):
        self.dictionary = {'Test_Key': 'Test_Value'}
        self.finger_table = {}
        self.id = 0
        self.ip = ip
        self.port = port
        self.succ = 0
        self.pred = 0
        self.superNodeIp = 'localhost'
        self.superNodePort = 9200

    def serveDictionary(self):
        handler = DictionaryOpsHandler()
        processor = DictionaryOps.Processor(handler)
        transport = TSocket.TServerSocket(host=None, port=self.port)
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

    def put(self, key, value):
        self.dictionary[key] = value

    def get(self, key):
        return self.dictionary[key]

    def updateDHT(self):
        for key in self.finger_table:
            ip=self.finger_table[key].ip
            port=self.finger_table[key].port
            transport = TSocket.TSocket(ip, port)

            # Buffering is critical. Raw sockets are very slow
            transport = TTransport.TBufferedTransport(transport)

            # Wrap in a protocol
            protocol = TBinaryProtocol.TBinaryProtocol(transport)

            # Create a client to use the protocol encoder
            client = DictionaryOps.Client(protocol)

            # Connect!
            transport.open()

            # msg = client.put()
            retrieved_node = client.updateDHT()
            
            # Checking Node is valid
            print("Do Something here")

            # Close!
            transport.close()
    
    ## Node to SuperNode
    def startJoin(self):
        # Make socket
        transport = TSocket.TSocket(self.superNodeIp, self.superNodePort)

        # Buffering is critical. Raw sockets are very slow
        transport = TTransport.TBufferedTransport(transport)

        # Wrap in a protocol
        protocol = TBinaryProtocol.TBinaryProtocol(transport)

        # Create a client to use the protocol encoder
        client = Chord.Client(protocol)

        # Connect!
        transport.open()

        retrieved_node = client.getNodeForJoin(NodeID(id=-1, ip=self.ip, port=self.port))
        self.id = retrieved_node.id
        print("Retrieved")
        # success
        client.postJoin()

        # Checking Node is valid
        print("Do Something here")

        # Close!
        transport.close()

def main():
    pass

    

if __name__ == '__main__':
    main()