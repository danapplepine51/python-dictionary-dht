exception SystemException {
  1: optional string message
}

struct NodeID {
  1: string id;
  2: string ip;
  3: i32 port;
}

service Chord {
  void setFingertable(1: list<NodeID> node_list),

  void join(1: NodeID id),
  
  NodeID findSuccesor(1: string key) 
    throws (1: SystemException systemException),

  NodeID findPredecessor(1: string key) 
    throws (1: SystemException systemException),

  NodeID getNodeSucc()
    throws (1: SystemException systemException),

}